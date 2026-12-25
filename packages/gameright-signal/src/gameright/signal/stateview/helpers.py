from __future__ import annotations

#: The schema, as statements applied in order when a
#: Postgres journal opens. Every statement is idempotent
#: (IF NOT EXISTS / CREATE OR REPLACE; the retired
#: forms carry DROP ... IF EXISTS), so an open against a
#: standing deployment re-states the current build's form.
TABLES_AND_HELPERS_SAMPLES: tuple[str, ...] = (
    # ------------------------------------------------------
    # The viewer samples: the endpoint's read counts, noted
    # in the journal so the state view's Users series reads
    # the journal's own data.
    # ------------------------------------------------------
    """
    CREATE TABLE IF NOT EXISTS viewer_samples (
        id BIGINT GENERATED ALWAYS AS IDENTITY,
        at DOUBLE PRECISION NOT NULL,
        viewers INT NOT NULL
    )
    """,
    "CREATE INDEX IF NOT EXISTS viewer_samples_at ON viewer_samples(at)",
    # ------------------------------------------------------
    # Per-value helpers: statefold's small pure functions.
    # ------------------------------------------------------
    """
    CREATE OR REPLACE FUNCTION signal_strip(t text) RETURNS text
    LANGUAGE sql IMMUTABLE AS $$
        SELECT regexp_replace(regexp_replace(coalesce(t, ''), '^\\s+', ''), '\\s+$', '')
    $$
    """,
    """
    CREATE OR REPLACE FUNCTION signal_norm_type(t text) RETURNS text
    LANGUAGE sql IMMUTABLE AS $$
        SELECT CASE WHEN n LIKE 'gpu %' THEN substr(n, 5) ELSE n END
        FROM (SELECT signal_strip(regexp_replace(
                lower(coalesce(t, '')), '[._]+', ' ', 'g')) AS n) s
    $$
    """,
    """
    CREATE OR REPLACE FUNCTION signal_parse_int(t text) RETURNS bigint
    LANGUAGE plpgsql IMMUTABLE AS $$
    DECLARE m text[];
    BEGIN
        IF t IS NULL THEN RETURN NULL; END IF;
        m := regexp_match(t, '^\\s*([+-]?)([0-9]+)');
        IF m IS NULL THEN RETURN NULL; END IF;
        RETURN (m[1] || left(m[2], 18))::bigint;
    END $$
    """,
    """
    CREATE OR REPLACE FUNCTION signal_short_repo(r text) RETURNS text
    LANGUAGE sql IMMUTABLE AS $$
        SELECT CASE WHEN coalesce(r, '') = '' THEN ''
                    WHEN position('/' in r) > 0 THEN regexp_replace(r, '^.*/', '')
                    ELSE r END
    $$
    """,
    """
    CREATE OR REPLACE FUNCTION signal_repo_desk(short text) RETURNS text
    LANGUAGE sql IMMUTABLE AS $$
        SELECT CASE short
            WHEN 'DepthDriver' THEN 'DepthDriver'
            WHEN 'GameRight' THEN 'GameRight'
            WHEN 'WhatDwellsBelow' THEN 'WhatDwellsBelow'
            ELSE NULL END
    $$
    """,
    """
    CREATE OR REPLACE FUNCTION signal_desk_name(nm text) RETURNS text
    LANGUAGE sql IMMUTABLE AS $$
        SELECT CASE nm
            WHEN 'DepthDriver HQ' THEN 'DepthDriver'
            WHEN 'WDB hub' THEN 'WhatDwellsBelow'
            WHEN 'WhatDwellsBelow hub' THEN 'WhatDwellsBelow'
            WHEN 'Orchestrator' THEN 'Main Chat'
            ELSE nm END
    $$
    """,
    """
    CREATE OR REPLACE FUNCTION signal_type_class(n text) RETURNS text
    LANGUAGE sql IMMUTABLE AS $$
        SELECT CASE
            WHEN n IN ('claim taken', 'worker started', 'pr opened',
                       'pr updated', 'job started', 'issue opened',
                       'issue reopened', 'author commented',
                       'principal commented', 'comment created') THEN 'move'
            WHEN n IN ('job queued', 'pr green', 'gate changed',
                       'question deadline', 'stall') THEN 'wait'
            WHEN n IN ('ci red', 'pr ci red', 'pr conflicted',
                       'worker died', 'flag raised', 'duplicate detected',
                       'proofless closure', 'system unhealthy') THEN 'blocked'
            WHEN n IN ('pr merged', 'pr closed', 'worker finished',
                       'job finished', 'job failed', 'job retracted',
                       'issue closed')
                THEN 'terminal'
            WHEN n = 'claim released' THEN 'released'
            ELSE 'move' END
    $$
    """,
    """
    CREATE OR REPLACE FUNCTION signal_word_count(t text) RETURNS int
    LANGUAGE sql IMMUTABLE AS $$
        SELECT CASE WHEN signal_strip(t) = '' THEN 0
            ELSE array_length(
                regexp_split_to_array(signal_strip(t), '\\s+'), 1) END
    $$
    """,
    """
    CREATE OR REPLACE FUNCTION signal_num_text(n jsonb) RETURNS text
    LANGUAGE sql IMMUTABLE AS $$
        SELECT CASE WHEN (n #>> '{}')::numeric = trunc((n #>> '{}')::numeric)
                    THEN trunc((n #>> '{}')::numeric)::bigint::text
                    ELSE n #>> '{}' END
    $$
    """,
    # ------------------------------------------------------
    # The viewer line (lines.py), as SQL: the candidate, the
    # source text a summary states, the clause-boundary fit.
    # ------------------------------------------------------
    """
    CREATE OR REPLACE FUNCTION signal_candidate(src text) RETURNS text
    LANGUAGE plpgsql IMMUTABLE AS $$
    DECLARE line text; m text[]; stripped text; flat text;
    BEGIN
        FOREACH line IN ARRAY regexp_split_to_array(src, E'\\n') LOOP
            m := regexp_match(signal_strip(line),
                              '^#{1,6}\\s+(.*\\S)\\s*$');
            IF m IS NOT NULL THEN RETURN signal_strip(m[1]); END IF;
        END LOOP;
        stripped := signal_strip(src);
        m := regexp_match(stripped, '^\\*\\*(.+?)\\*\\*', 's');
        IF m IS NOT NULL THEN RETURN signal_strip(m[1]); END IF;
        flat := regexp_replace(stripped, '\\s+', ' ', 'g');
        m := regexp_match(flat, '^(.*?)[.!?](\\s|$)');
        IF m IS NOT NULL THEN RETURN signal_strip(m[1]); END IF;
        RETURN flat;
    END $$
    """,
    """
    CREATE OR REPLACE FUNCTION signal_fit(candidate text) RETURNS text
    LANGUAGE plpgsql IMMUTABLE AS $$
    DECLARE best text := NULL; i int; ch text; prefix text; w int;
    BEGIN
        IF signal_word_count(candidate) <= 15 THEN RETURN candidate; END IF;
        FOR i IN 0 .. length(candidate) - 1 LOOP
            ch := substr(candidate, i + 1, 1);
            CONTINUE WHEN ch NOT IN ('—', ';', ':', ',');
            prefix := regexp_replace(substr(candidate, 1, i), '\\s+$', '');
            CONTINUE WHEN prefix = '';
            w := signal_word_count(prefix);
            IF w > 15 THEN EXIT; END IF;
            IF w >= 3 THEN best := prefix; END IF;
        END LOOP;
        RETURN best;
    END $$
    """,
    """
    CREATE OR REPLACE FUNCTION signal_extract_line(src text) RETURNS text
    LANGUAGE plpgsql IMMUTABLE AS $$
    DECLARE candidate text; fitted text;
    BEGIN
        IF src IS NULL OR signal_strip(src) = '' THEN RETURN NULL; END IF;
        candidate := signal_candidate(src);
        candidate := regexp_replace(candidate,
            '\\s*\\([^()]*\\y[0-9]{4}\\y[^()]*\\)\\s*$', '');
        candidate := signal_strip(candidate);
        IF candidate = '' THEN RETURN NULL; END IF;
        fitted := signal_fit(candidate);
        IF fitted IS NULL THEN RETURN NULL; END IF;
        fitted := signal_strip(fitted);
        IF fitted LIKE '%.' THEN
            fitted := regexp_replace(substr(fitted, 1, length(fitted) - 1),
                                     '\\s+$', '');
        END IF;
        IF fitted = '' THEN RETURN NULL; END IF;
        RETURN fitted;
    END $$
    """,
    """
    CREATE OR REPLACE FUNCTION signal_source_text(summary text) RETURNS text
    LANGUAGE plpgsql IMMUTABLE AS $$
    DECLARE stripped text; line text; m text[];
    BEGIN
        IF summary IS NULL OR signal_strip(summary) = '' THEN RETURN NULL; END IF;
        stripped := signal_strip(summary);
        FOREACH line IN ARRAY regexp_split_to_array(summary, E'\\n') LOOP
            IF regexp_match(signal_strip(line),
                            '^#{1,6}\\s+(.*\\S)\\s*$') IS NOT NULL THEN
                RETURN summary;
            END IF;
        END LOOP;
        IF regexp_match(stripped, '^\\*\\*(.+?)\\*\\*', 's') IS NOT NULL THEN
            RETURN summary;
        END IF;
        IF stripped ~ '^(Issue|PR) #[0-9]+ '
           AND position(' — ' in stripped) > 0 THEN
            RETURN substr(stripped, position(' — ' in stripped) + 3);
        END IF;
        m := regexp_match(stripped,
            '^(GPU job \\w+|[^ ]+#[0-9]+ [^:]+): (.+)$');
        IF m IS NOT NULL THEN RETURN m[2]; END IF;
        RETURN NULL;
    END $$
    """,
)
