"""The state view (GR #1260, the Author's shape): the standing
state computed at the journal, in Postgres, as a view — one
query returns everything the signal page needs, whole, as its
first call.

The Author's direction on this build's shape (2026-12-18
19:58 CST, verbatim): "Also, something seems wrong with the
SQL stuff. It comes into view in phases... Like, a few more
things load every few seconds or so on refresh. You should
have an SQL view that gets everything it needs as the first
call."

So the fold that assembles the state does not run in the
publisher over event slices. It stands here, with the
journal's Postgres backend (journal_postgres.py applies this
schema when the store opens — the deployment's standing form
for schema: CREATE ... IF NOT EXISTS / CREATE OR REPLACE,
idempotent at open, versioned with the package):

- ``signal_state`` — the view: one row, the standing state
  record at the journal's head (desks, the open set of
  workers with their standing records, the standing items,
  the GPU channel, the triggers' latest records, the
  journal's own intake (GR #1515), the movement figures,
  the monitors' default series), computed
  by ``signal_record`` in the same statement, so the record
  and the head it stands at are one snapshot.
- ``signal_subjects(seq, since)`` — the same subjects as they
  stood at a journal sequence: the delta gather's cursor
  read, one query per cursor.
- ``signal_long_series`` / ``signal_counts_at`` — the
  monitors' expansion and the scrub's exact read, as
  computed points and counts, never events.

The derivations are statefold's, ported derivation by
derivation: the per-event facts (the item reference, the
desk, the served viewer line — the line derivation of
lines.py as a SQL function), the lifecycle matching (#1222)
and the GPU aliasing (#1179) as recursive walks carrying the
fold's state, the standing subjects as latest-per-group
reads, the series as samples over the lifecycle and item
intervals. The parity fixture (test_stateview.py) holds the
view's record and statefold's record to the same output on
the same corpus, view by view: statefold remains the
fixture's judge and the serving form for the journal's
local backends (SQLite / JSONL); on the Postgres backend —
the deployment's — the view is the serving path, and the
publisher asks the journal for the record instead of folding.

The viewer samples the Users series reads stand in the
journal too (``viewer_samples``): the endpoint notes its
read count there, so the view's series is the journal's own
data, not the publisher's memory.

The bounded initial record (GR #1354) stands here too:
``signal_bounded`` derives the first paint's slice from
the whole record (statefold.bounded_record's SQL form),
and ``signal_initial_cache`` holds it as a maintained
row — refreshed by the publisher's pump on the append
cadence through ``signal_refresh_initial`` — so the
initial read is that row alone, inside the Author's
half-second at any journal scale. The counts the record
carries keep the desk workers and the job holders as
distinct sets (GR #1365): a standing that comes only
from queue jobs is a job holder's, and the header's
worker count is the desk-worker open set alone. The
record ages that set too (GR #1365): an open desk worker
whose last movement stands more than the stale age —
7200 seconds, statefold.STALE_AGE_SECONDS, the same
named value in both forms — behind the window's head
moment is marked stale on its record and counted in
``workersStale`` beside the running figure, never in
it; the series and the point read keep the structural
counts, as the fold's do. The record's desks are the
house's declared population (GR #1436, ``house_desks``
below, statefold.HOUSE_DESKS in SQL form): every desk
of the house stands in the record, working or not; the
desk set is the population plus any foreign desk
standing on a lifecycle-carrying worker (GR #1323's
automatic presence), the counts' desk figure is that
set, and a name carried by no lifecycle — machinery,
a specimen — keys no desk, its workers joining no
desk's list.

Postgres 15 is the floor (the deployment's server;
regexp_instr-era functions are avoided, but the schema
leans on jsonb and recursive CTEs throughout).
"""

from __future__ import annotations

#: The schema, as statements applied in order when a
#: Postgres journal opens. Every statement is idempotent
#: (IF NOT EXISTS / CREATE OR REPLACE), so an open against a
#: standing deployment re-states the current build's form.
TABLES_AND_HELPERS: tuple[str, ...] = (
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
    """
    CREATE OR REPLACE FUNCTION signal_line(env jsonb) RETURNS jsonb
    LANGUAGE plpgsql IMMUTABLE AS $$
    DECLARE authored text := env->>'line'; src text; ext text;
    BEGIN
        IF authored IS NOT NULL AND signal_strip(authored) <> '' THEN
            RETURN jsonb_build_object(
                'line', authored, 'line_source', 'authored');
        END IF;
        src := signal_source_text(env->>'summary');
        IF src IS NULL THEN RETURN NULL; END IF;
        ext := signal_extract_line(src);
        IF ext IS NULL THEN RETURN NULL; END IF;
        RETURN jsonb_build_object('line', ext, 'line_source', 'extracted');
    END $$
    """,
    # ------------------------------------------------------
    # The item reference and title (statefold's item_ref /
    # item_title), and the desk style (desk_style).
    # ------------------------------------------------------
    """
    CREATE OR REPLACE FUNCTION signal_item_ref(env jsonb) RETURNS jsonb
    LANGUAGE plpgsql IMMUTABLE AS $$
    DECLARE
        r jsonb := coalesce(env->'refs', '{}'::jsonb);
        job_id text := r->>'job_id';
        issue text; has bool; iss text; inum bigint;
        iref text; repo text; num bigint; pr jsonb; issn jsonb; short text;
    BEGIN
        IF job_id IS NOT NULL AND job_id <> '' THEN
            issue := r->>'issue';
            has := issue IS NOT NULL AND position('#' in issue) > 1;
            iss := CASE WHEN has THEN split_part(issue, '#', 1) ELSE '' END;
            inum := CASE WHEN has
                         THEN signal_parse_int(split_part(issue, '#', 2)) END;
            RETURN jsonb_build_object(
                'kind', 'job',
                'key', 'job:' || coalesce(r->>'feeder_entry', job_id),
                'repo', iss,
                'number', CASE WHEN inum IS NULL OR inum = 0
                               THEN NULL ELSE inum END,
                'url', '', 'title', coalesce(r->>'job_title', ''));
        END IF;
        iref := r->>'issue_ref';
        IF iref IS NOT NULL AND position('#' in iref) > 1 THEN
            repo := split_part(iref, '#', 1);
            num := signal_parse_int(split_part(iref, '#', 2));
            IF repo <> '' AND num IS NOT NULL THEN
                RETURN jsonb_build_object(
                    'kind', 'issue', 'key', repo || '#' || num,
                    'repo', repo, 'number', num,
                    'url', 'https://github.com/ViraXVespa/' || repo
                           || '/issues/' || num,
                    'title', '');
            END IF;
        END IF;
        pr := r->'pr';
        IF pr IS NOT NULL AND jsonb_typeof(pr) = 'number' THEN
            short := signal_short_repo(env->>'repo');
            RETURN jsonb_build_object(
                'kind', 'pr', 'key', short || '#' || signal_num_text(pr),
                'repo', short, 'number', (pr #>> '{}')::numeric,
                'url', coalesce(r->>'url', ''), 'title', '');
        END IF;
        issn := r->'issue';
        IF issn IS NOT NULL AND jsonb_typeof(issn) = 'number' THEN
            short := signal_short_repo(env->>'repo');
            RETURN jsonb_build_object(
                'kind', 'issue', 'key', short || '#' || signal_num_text(issn),
                'repo', short, 'number', (issn #>> '{}')::numeric,
                'url', coalesce(r->>'url', ''), 'title', '');
        END IF;
        RETURN NULL;
    END $$
    """,
    """
    CREATE OR REPLACE FUNCTION signal_item_title(summary text) RETURNS text
    LANGUAGE plpgsql IMMUTABLE AS $$
    DECLARE s text := coalesce(summary, ''); m text[];
    BEGIN
        IF s ~ '^(Issue|PR) #[0-9]+ ' AND position(' — ' in s) > 0 THEN
            RETURN substr(s, position(' — ' in s) + 3);
        END IF;
        m := regexp_match(s, '^[^ ]+#[0-9]+ (PR |Issue )?opened: (.+)$');
        IF m IS NOT NULL THEN RETURN m[2]; END IF;
        RETURN '';
    END $$
    """,
    """
    CREATE OR REPLACE FUNCTION signal_desk_style(nm text) RETURNS jsonb
    LANGUAGE plpgsql IMMUTABLE AS $$
    DECLARE h bigint := 0; i int; hues int[] := ARRAY[96, 282, 24, 198, 348, 130];
    BEGIN
        IF nm ~* 'orchestrator|main' THEN
            RETURN '{"label":"Orchestrator","h":45,"s":72,"l":46,"shape":"circle","ord":0}'::jsonb;
        ELSIF nm ~* 'depthdriver|\\yhq\\y' THEN
            RETURN '{"label":"DepthDriver","h":18,"s":82,"l":46,"shape":"square","ord":1}'::jsonb;
        ELSIF nm ~* 'gameright' THEN
            RETURN '{"label":"GameRight","h":152,"s":52,"l":40,"shape":"square","ord":2}'::jsonb;
        ELSIF nm ~* 'whatdwellsbelow|wdb' THEN
            RETURN '{"label":"WhatDwellsBelow","h":252,"s":45,"l":62,"shape":"square","ord":3}'::jsonb;
        ELSIF nm ~* 'market' THEN
            RETURN '{"label":"Marketing","h":332,"s":52,"l":52,"shape":"square","ord":4}'::jsonb;
        ELSIF nm ~* 'critic' THEN
            RETURN '{"label":"The Critic","h":210,"s":62,"l":48,"shape":"square","ord":5}'::jsonb;
        ELSIF nm ~* 'street' THEN
            RETURN '{"label":"Man on the Street","h":220,"s":10,"l":62,"shape":"square","ord":6}'::jsonb;
        ELSIF nm ~* 'grok' THEN
            RETURN '{"label":"Grok","h":184,"s":72,"l":36,"shape":"square","ord":7}'::jsonb;
        END IF;
        FOR i IN 1 .. length(nm) LOOP
            h := (h * 31 + ascii(substr(nm, i, 1))) % 4294967296;
        END LOOP;
        RETURN jsonb_build_object('label', nm, 'h', hues[(h % 6)::int + 1],
                                  's', 45, 'l', 48, 'shape', 'square',
                                  'ord', 8);
    END $$
    """,
)

#: The facts, the two sequential walks (lifecycles, GPU), and
#: the interval machinery the series samples. Appended to the
#: schema in order.
FACTS_AND_WALKS: tuple[str, ...] = (
    # ------------------------------------------------------
    # The per-event facts: one row per journal event in the
    # read, carrying every derivation the fold reads off a
    # single event — its normalized type, its item reference,
    # its desk, its served viewer line.
    # ------------------------------------------------------
    """
    CREATE OR REPLACE FUNCTION signal_facts(
        p_max_seq bigint, p_since double precision)
    RETURNS TABLE(
        seq bigint, occurred_at double precision,
        etype text, ntype text,
        worker text, sub_contact text, desk text,
        summary text, ingress text, provenance text, repo_env text,
        refs jsonb, served_line text, served_source text,
        item_key text, item_kind text, item_repo text,
        item_number numeric, item_url text, item_title text,
        ref_title text,
        label text, phase text, door text)
    LANGUAGE sql STABLE AS $$
        WITH base AS MATERIALIZED (
            -- The window's envelopes, parsed once (GR
            -- #1300): every derivation below reads this
            -- materialization instead of re-reading and
            -- re-parsing the stored text per derivation.
            SELECT e.seq AS seq,
                   e.occurred_at AS occurred_at,
                   e.envelope::jsonb AS env
            FROM events e
            WHERE e.occurred_at >= p_since AND e.seq <= p_max_seq
        ),
        ids AS MATERIALIZED (
            -- The window's worker ids, for the canonical
            -- join (GR #1282): a seat stands under two forms
            -- — the short id its desk's emissions carry and
            -- the full UUID the reader observes — and the
            -- short form is the full form's prefix. A seat's
            -- records join on the shortest prefix-related
            -- id standing in the window, so a finished that
            -- lands on the short record dissolves the seat
            -- the full record still shows standing.
            SELECT DISTINCT env->>'worker' AS w
            FROM base
            WHERE nullif(env->>'worker', '') IS NOT NULL
        ),
        canon AS MATERIALIZED (
            SELECT a.w AS w,
                   (SELECT b.w FROM ids b
                    WHERE a.w LIKE b.w || '%'
                    ORDER BY length(b.w), b.w LIMIT 1) AS canonical
            FROM ids a
        )
        SELECT b.seq, b.occurred_at,
            env->>'type', signal_norm_type(env->>'type'),
            canon.canonical,
            nullif(env->>'sub_contact', ''),
            CASE
                WHEN nullif(env->>'sub_contact', '') IS NOT NULL
                    THEN signal_desk_name(env->>'sub_contact')
                WHEN ref IS NOT NULL AND coalesce(ref->>'repo', '') <> ''
                    THEN signal_repo_desk(ref->>'repo')
                WHEN coalesce(env->>'repo', '') <> ''
                    THEN signal_repo_desk(signal_short_repo(env->>'repo'))
                WHEN (env->'refs'->>'issue') IS NOT NULL
                     AND jsonb_typeof(env->'refs'->'issue') = 'string'
                     AND position('#' in env->'refs'->>'issue') > 1
                    THEN signal_repo_desk(
                        split_part(env->'refs'->>'issue', '#', 1))
                ELSE NULL END,
            env->>'summary', env->>'ingress', env->>'provenance',
            env->>'repo',
            coalesce(env->'refs', '{}'::jsonb),
            sl->>'line', sl->>'line_source',
            ref->>'key', ref->>'kind', ref->>'repo',
            (ref->>'number')::numeric, ref->>'url',
            signal_item_title(env->>'summary'),
            ref->>'title',
            nullif(env->>'label', ''), nullif(env->>'phase', ''),
            nullif(env->>'door', '')
        FROM base b
        CROSS JOIN LATERAL (
            -- The item reference, computed only where a
            -- reference can stand (GR #1300): with none of
            -- its keys in refs, the derivation is null by
            -- its own branches.
            SELECT CASE WHEN coalesce(env->'refs', '{}'::jsonb)
                              ?| ARRAY['job_id', 'issue_ref',
                                       'pr', 'issue']
                        THEN signal_item_ref(env) END AS ref) y
        CROSS JOIN LATERAL (
            -- The served line, computed only where a line
            -- can stand (GR #1300): an authored line, or a
            -- summary in one of the source-text shapes the
            -- line derivation reads — a heading line, a
            -- bold lead, an item lead, a job lead, or an
            -- item-keyed colon lead. Every other summary's
            -- line is null by the derivation's own branches.
            SELECT CASE WHEN env->>'line' IS NOT NULL
                          OR env->>'summary' ~ '(?m)^\\s*#{1,6}\\s'
                          OR env->>'summary' ~ '^\\s*\\*\\*'
                          OR env->>'summary'
                              ~ '^\\s*(Issue|PR) #[0-9]+ '
                          OR env->>'summary' ~ '^\\s*GPU job \\w+'
                          OR env->>'summary'
                              ~ '^\\s*[^ ]+#[0-9]+ [^:]+: '
                        THEN signal_line(env) END AS sl) z
        LEFT JOIN canon ON canon.w = env->>'worker'
    $$
    """,

    # ------------------------------------------------------
    # The staged derivations (GR #1300): the window's facts
    # and walks, materialized once per (head, window) in
    # session temp tables. The first consumer to arrive at
    # a head stages them; every other consumer of the same
    # call reads the staged rows instead of re-deriving —
    # one facts pass, one lifecycle walk, one item walk,
    # one GPU walk per record, however many reads the
    # record's assembly makes. A later call at another head
    # or window re-stages. The tables are the session's
    # own, so concurrent readers on other sessions stage
    # their own.
    #
    # The staged family is volatile by necessity (GR
    # #1300): a STABLE function's statements read under
    # its caller's snapshot — for the record call, a
    # snapshot taken before the stage stood — so a STABLE
    # consumer reads the staged tables as empty on the
    # first call of a session and correct on the second.
    # Volatile statements take a fresh snapshot each, and
    # see the stage their own call stood up.
    # ------------------------------------------------------
    """
    CREATE OR REPLACE FUNCTION signal_stage(
        p_max_seq bigint, p_since double precision)
    RETURNS void LANGUAGE plpgsql AS $$
    DECLARE
        staged boolean := false;
        ev_r record;
        lc_state jsonb := '{}'::jsonb;
        lc_res jsonb;
        it_state jsonb := NULL;
        it_key text := NULL;
        gpu_state jsonb :=
            '{"jobs":{},"order":[],"alias":{},"idle":null,'
            '"queueRead":null}'::jsonb;
    BEGIN
        -- The existence read stands alone, ahead of the
        -- keyed read: a statement that names the table is
        -- planned whole, so the guarded form would fail its
        -- plan on a session that has not staged yet.
        IF to_regclass('sv_stage_key') IS NOT NULL THEN
            SELECT EXISTS (SELECT 1 FROM sv_stage_key
                           WHERE max_seq = p_max_seq
                             AND since = p_since) INTO staged;
        END IF;
        IF staged THEN
            RETURN;
        END IF;
        DROP TABLE IF EXISTS sv_facts;
        DROP TABLE IF EXISTS sv_lc_steps;
        DROP TABLE IF EXISTS sv_item_steps;
        DROP TABLE IF EXISTS sv_gpu_state;
        DROP TABLE IF EXISTS sv_stage_key;
        CREATE TEMP TABLE sv_stage_key AS
            SELECT p_max_seq AS max_seq, p_since AS since;
        CREATE TEMP TABLE sv_facts AS
            SELECT * FROM signal_facts(p_max_seq, p_since);
        -- The walks, as loops over the staged facts (GR
        -- #1300): the recursive-CTE form rescanned its
        -- whole event CTE on every step — quadratic in the
        -- walk's length. A loop over the ordered rows
        -- carries the fold's state from step to step
        -- directly, one step call per event.
        CREATE TEMP TABLE sv_lc_ev AS
            SELECT f.*, f.desk || '|' || f.worker AS wkey,
                   row_number() OVER (
                       ORDER BY f.desk, f.worker,
                                f.occurred_at, f.seq) AS rn
            FROM sv_facts f
            WHERE f.worker IS NOT NULL AND f.desk IS NOT NULL
              AND f.ntype IN ('worker started',
                              'worker finished');
        CREATE TEMP TABLE sv_lc_steps (
            worker_key text, desk text, worker text,
            seq bigint, occurred_at double precision,
            state jsonb, open_after int);
        FOR ev_r IN SELECT * FROM sv_lc_ev ORDER BY rn LOOP
            lc_res := signal_lifecycle_step(
                lc_state, ev_r.wkey, ev_r.item_key, ev_r.ntype,
                ev_r.occurred_at * 1000.0, ev_r.phase, ev_r.door,
                coalesce(ev_r.refs->>'readonly', '') = 'true');
            lc_state := lc_res->'state';
            INSERT INTO sv_lc_steps VALUES (
                ev_r.wkey, ev_r.desk, ev_r.worker, ev_r.seq,
                ev_r.occurred_at, lc_res->'state',
                (lc_res->>'open')::int);
        END LOOP;
        DROP TABLE sv_lc_ev;
        CREATE TEMP TABLE sv_item_ev AS
            SELECT f.*, row_number() OVER (
                ORDER BY f.item_key, f.occurred_at, f.seq) AS rn
            FROM sv_facts f
            WHERE f.item_key IS NOT NULL
              AND f.ntype NOT IN ('principal directed',
                              'principal facepalm');
        CREATE TEMP TABLE sv_item_steps (
            item_key text, seq bigint,
            occurred_at double precision, state jsonb);
        FOR ev_r IN SELECT * FROM sv_item_ev ORDER BY rn LOOP
            it_state := signal_item_step(
                CASE WHEN it_key = ev_r.item_key
                     THEN it_state ELSE NULL END, ev_r);
            it_key := ev_r.item_key;
            INSERT INTO sv_item_steps VALUES (
                ev_r.item_key, ev_r.seq, ev_r.occurred_at,
                it_state);
        END LOOP;
        DROP TABLE sv_item_ev;
        CREATE TEMP TABLE sv_gpu_ev AS
            SELECT f.*, row_number() OVER (
                ORDER BY f.occurred_at, f.seq) AS rn
            FROM sv_facts f
            WHERE replace(f.etype, '_', '.') LIKE 'gpu.%';
        FOR ev_r IN SELECT * FROM sv_gpu_ev ORDER BY rn LOOP
            gpu_state := signal_gpu_step(
                gpu_state, ev_r.etype, ev_r.ntype,
                ev_r.occurred_at, ev_r.summary, ev_r.refs);
        END LOOP;
        DROP TABLE sv_gpu_ev;
        CREATE TEMP TABLE sv_gpu_state AS
            SELECT gpu_state AS state;
    END $$
    """,
    # The lifecycle step's signature gains the read-only
    # standing (GR #1455): the seven-argument form a
    # standing deployment may still carry is dropped
    # first, so one form of the step stands.
    """
    DROP FUNCTION IF EXISTS signal_lifecycle_step(
        jsonb, text, text, text, double precision, text, text)
    """,
    # ------------------------------------------------------
    # The lifecycle walk (#1222): one step per lifecycle
    # event, carrying the fold's per-worker lifecycle map
    # as jsonb — the adoption of a standing ref-less
    # lifecycle, the ref-less finished closing the latest
    # standing lifecycle, the earliest-standing-start.
    # ------------------------------------------------------
    """
    CREATE OR REPLACE FUNCTION signal_lifecycle_step(
        state jsonb, wkey text, lk text, ntype text,
        at_ms double precision, phase text, door text,
        ro boolean)
    RETURNS jsonb LANGUAGE plpgsql IMMUTABLE AS $$
    DECLARE
        wstate jsonb := coalesce(state->wkey,
                                 '{"map":{},"order":[]}'::jsonb);
        lc jsonb := wstate->'map';
        ord jsonb := wstate->'order';
        key text := coalesce(lk, '');
        loose jsonb; prev jsonb; k text;
        standing text := NULL; standing_at double precision := -1;
        started_at jsonb; segment_at jsonb;
        newphase text; newdoor text; newro boolean;
        open_count int := 0;
    BEGIN
        IF key <> '' AND lc ? '' THEN
            loose := lc->'';
            IF loose->>'last' = 'worker started' AND NOT (lc ? key) THEN
                lc := (lc - '') || jsonb_build_object(key, loose);
                ord := (SELECT coalesce(jsonb_agg(x), '[]'::jsonb)
                        FROM jsonb_array_elements_text(ord) AS x
                        WHERE x <> '');
                ord := ord || to_jsonb(key);
            ELSIF loose->>'last' = 'worker started'
                  AND ntype = 'worker finished'
                  AND coalesce(lc->key->>'last', '') <> 'worker started' THEN
                key := '';
            END IF;
        END IF;
        IF key = '' AND ntype = 'worker finished' THEN
            FOR k IN SELECT jsonb_array_elements_text(ord) LOOP
                IF (lc->k->>'last') = 'worker started'
                   AND (lc->k->>'at')::double precision >= standing_at THEN
                    standing := k;
                    standing_at := (lc->k->>'at')::double precision;
                END IF;
            END LOOP;
            IF standing IS NOT NULL THEN key := standing; END IF;
        END IF;
        prev := lc->key;
        IF prev IS NULL OR at_ms >= (prev->>'at')::double precision THEN
            started_at := prev->'startedAt';
            segment_at := prev->'segmentAt';
            IF ntype = 'worker started' THEN
                IF prev IS NULL OR prev->>'last' = 'worker finished' THEN
                    started_at := to_jsonb(at_ms);
                    segment_at := to_jsonb(at_ms);
                ELSE
                    started_at := CASE
                        WHEN started_at IS NOT NULL
                             AND started_at <> 'null'::jsonb
                             AND (started_at #>> '{}')::double precision < at_ms
                        THEN started_at ELSE to_jsonb(at_ms) END;
                    segment_at := to_jsonb(at_ms);
                END IF;
            END IF;
            newphase := CASE
                WHEN phase IN ('gather', 'understand', 'implement', 'prove')
                THEN phase ELSE coalesce(prev->>'phase', '') END;
            newdoor := CASE WHEN door IS NOT NULL AND door <> ''
                            THEN door ELSE coalesce(prev->>'door', '') END;
            -- The read-only standing (GR #1455, carrying
            -- the marking GR #1453 put on the started
            -- event's refs), in the fold's own rule: a
            -- started that states it sets it; a duplicate
            -- started on the same lifecycle stating
            -- nothing keeps the standing the lifecycle
            -- already carries; a fresh lifecycle states
            -- its own, and its silence is a write worker.
            newro := coalesce((prev->>'readonly')::boolean,
                              false);
            IF ntype = 'worker started' THEN
                IF ro THEN newro := true;
                ELSIF prev IS NULL
                      OR prev->>'last' = 'worker finished'
                THEN newro := false;
                END IF;
            END IF;
            IF NOT (lc ? key) THEN ord := ord || to_jsonb(key); END IF;
            lc := jsonb_set(lc, ARRAY[key], jsonb_build_object(
                'last', ntype, 'at', at_ms,
                'startedAt', started_at, 'segmentAt', segment_at,
                'phase', newphase, 'door', newdoor,
                'readonly', newro));
        END IF;
        wstate := jsonb_build_object('map', lc, 'order', ord);
        state := jsonb_set(state, ARRAY[wkey], wstate);
        SELECT count(*) INTO open_count
            FROM jsonb_each(lc) WHERE value->>'last' = 'worker started';
        RETURN jsonb_build_object('state', state, 'open', open_count);
    END $$
    """,
    """
    CREATE OR REPLACE FUNCTION signal_lifecycle_steps(
        p_max_seq bigint, p_since double precision)
    RETURNS TABLE(worker_key text, desk text, worker text,
                  seq bigint, occurred_at double precision,
                  state jsonb, open_after int)
    LANGUAGE plpgsql AS $$
    BEGIN
        PERFORM signal_stage(p_max_seq, p_since);
        RETURN QUERY SELECT * FROM sv_lc_steps;
    END $$
    """,
    # ------------------------------------------------------
    # The GPU walk (#1179): the channel's jobs, keyed by
    # feeder entry wherever a movement carries one, a late
    # alias moving a job-id-keyed record onto its entry.
    # ------------------------------------------------------
    """
    CREATE OR REPLACE FUNCTION signal_gpu_step(
        state jsonb, etype text, ntype text,
        occurred_at double precision, summary text, refs jsonb)
    RETURNS jsonb LANGUAGE plpgsql IMMUTABLE AS $$
    DECLARE
        jobs jsonb := state->'jobs';
        ord jsonb := state->'order';
        alias jsonb := state->'alias';
        job_id text := refs->>'job_id';
        jkey text; job jsonb; first jsonb; gn text := ntype;
        at_ms double precision := occurred_at * 1000.0;
    BEGIN
        IF ntype = 'tenant idle' THEN
            state := jsonb_set(state, '{idle}', jsonb_build_object(
                'occurred_at', occurred_at,
                'summary', coalesce(summary, '')));
        END IF;
        IF ntype IN ('queue unreadable', 'queue readable') THEN
            state := jsonb_set(state, '{queueRead}',
                jsonb_build_object(
                    'state', CASE WHEN ntype = 'queue unreadable'
                                  THEN 'unreadable' ELSE 'readable' END,
                    'at', occurred_at,
                    'summary', coalesce(summary, '')));
        END IF;
        IF job_id IS NULL OR job_id = '' THEN
            RETURN state;
        END IF;
        jkey := coalesce(refs->>'feeder_entry', alias->>job_id, job_id);
        IF refs->>'feeder_entry' IS NOT NULL
           AND refs->>'feeder_entry' <> '' THEN
            alias := jsonb_set(alias, ARRAY[job_id],
                               to_jsonb(refs->>'feeder_entry'));
            IF job_id <> jkey AND jobs ? job_id THEN
                first := jobs->job_id;
                jobs := jobs - job_id;
                ord := (SELECT coalesce(jsonb_agg(x), '[]'::jsonb)
                        FROM jsonb_array_elements_text(ord) AS x
                        WHERE x <> job_id);
                IF NOT (jobs ? jkey) THEN
                    jobs := jsonb_set(jobs, ARRAY[jkey], first);
                    ord := ord || to_jsonb(jkey);
                ELSE
                    job := jobs->jkey;
                    IF (job->>'queuedAt') IS NULL
                       OR job->'queuedAt' = 'null'::jsonb THEN
                        job := jsonb_set(job, '{queuedAt}', first->'queuedAt');
                    END IF;
                    IF (job->>'startedAt') IS NULL
                       OR job->'startedAt' = 'null'::jsonb THEN
                        job := jsonb_set(job, '{startedAt}', first->'startedAt');
                    END IF;
                    IF (job->>'endedAt') IS NULL
                       OR job->'endedAt' = 'null'::jsonb THEN
                        job := jsonb_set(job, '{endedAt}', first->'endedAt');
                    END IF;
                    IF first->>'status' = 'ended'
                       OR (first->>'status' = 'running'
                           AND job->>'status' = 'queued') THEN
                        job := jsonb_set(job, '{status}', first->'status');
                    END IF;
                    jobs := jsonb_set(jobs, ARRAY[jkey], job);
                END IF;
            END IF;
        END IF;
        job := jobs->jkey;
        IF job IS NULL THEN
            job := jsonb_build_object(
                'id', jkey,
                'title', coalesce(refs->>'job_title', job_id),
                'cls', coalesce(refs->>'job_class', ''),
                'issue', coalesce(refs->>'issue', ''),
                'status', 'queued',
                'queuedAt', NULL, 'startedAt', NULL, 'endedAt', NULL,
                'stagedNext', NULL,
                'feederEntry', refs->>'feeder_entry');
            ord := ord || to_jsonb(jkey);
        END IF;
        IF refs->>'job_title' IS NOT NULL AND refs->>'job_title' <> '' THEN
            job := jsonb_set(job, '{title}', to_jsonb(refs->>'job_title'));
        END IF;
        IF refs->>'job_class' IS NOT NULL AND refs->>'job_class' <> '' THEN
            job := jsonb_set(job, '{cls}', to_jsonb(refs->>'job_class'));
        END IF;
        IF refs->>'issue' IS NOT NULL AND refs->>'issue' <> '' THEN
            job := jsonb_set(job, '{issue}', to_jsonb(refs->>'issue'));
        END IF;
        IF refs->>'feeder_entry' IS NOT NULL
           AND refs->>'feeder_entry' <> '' THEN
            job := jsonb_set(job, '{feederEntry}',
                             to_jsonb(refs->>'feeder_entry'));
        END IF;
        IF refs->>'staged_next' IS NOT NULL
           AND refs->>'staged_next' <> '' THEN
            job := jsonb_set(job, '{stagedNext}',
                             to_jsonb(refs->>'staged_next'));
        END IF;
        IF gn = 'job queued' AND job->>'status' = 'queued' THEN
            IF coalesce((job->>'queuedAt')::double precision, 0) = 0 THEN
                job := jsonb_set(job, '{queuedAt}', to_jsonb(at_ms));
            END IF;
            IF refs->>'queue_surface' = 'done' THEN
                job := jsonb_set(job, '{status}', to_jsonb('finished'::text));
            END IF;
        ELSIF gn = 'job started' THEN
            job := jsonb_set(job, '{status}', to_jsonb('running'::text));
            job := jsonb_set(job, '{startedAt}', to_jsonb(at_ms));
        ELSIF gn IN ('job finished', 'job failed', 'job retracted') THEN
            job := jsonb_set(job, '{status}', to_jsonb(
                CASE WHEN gn = 'job finished' THEN 'finished'
                     WHEN gn = 'job failed' THEN 'failed'
                     ELSE 'retracted' END));
            job := jsonb_set(job, '{endedAt}', to_jsonb(at_ms));
        END IF;
        jobs := jsonb_set(jobs, ARRAY[jkey], job);
        RETURN jsonb_build_object('jobs', jobs, 'order', ord,
                                  'alias', alias, 'idle', state->'idle',
                                  'queueRead', state->'queueRead');
    END $$
    """,
    """
    CREATE OR REPLACE FUNCTION signal_gpu_state(
        p_max_seq bigint, p_since double precision)
    RETURNS jsonb LANGUAGE plpgsql AS $$
    BEGIN
        PERFORM signal_stage(p_max_seq, p_since);
        RETURN (SELECT state FROM sv_gpu_state);
    END $$
    """,
    # ------------------------------------------------------
    # The channel's standing read, assembled from the walk's
    # final state: the tenant, the staged jobs, the rest /
    # held flags — statefold's finish() read of the channel.
    # ------------------------------------------------------
    """
    CREATE OR REPLACE FUNCTION signal_gpu_record(
        p_max_seq bigint, p_since double precision)
    RETURNS jsonb LANGUAGE plpgsql AS $$
    DECLARE
        st jsonb := signal_gpu_state(p_max_seq, p_since);
        jobs jsonb := st->'jobs';
        ord jsonb := st->'order';
        tenant_key text := NULL; tenant jsonb := NULL;
        k text; job jsonb;
        staged jsonb := '[]'::jsonb;
        staged_keys text[] := '{}';
    BEGIN
        FOREACH k IN ARRAY ARRAY(SELECT jsonb_array_elements_text(ord)) LOOP
            job := jobs->k;
            IF job->>'status' = 'running'
               AND (tenant IS NULL
                    OR coalesce((job->>'startedAt')::double precision, 0)
                       > coalesce((tenant->>'startedAt')::double precision, 0)) THEN
                tenant := job; tenant_key := k;
            END IF;
        END LOOP;
        FOREACH k IN ARRAY ARRAY(SELECT jsonb_array_elements_text(ord)) LOOP
            job := jobs->k;
            IF job->>'status' = 'queued' THEN
                staged := staged || to_jsonb(k);
                staged_keys := staged_keys || k;
            END IF;
        END LOOP;
        IF tenant IS NOT NULL
           AND coalesce(tenant->>'stagedNext', '') <> '' THEN
            FOREACH k IN ARRAY ARRAY(SELECT jsonb_array_elements_text(ord)) LOOP
                job := jobs->k;
                IF (k = tenant->>'stagedNext'
                    OR job->>'feederEntry' = tenant->>'stagedNext')
                   AND job->>'status' <> 'running'
                   AND NOT (k = ANY(staged_keys)) THEN
                    staged := staged || to_jsonb(k);
                    staged_keys := staged_keys || k;
                END IF;
            END LOOP;
        END IF;
        -- The staged set stands sorted by queued moment,
        -- Python's stable sort over the walk's order.
        SELECT coalesce(jsonb_agg(key ORDER BY q, pos), '[]'::jsonb)
            INTO staged
        FROM (
            SELECT s.key, s.pos,
                   coalesce((jobs->s.key->>'queuedAt')::double precision, 0) AS q
            FROM (SELECT key, row_number() OVER () AS pos
                  FROM jsonb_array_elements_text(staged) AS key) s
        ) t;
        IF coalesce(st->'queueRead'->>'state', '') = 'unreadable' THEN
            tenant := NULL; tenant_key := NULL; staged := '[]'::jsonb;
        END IF;
        RETURN jsonb_build_object(
            'jobs', jobs,
            'tenant', tenant_key,
            'staged', staged,
            'idle', st->'idle',
            'queueRead', st->'queueRead',
            'rest', tenant IS NULL AND staged = '[]'::jsonb
                    AND coalesce(st->'queueRead'->>'state', '')
                        <> 'unreadable',
            'held', tenant IS NULL AND staged <> '[]'::jsonb
                    AND coalesce(st->'queueRead'->>'state', '')
                        <> 'unreadable');
    END $$
    """,
)


#: The item walk, the subjects, the figures, the series
#: machinery, the record, and the view. Appended to the
#: schema in order.
ITEMS_AND_FIGURES: tuple[str, ...] = (
    # ------------------------------------------------------
    # The item walk: one step per event carrying an item
    # reference (a direction event folds into no item —
    # the fold returns before its item block), carrying
    # the item's standing state in the fold's own fields.
    # ------------------------------------------------------
    """
    CREATE OR REPLACE FUNCTION signal_item_step(
        state jsonb, f record)
    RETURNS jsonb LANGUAGE plpgsql IMMUTABLE AS $$
    DECLARE
        at_ms double precision := f.occurred_at * 1000.0;
    BEGIN
        IF state IS NULL THEN
            state := jsonb_build_object(
                'key', f.item_key, 'repo', f.item_repo,
                'number', f.item_number, 'kind', f.item_kind,
                'url', coalesce(f.item_url, ''),
                'title', coalesce(f.ref_title, ''),
                'latestType', NULL, 'latestAt', NULL,
                'workType', NULL, 'workAt', NULL,
                'prState', '', 'desk', NULL, 'worker', NULL,
                'line', '', 'lineSource', '', 'jobMin', NULL);
        END IF;
        state := jsonb_set(state, '{latestType}', to_jsonb(f.etype));
        state := jsonb_set(state, '{latestAt}', to_jsonb(f.occurred_at));
        IF f.item_kind = 'pr' THEN
            state := jsonb_set(state, '{prState}', to_jsonb(CASE
                WHEN f.ntype IN ('pr opened', 'pr updated')
                    THEN 'in review'
                WHEN f.ntype = 'pr merged' THEN 'merged'
                WHEN f.ntype = 'pr closed' THEN 'closed'
                ELSE state->>'prState' END));
        END IF;
        IF f.served_line IS NOT NULL AND f.served_line <> '' THEN
            state := jsonb_set(state, '{line}', to_jsonb(f.served_line));
            state := jsonb_set(state, '{lineSource}',
                               to_jsonb(coalesce(f.served_source, '')));
        END IF;
        IF f.ntype NOT IN ('comment created', 'author commented',
                           'principal commented') THEN
            state := jsonb_set(state, '{workType}', to_jsonb(f.etype));
            state := jsonb_set(state, '{workAt}', to_jsonb(f.occurred_at));
        END IF;
        IF coalesce(state->>'title', '') = '' THEN
            state := jsonb_set(state, '{title}',
                               to_jsonb(coalesce(f.item_title, '')));
        END IF;
        IF coalesce(f.item_repo, '') <> ''
           AND coalesce(state->>'repo', '') = '' THEN
            state := jsonb_set(state, '{repo}', to_jsonb(f.item_repo));
        END IF;
        IF coalesce(f.item_url, '') <> ''
           AND coalesce(state->>'url', '') = '' THEN
            state := jsonb_set(state, '{url}', to_jsonb(f.item_url));
        END IF;
        IF f.ntype = 'job started' THEN
            state := jsonb_set(state, '{jobMin}', to_jsonb(
                least(coalesce((state->>'jobMin')::double precision, at_ms),
                      at_ms)));
        END IF;
        IF f.ntype = 'claim released' THEN
            state := jsonb_set(state, '{worker}', 'null'::jsonb);
        ELSIF f.worker IS NOT NULL THEN
            state := jsonb_set(state, '{worker}', to_jsonb(f.worker));
        END IF;
        IF f.desk IS NOT NULL
           AND (f.worker IS NOT NULL OR state->'worker' = 'null'::jsonb
                OR state->'worker' IS NULL) THEN
            state := jsonb_set(state, '{desk}', to_jsonb(f.desk));
        END IF;
        RETURN state;
    END $$
    """,
    """
    CREATE OR REPLACE FUNCTION signal_item_steps(
        p_max_seq bigint, p_since double precision)
    RETURNS TABLE(item_key text, seq bigint,
                  occurred_at double precision, state jsonb)
    LANGUAGE plpgsql AS $$
    BEGIN
        PERFORM signal_stage(p_max_seq, p_since);
        RETURN QUERY SELECT * FROM sv_item_steps;
    END $$
    """,
    # ------------------------------------------------------
    # The movement figures (#1081): per counted kind, the
    # last hour's count and the last day's, over the whole
    # window — the fold's figures() shape whole.
    # ------------------------------------------------------
    """
    CREATE OR REPLACE FUNCTION signal_figures(
        p_max_seq bigint, p_since double precision,
        p_now double precision)
    RETURNS jsonb LANGUAGE plpgsql AS $$
    DECLARE
        result jsonb;
    BEGIN
        PERFORM signal_stage(p_max_seq, p_since);
        SELECT jsonb_build_object(
            'types', '[["issue opened"],["pr opened"],["pr merged"],'
                     '["worker started"],["worker finished"]]'::jsonb,
            'hour', jsonb_build_array(
                count(*) FILTER (WHERE ntype = 'issue opened'
                                 AND p_now - occurred_at <= 3600),
                count(*) FILTER (WHERE ntype = 'pr opened'
                                 AND p_now - occurred_at <= 3600),
                count(*) FILTER (WHERE ntype = 'pr merged'
                                 AND p_now - occurred_at <= 3600),
                count(*) FILTER (WHERE ntype = 'worker started'
                                 AND p_now - occurred_at <= 3600),
                count(*) FILTER (WHERE ntype = 'worker finished'
                                 AND p_now - occurred_at <= 3600)),
            'day', jsonb_build_array(
                count(*) FILTER (WHERE ntype = 'issue opened'
                                 AND p_now - occurred_at <= 86400),
                count(*) FILTER (WHERE ntype = 'pr opened'
                                 AND p_now - occurred_at <= 86400),
                count(*) FILTER (WHERE ntype = 'pr merged'
                                 AND p_now - occurred_at <= 86400),
                count(*) FILTER (WHERE ntype = 'worker started'
                                 AND p_now - occurred_at <= 86400),
                count(*) FILTER (WHERE ntype = 'worker finished'
                                 AND p_now - occurred_at <= 86400)))
        INTO result
        FROM sv_facts;
        RETURN result;
    END $$
    """,
)

#: The subjects assembly. Appended to the schema in order.
SUBJECTS: tuple[str, ...] = (
    """
    CREATE OR REPLACE FUNCTION signal_subjects(
        p_max_seq bigint, p_since double precision)
    RETURNS jsonb LANGUAGE plpgsql AS $$
    DECLARE
        f record;
        wacc jsonb := '{}'::jsonb;      -- worker accumulators
        worder jsonb := '[]'::jsonb;    -- worker creation order
        dacc jsonb := '{}'::jsonb;      -- desk last-seen, by name
        items jsonb := '{}'::jsonb;     -- item records, by key
        item_state jsonb;
        lc_by_worker jsonb := '{}'::jsonb;
        fired jsonb := '[]'::jsonb;
        webhooks jsonb := '{}'::jsonb;
        reported jsonb := 'null'::jsonb;
        cur jsonb; key text; lk text; entry jsonb;
        at_ms double precision; ms double precision;
        open_flag boolean; open_item text; open_at double precision;
        desk_open boolean; job_open boolean; job_holders int := 0;
        gpu_jobs jsonb := '{}'::jsonb; rec_stands boolean;
        stated_phase text; stated_door text;
        phase_at double precision; door_at double precision;
        worker_ro boolean; ro_at double precision;
        wstart double precision; sort_start double precision;
        past_start boolean; e2 jsonb;
        shade_steps int[] := ARRAY[58, 42, 68, 32, 50, 74];
        desk_workers jsonb; rec jsonb;
        -- The house's desks (GR #1436): the declared
        -- population, statefold.HOUSE_DESKS in SQL form —
        -- the same names in the same order, held to one
        -- output by the parity fixture. A desk stands
        -- because it exists. The record's desk set is
        -- this population plus any foreign desk standing
        -- on a lifecycle-carrying worker (GR #1323's
        -- automatic presence), computed below as
        -- desk_names; no other fact keys a desk.
        house_desks text[] := ARRAY[
            'Main Chat', 'DepthDriver', 'GameRight',
            'WhatDwellsBelow', 'Marketing', 'Cutter',
            'The Critic', 'Man on the Street', 'Isekai'];
        desk_names text[] := '{}';
        open_workers int := 0;
        stale_workers int := 0;
        head_at double precision;
        stale_flag boolean;
        workers jsonb := '{}'::jsonb;
        desks jsonb := '{}'::jsonb;
        lc_map jsonb; lc_ord jsonb;
        idx int; dlast jsonb; style jsonb; wh jsonb;
        journal_hour int := 0; journal_latest jsonb;
        journal_kinds jsonb := '[]'::jsonb;
    BEGIN
        -- Pass 1 (GR #1300, set-based): the direct lists,
        -- the faces, the desks' last moments, and the
        -- triggers' evidence, read off the staged facts in
        -- grouped passes. Each value is the fold's own:
        -- the latest qualifying event's, in the fold's
        -- order (occurred_at, then seq), or an aggregate
        -- over the worker's events. The per-event form
        -- this replaces copied the whole accumulator on
        -- every event — quadratic at the live journal's
        -- scale; this form costs a handful of sorts over
        -- the staged facts, once.
        PERFORM signal_stage(p_max_seq, p_since);
        SELECT coalesce(state->'jobs', '{}'::jsonb) INTO gpu_jobs
            FROM sv_gpu_state;

        -- The window's head moment (GR #1365): the latest
        -- movement the staged facts carry — the stale
        -- aging's clock, the corpus's own, so the fold and
        -- the view age a record identically over the same
        -- window.
        SELECT max(occurred_at) INTO head_at FROM sv_facts;

        SELECT coalesce(jsonb_agg(x ORDER BY occurred_at, seq),
                        '[]'::jsonb)
            INTO fired
        FROM (
            SELECT jsonb_build_object(
                       'key', refs->>'trigger',
                       'repo', coalesce(repo_env, ''),
                       'at', occurred_at,
                       'outcome', coalesce(refs->>'outcome',
                                           'delivered'),
                       'detail', coalesce(refs->>'detail', '')) AS x,
                   occurred_at, seq
            FROM sv_facts
            WHERE ntype = 'trigger fired'
              AND coalesce(refs->>'trigger', '') <> ''
        ) t;

        SELECT coalesce(jsonb_object_agg(wh_key, wh_val),
                        '{}'::jsonb)
            INTO webhooks
        FROM (
            SELECT DISTINCT ON (k)
                   k AS wh_key,
                   jsonb_build_object(
                       'at', occurred_at,
                       'ms', occurred_at * 1000.0) AS wh_val
            FROM (
                SELECT signal_short_repo(
                           coalesce(repo_env, '')) AS k,
                       occurred_at, seq
                FROM sv_facts
                WHERE ingress = 'github-webhook'
                  AND ntype <> 'trigger fired'
                  AND occurred_at <> 0
            ) s
            ORDER BY k, occurred_at DESC, seq DESC
        ) t;

        SELECT coalesce(
                   (SELECT jsonb_build_object(
                               'at', occurred_at,
                               'ms', occurred_at * 1000.0)
                    FROM sv_facts
                    WHERE provenance = 'reported'
                      AND occurred_at <> 0
                    ORDER BY occurred_at DESC, seq DESC
                    LIMIT 1),
                   'null'::jsonb)
            INTO reported;

        SELECT coalesce(jsonb_object_agg(desk, dval),
                        '{}'::jsonb)
            INTO dacc
        FROM (
            SELECT desk,
                   jsonb_build_object(
                       'last', max(occurred_at)) AS dval
            FROM sv_facts
            WHERE desk IS NOT NULL
              AND ntype NOT IN ('principal directed',
                            'principal facepalm')
            GROUP BY desk
        ) t;

        WITH wf AS (
            SELECT *, desk || '|' || worker AS wkey,
                   occurred_at * 1000.0 AS event_ms
            FROM sv_facts
            WHERE worker IS NOT NULL AND desk IS NOT NULL
        ),
        agg AS (
            SELECT wkey, desk, worker,
                   max(occurred_at) AS last_at,
                   max(event_ms) AS last_move_ms,
                   bool_or(ingress = 'runtime') AS runtime_seen,
                   bool_or(ntype IN ('worker heartbeat missed',
                                     'worker died')) AS runtime_dead,
                   (array_agg(seq ORDER BY occurred_at, seq))[1]
                       AS first_seq,
                   min(occurred_at) AS first_at
            FROM wf
            GROUP BY wkey, desk, worker
        ),
        label_pick AS (
            SELECT DISTINCT ON (wkey) wkey, label AS v
            FROM wf
            WHERE label IS NOT NULL
              AND trim(label)
                  !~* '^TASK\\s*\\([^)]*\\)\\s*:?\\s*$'
            ORDER BY wkey, occurred_at DESC, seq DESC
        ),
        line_pick AS (
            SELECT DISTINCT ON (wkey) wkey, served_line AS v
            FROM wf
            WHERE served_line IS NOT NULL AND served_line <> ''
            ORDER BY wkey, occurred_at DESC, seq DESC
        ),
        activity_pick AS (
            SELECT DISTINCT ON (wkey)
                   wkey, coalesce(summary, '') AS v
            FROM wf
            WHERE ntype = 'worker activity'
              AND trim(coalesce(summary, ''))
                  <> 'nothing_to_do'
            ORDER BY wkey, occurred_at DESC, seq DESC
        ),
        screen_pick AS (
            SELECT DISTINCT ON (wkey)
                   wkey,
                   coalesce(summary, '') AS s_screen,
                   coalesce(refs->>'screen_status', '')
                       AS s_status,
                   event_ms AS s_at
            FROM wf
            WHERE ntype = 'worker screen'
            ORDER BY wkey, occurred_at DESC, seq DESC
        ),
        scan_pick AS (
            SELECT DISTINCT ON (wkey)
                   wkey,
                   item_repo || ' #'
                       || signal_num_text(
                              to_jsonb(item_number)) AS v
            FROM wf
            WHERE item_key IS NOT NULL
              AND item_kind <> 'job'
              AND coalesce(item_repo, '') <> ''
              AND item_number IS NOT NULL
            ORDER BY wkey, occurred_at DESC, seq DESC
        ),
        direct_agg AS (
            SELECT wkey,
                   jsonb_agg(jsonb_build_object(
                                 'at', event_ms, 'n', ntype)
                             ORDER BY occurred_at, seq)
                       AS direct
            FROM wf
            GROUP BY wkey
        ),
        built AS (
            SELECT a.wkey,
                   jsonb_build_object(
                       'desk', a.desk, 'name', a.worker,
                       'last', a.last_at,
                       'label', coalesce(lp.v, ''),
                       'line', coalesce(lnp.v, ''),
                       'activity', coalesce(ap.v, ''),
                       'screen', coalesce(sp.s_screen, ''),
                       'screenStatus',
                           coalesce(sp.s_status, ''),
                       'screenAt', coalesce(sp.s_at, 0),
                       'lastMove', a.last_at,
                       'lastMoveMs', a.last_move_ms,
                       'scanRef', coalesce(scp.v, ''),
                       'direct', da.direct,
                       'runtimeSeen', a.runtime_seen,
                       'runtimeDead', a.runtime_dead,
                       'items', '[]'::jsonb) AS acc,
                   a.first_at, a.first_seq
            FROM agg a
            LEFT JOIN label_pick lp ON lp.wkey = a.wkey
            LEFT JOIN line_pick lnp ON lnp.wkey = a.wkey
            LEFT JOIN activity_pick ap ON ap.wkey = a.wkey
            LEFT JOIN screen_pick sp ON sp.wkey = a.wkey
            LEFT JOIN scan_pick scp ON scp.wkey = a.wkey
            JOIN direct_agg da ON da.wkey = a.wkey
        )
        SELECT coalesce(jsonb_object_agg(wkey, acc),
                        '{}'::jsonb),
               coalesce(jsonb_agg(to_jsonb(wkey)
                                  ORDER BY first_at, first_seq),
                        '[]'::jsonb)
            INTO wacc, worder
        FROM built;

        -- The lifecycles' final states, from the walk.
        FOR f IN
            SELECT DISTINCT ON (worker_key) worker_key, state
            FROM signal_lifecycle_steps(p_max_seq, p_since)
            ORDER BY worker_key, seq DESC
        LOOP
            lc_by_worker := jsonb_set(lc_by_worker, ARRAY[f.worker_key],
                                      f.state->f.worker_key);
        END LOOP;

        -- The items' final states, from their walk.
        FOR f IN
            SELECT DISTINCT ON (item_key) item_key, state
            FROM signal_item_steps(p_max_seq, p_since)
            ORDER BY item_key, seq DESC
        LOOP
            item_state := f.state;
            items := jsonb_set(items, ARRAY[f.item_key], jsonb_build_object(
                'key', item_state->>'key',
                'repo', item_state->>'repo',
                'number', item_state->'number',
                'kind', item_state->>'kind',
                'url', item_state->>'url',
                'title', item_state->>'title',
                'latest', CASE WHEN item_state->'latestType' IS NULL
                                    OR item_state->'latestType' = 'null'::jsonb
                               THEN NULL ELSE jsonb_build_object(
                                   'type', item_state->>'latestType',
                                   'occurred_at', item_state->'latestAt')
                          END,
                'workLatest', CASE WHEN item_state->'workType' IS NULL
                                        OR item_state->'workType' = 'null'::jsonb
                                   THEN NULL ELSE jsonb_build_object(
                                       'type', item_state->>'workType',
                                       'occurred_at', item_state->'workAt')
                              END,
                'prState', item_state->>'prState',
                'desk', item_state->>'desk',
                'worker', item_state->>'worker',
                'line', item_state->>'line',
                'lineSource', item_state->>'lineSource',
                'jobStartedAt', item_state->'jobMin'));
        END LOOP;

        -- The finish pass's first half: the items name
        -- their holders — a holder the direct pass never
        -- saw stands as a stub — in the items' own
        -- first-seen order.
        FOR f IN
            SELECT s.item_key AS ikey, it.rec AS irec
            FROM (
                SELECT DISTINCT ON (item_key) item_key,
                       occurred_at AS first_at, seq AS first_seq
                FROM signal_item_steps(p_max_seq, p_since)
                ORDER BY item_key, occurred_at, seq
            ) s
            JOIN LATERAL (SELECT items->s.item_key AS rec) it ON true
            ORDER BY s.first_at, s.first_seq
        LOOP
            IF f.irec->>'worker' IS NULL
               OR f.irec->>'desk' IS NULL THEN
                CONTINUE;
            END IF;
            key := (f.irec->>'desk') || '|' || (f.irec->>'worker');
            cur := wacc->key;
            IF cur IS NULL THEN
                cur := jsonb_build_object(
                    'desk', f.irec->>'desk',
                    'name', f.irec->>'worker',
                    'last', NULL, 'label', '', 'line', '',
                    'activity', '', 'screen', '', 'screenStatus', '',
                    'screenAt', 0, 'lastMove', NULL, 'lastMoveMs', 0,
                    'scanRef', '', 'direct', '[]'::jsonb,
                    'runtimeSeen', false, 'runtimeDead', false,
                    'items', '[]'::jsonb);
                worder := worder || to_jsonb(key);
            END IF;
            cur := jsonb_set(cur, '{items}',
                             (cur->'items') || to_jsonb(f.ikey));
            ms := (f.irec->'latest'->>'occurred_at')::double precision;
            IF cur->'last' = 'null'::jsonb OR cur->'last' IS NULL
               OR ms > (cur->>'last')::double precision THEN
                cur := jsonb_set(cur, '{last}', to_jsonb(ms));
            END IF;
            wacc := jsonb_set(wacc, ARRAY[key], cur);
        END LOOP;

        -- The open pass and the worker records.
        FOR key IN SELECT jsonb_array_elements_text(worder) LOOP
            cur := wacc->key;
            entry := lc_by_worker->key;
            lc_map := coalesce(entry->'map', '{}'::jsonb);
            lc_ord := coalesce(entry->'order', '[]'::jsonb);
            open_flag := false; open_item := NULL; open_at := -1;
            desk_open := false; job_open := false;
            stated_phase := ''; stated_door := '';
            phase_at := -1; door_at := -1;
            worker_ro := false; ro_at := -1;
            FOR lk IN SELECT jsonb_array_elements_text(lc_ord) LOOP
                e2 := lc_map->lk;
                IF e2->>'last' = 'worker started' THEN
                    -- The standing's kind (GR #1365, the
                    -- fold's own rule): a lifecycle keyed by
                    -- no item, or by an item that is not a
                    -- queue job, is a desk worker's; a
                    -- standing that comes only from queue
                    -- jobs is a job holder's. A lifecycle on
                    -- an item the board has closed confers
                    -- no standing at all (GR #1539), and a
                    -- job lifecycle stands only while the
                    -- channel's own jobs map holds the job
                    -- queued or running (GR #1540).
                    rec := items->lk;
                    rec_stands := true;
                    IF rec IS NOT NULL AND rec <> 'null'::jsonb
                       AND (coalesce(rec->>'prState', '')
                                IN ('merged', 'closed')
                            OR signal_norm_type(coalesce(
                                   rec->'workLatest'->>'type', ''))
                               = 'issue closed') THEN
                        rec_stands := false;
                    ELSIF lk <> '' AND rec IS NOT NULL
                          AND rec <> 'null'::jsonb
                          AND coalesce(rec->>'kind', '') = 'job'
                          AND gpu_jobs ? substring(lk from 5) THEN
                        rec_stands := coalesce(
                            gpu_jobs->substring(lk from 5)->>'status',
                            '') IN ('queued', 'running');
                    END IF;
                    IF rec_stands THEN
                        open_flag := true;
                        IF lk = '' OR items->lk IS NULL
                           OR items->lk = 'null'::jsonb
                           OR coalesce(items->lk->>'kind', '')
                              <> 'job' THEN
                            desk_open := true;
                        ELSE
                            job_open := true;
                        END IF;
                    END IF;
                    IF rec_stands
                       AND coalesce(e2->>'phase', '') <> ''
                       AND (e2->>'at')::double precision >= phase_at THEN
                        phase_at := (e2->>'at')::double precision;
                        stated_phase := e2->>'phase';
                    END IF;
                    IF rec_stands
                       AND coalesce(e2->>'door', '') <> ''
                       AND (e2->>'at')::double precision >= door_at THEN
                        door_at := (e2->>'at')::double precision;
                        stated_door := e2->>'door';
                    END IF;
                    -- The worker's read-only standing (GR
                    -- #1455), in the phase's own form: the
                    -- newest open lifecycle's standing
                    -- stands.
                    IF (e2->>'at')::double precision >= ro_at THEN
                        ro_at := (e2->>'at')::double precision;
                        worker_ro := coalesce(
                            (e2->>'readonly')::boolean, false);
                    END IF;
                    rec := items->lk;
                    IF rec_stands AND rec IS NOT NULL
                       AND rec <> 'null'::jsonb
                       AND (rec->'latest'->>'occurred_at')::double precision
                           * 1000.0 >= open_at THEN
                        open_at := (rec->'latest'->>'occurred_at')
                                   ::double precision * 1000.0;
                        open_item := lk;
                    END IF;
                END IF;
            END LOOP;
            FOR lk IN SELECT jsonb_array_elements_text(cur->'items') LOOP
                rec := items->lk;
                rec_stands := rec->>'kind' = 'job' AND (
                    CASE WHEN gpu_jobs ? substring(lk from 5)
                         THEN coalesce(
                                  gpu_jobs->substring(lk from 5)
                                      ->>'status', '')
                              IN ('queued', 'running')
                         ELSE signal_type_class(
                                  rec->'latest'->>'type')
                              <> 'terminal' END);
                IF rec_stands THEN
                    open_flag := true;
                    job_open := true;
                    IF (rec->'latest'->>'occurred_at')::double precision
                           * 1000.0 >= open_at THEN
                        open_at := (rec->'latest'->>'occurred_at')
                                   ::double precision * 1000.0;
                        open_item := lk;
                    END IF;
                END IF;
            END LOOP;
            wstart := NULL;
            FOR lk IN SELECT jsonb_array_elements_text(lc_ord) LOOP
                e2 := lc_map->lk;
                IF e2->>'last' = 'worker started'
                   AND e2->'startedAt' IS NOT NULL
                   AND e2->'startedAt' <> 'null'::jsonb
                   AND (e2->>'startedAt')::double precision <> 0 THEN
                    wstart := least(
                        coalesce(wstart, (e2->>'startedAt')
                                 ::double precision),
                        (e2->>'startedAt')::double precision);
                END IF;
            END LOOP;
            IF wstart IS NULL AND open_flag AND open_item IS NOT NULL THEN
                rec := items->open_item;
                IF rec IS NOT NULL AND rec->>'kind' = 'job' THEN
                    wstart := (rec->>'jobStartedAt')::double precision;
                END IF;
            END IF;
            past_start := false;
            IF wstart IS NOT NULL THEN
                SELECT EXISTS (
                    SELECT 1 FROM jsonb_array_elements(cur->'direct') d
                    WHERE (d->>'at')::double precision > wstart
                      AND d->>'n' <> 'worker started')
                INTO past_start;
            END IF;
            sort_start := NULL;
            FOR lk IN SELECT jsonb_object_keys(lc_map) LOOP
                e2 := lc_map->lk;
                IF e2->'startedAt' IS NOT NULL
                   AND e2->'startedAt' <> 'null'::jsonb
                   AND (e2->>'startedAt')::double precision <> 0 THEN
                    sort_start := least(
                        coalesce(sort_start, (e2->>'startedAt')
                                 ::double precision),
                        (e2->>'startedAt')::double precision);
                END IF;
            END LOOP;
            IF sort_start IS NULL THEN
                IF jsonb_array_length(cur->'direct') > 0 THEN
                    sort_start := (cur->'direct'->0->>'at')
                                  ::double precision;
                ELSE
                    sort_start := 0;
                END IF;
            END IF;
            -- The stale aging (GR #1365): an open desk
            -- worker whose last movement stands more than
            -- the stale age (7200 seconds —
            -- statefold.STALE_AGE_SECONDS, the same named
            -- value in both forms) behind the window's head
            -- moment no longer counts as running; it stands
            -- marked, and counted beside the running
            -- figure. A job holder's standing is the
            -- queue's own story and never ages here.
            stale_flag := open_flag
                AND NOT (job_open AND NOT desk_open)
                AND cur->'last' IS NOT NULL
                AND cur->'last' <> 'null'::jsonb
                AND head_at IS NOT NULL
                AND (coalesce((cur->>'runtimeDead')::boolean, false)
                     OR (NOT coalesce((cur->>'runtimeSeen')::boolean,
                                       false)
                         AND head_at
                             - (cur->>'last')::double precision
                             > 7200.0));
            rec := jsonb_build_object(
                'key', key, 'desk', cur->>'desk',
                'name', cur->>'name', 'shade', 0,
                'open', open_flag,
                'jobHolder', open_flag AND job_open
                             AND NOT desk_open,
                'runtimeDead', coalesce(
                    (cur->>'runtimeDead')::boolean, false),
                'runtimeSeen', coalesce(
                    (cur->>'runtimeSeen')::boolean, false),
                'stale', stale_flag,
                'staleSince', CASE WHEN stale_flag
                                   THEN cur->'last'
                                   ELSE 'null'::jsonb END,
                'openItem', open_item,
                'statedPhase', stated_phase,
                'statedDoor', stated_door,
                'readonly', worker_ro,
                'lifecycles', lc_map, 'last', cur->'last',
                'items', cur->'items',
                'face', jsonb_build_object(
                    'label', cur->>'label', 'line', cur->>'line',
                    'activity', cur->>'activity',
                    'screen', cur->>'screen',
                    'screenStatus', cur->>'screenStatus',
                    'screenAt', cur->'screenAt',
                    'lastMove', cur->'lastMove'),
                'scanRef', cur->>'scanRef',
                'sortStart', sort_start,
                'directPastStart', past_start);
            workers := jsonb_set(workers, ARRAY[key], rec);
            IF open_flag THEN
                -- The counts' worker figure is the desk
                -- workers alone (GR #1365); the job holders
                -- stand counted beside it, distinct — and
                -- the stale-aged beside both (GR #1365),
                -- never inside the running figure.
                IF job_open AND NOT desk_open THEN
                    job_holders := job_holders + 1;
                ELSIF stale_flag THEN
                    stale_workers := stale_workers + 1;
                ELSE
                    open_workers := open_workers + 1;
                END IF;
            END IF;
        END LOOP;

        -- The record's desk set (GR #1436): the declared
        -- population, plus any foreign desk standing on a
        -- lifecycle-carrying worker (GR #1323) — a worker
        -- whose lifecycles map stands non-empty. A name
        -- carried by no worker, or only by job holders,
        -- stands in no desk.
        SELECT coalesce(array_agg(n), '{}')
            INTO desk_names
        FROM (
            SELECT unnest(house_desks) AS n
            UNION
            SELECT value->>'desk'
            FROM jsonb_each(workers)
            WHERE value->'lifecycles' IS NOT NULL
              AND value->'lifecycles' <> '{}'::jsonb
              AND coalesce(value->>'desk', '') <> ''
        ) u;

        -- The desks: the set above, each with its style,
        -- the worker lists in creation order with their
        -- shades, the last moment standing. A worker
        -- under a name outside the set joins no desk's
        -- list; a desk no fact names stands empty, its
        -- last moment null.
        FOR key IN
            SELECT unnest(desk_names) AS name
        LOOP
            desk_workers := '[]'::jsonb;
            idx := 0;
            FOR lk IN SELECT jsonb_array_elements_text(worder) LOOP
                IF workers->lk->>'desk' = key THEN
                    desk_workers := desk_workers || to_jsonb(lk);
                    workers := jsonb_set(workers, ARRAY[lk, 'shade'],
                        to_jsonb(shade_steps[(idx % 6) + 1]));
                    idx := idx + 1;
                END IF;
            END LOOP;
            dlast := dacc->key->'last';
            FOR lk IN SELECT jsonb_array_elements_text(desk_workers) LOOP
                IF workers->lk->'last' IS NOT NULL
                   AND workers->lk->'last' <> 'null'::jsonb
                   AND (dlast IS NULL OR dlast = 'null'::jsonb
                        OR (workers->lk->>'last')::double precision
                           > (dlast #>> '{}')::double precision) THEN
                    dlast := workers->lk->'last';
                END IF;
            END LOOP;
            desks := jsonb_set(desks, ARRAY[key], jsonb_build_object(
                'name', key,
                'style', signal_desk_style(key),
                'workers', desk_workers, 'last', dlast));
        END LOOP;

        -- The triggers' record in its served shape.
        wh := '{}'::jsonb;
        FOR key IN SELECT jsonb_object_keys(webhooks) LOOP
            wh := jsonb_set(wh, ARRAY[key], webhooks->key->'at');
        END LOOP;

        -- The journal's own intake over the window (GR
        -- #1515): the fold's journal_evidence in SQL — the
        -- count in the head's trailing hour (head_at, the
        -- corpus's own latest movement, read above), the
        -- latest entry in the fold's order (occurred_at,
        -- then seq), and the kinds' counts, largest first,
        -- the kind's name breaking a tie, six deep.
        SELECT count(*) INTO journal_hour FROM sv_facts
        WHERE occurred_at >= head_at - 3600.0;
        SELECT jsonb_build_object(
                   'type', ntype, 'at', occurred_at)
            INTO journal_latest
        FROM sv_facts
        ORDER BY occurred_at DESC, seq DESC
        LIMIT 1;
        SELECT coalesce(jsonb_agg(x ORDER BY rk),
                        '[]'::jsonb)
            INTO journal_kinds
        FROM (
            SELECT jsonb_build_object(
                       'type', ntype, 'count', c) AS x,
                   row_number() OVER (
                       ORDER BY c DESC, ntype ASC) AS rk
            FROM (
                SELECT ntype, count(*) AS c
                FROM sv_facts GROUP BY ntype
            ) g
        ) k
        WHERE rk <= 6;
        RETURN jsonb_build_object(
            'items', items, 'workers', workers, 'desks', desks,
            'gpu', signal_gpu_record(p_max_seq, p_since),
            'triggers', jsonb_build_object(
                'fired', fired, 'webhooks', wh,
                'reported', CASE WHEN reported = 'null'::jsonb
                                 THEN 'null'::jsonb
                                 ELSE reported->'at' END),
            'counts', jsonb_build_object(
                'desks', coalesce(array_length(desk_names, 1), 0),
                'workers', open_workers,
                'jobHolders', job_holders,
                'workersStale', stale_workers),
            'windowEvents', (SELECT count(*) FROM events
                             WHERE occurred_at >= p_since
                               AND seq <= p_max_seq),
            'journal', jsonb_build_object(
                'total', (SELECT count(*) FROM events
                          WHERE seq <= p_max_seq),
                'window', (SELECT count(*) FROM sv_facts),
                'lastHour', journal_hour,
                'latest', journal_latest,
                'kinds', journal_kinds));
    END $$
    """,
)

#: The series machinery, the record, and the view.
#: Appended to the schema in order.
SERIES_AND_VIEW: tuple[str, ...] = (
    # ------------------------------------------------------
    # The monitors' series over given moments: the two
    # walks' steps are materialized once, the standing
    # state is built at the first moment, and the steps
    # inside the span apply one by one — the fold's own
    # incremental pass (finish-and-count at each sample),
    # so the chart and the scene cannot disagree.
    # ------------------------------------------------------
    """
    CREATE OR REPLACE FUNCTION signal_series_json(
        p_max_seq bigint, p_since double precision,
        p_moments double precision[], p_samples jsonb)
    RETURNS jsonb LANGUAGE plpgsql AS $$
    DECLARE
        max_moment double precision;
        pts jsonb := '[]'::jsonb;
        mi int; moment double precision;
        s record; smp jsonb;
        users_val int; dcount int; wcount int;
        -- The house's desks (GR #1436): the declared
        -- population, statefold.HOUSE_DESKS in SQL form.
        house_desks text[] := ARRAY[
            'Main Chat', 'DepthDriver', 'GameRight',
            'WhatDwellsBelow', 'Marketing', 'Cutter',
            'The Critic', 'Man on the Street', 'Isekai'];
    BEGIN
        PERFORM signal_stage(p_max_seq, p_since);
        SELECT max(x) INTO max_moment FROM unnest(p_moments) AS x;
        DROP TABLE IF EXISTS sv_steps;
        DROP TABLE IF EXISTS sv_lc;
        DROP TABLE IF EXISTS sv_items;
        CREATE TEMP TABLE sv_steps (
            at double precision, seq bigint, kind text,
            wkey text, wdesk text, wkeys jsonb,
            ikey text, ikind text, iworker text, idesk text,
            ilatest_class text, iwork_class text
        ) ON COMMIT DROP;
        CREATE TEMP TABLE sv_lc (
            wkey text PRIMARY KEY, desk text, keys jsonb
        ) ON COMMIT DROP;
        CREATE TEMP TABLE sv_items (
            ikey text PRIMARY KEY, kind text, worker text,
            desk text, latest_class text, work_class text
        ) ON COMMIT DROP;
        DROP TABLE IF EXISTS sv_item_kind;
        CREATE TEMP TABLE sv_item_kind (
            ikey text PRIMARY KEY, kind text
        ) ON COMMIT DROP;
        INSERT INTO sv_item_kind
            SELECT DISTINCT ON (item_key) item_key,
                   state->>'kind'
            FROM signal_item_steps(p_max_seq, p_since)
            ORDER BY item_key, seq;
        -- The items' board closure by moment (GR #1539):
        -- a lifecycle standing on an item the board has
        -- closed confers no standing, in the series as in
        -- the subjects — the item steps' own states, judged
        -- at the counted moment, as the fold's prefix fold
        -- judges them.
        DROP TABLE IF EXISTS sv_item_closed;
        CREATE TEMP TABLE sv_item_closed (
            ikey text, at double precision, seq bigint,
            closed boolean
        ) ON COMMIT DROP;
        INSERT INTO sv_item_closed
            SELECT item_key, occurred_at, seq,
                   coalesce(state->>'prState', '')
                       IN ('merged', 'closed')
                   OR signal_norm_type(
                          coalesce(state->>'workType', ''))
                      = 'issue closed'
            FROM signal_item_steps(p_max_seq, p_since)
            WHERE occurred_at <= max_moment;
        CREATE INDEX sv_item_closed_key
            ON sv_item_closed (ikey, at, seq);
        INSERT INTO sv_steps (at, seq, kind, wkey, wdesk, wkeys)
            SELECT occurred_at, seq, 'lc', worker_key, desk,
                   (SELECT coalesce(jsonb_agg(m.key), '[]'::jsonb)
                    FROM jsonb_each(
                             coalesce(
                                 state->worker_key->'map',
                                 '{}'::jsonb)) m
                    WHERE m.value->>'last' = 'worker started')
            FROM signal_lifecycle_steps(p_max_seq, p_since)
            WHERE occurred_at <= max_moment;
        INSERT INTO sv_steps (at, seq, kind, ikey, ikind,
                              iworker, idesk, ilatest_class,
                              iwork_class)
            SELECT occurred_at, seq, 'item', item_key,
                   state->>'kind', state->>'worker', state->>'desk',
                   signal_type_class(state->>'latestType'),
                   CASE WHEN state->'workType' IS NULL
                             OR state->'workType' = 'null'::jsonb
                        THEN NULL
                        ELSE signal_type_class(state->>'workType') END
            FROM signal_item_steps(p_max_seq, p_since)
            WHERE occurred_at <= max_moment;
        FOR mi IN 1 .. array_length(p_moments, 1) LOOP
            moment := p_moments[mi];
            FOR s IN SELECT * FROM sv_steps
                     WHERE at <= moment ORDER BY at, seq LOOP
                IF s.kind = 'lc' THEN
                    INSERT INTO sv_lc VALUES (
                        s.wkey, s.wdesk, s.wkeys)
                    ON CONFLICT (wkey)
                    DO UPDATE SET keys = EXCLUDED.keys;
                ELSE
                    INSERT INTO sv_items VALUES (
                        s.ikey, s.ikind, s.iworker, s.idesk,
                        s.ilatest_class, s.iwork_class)
                    ON CONFLICT (ikey)
                    DO UPDATE SET kind = EXCLUDED.kind,
                        worker = EXCLUDED.worker,
                        desk = EXCLUDED.desk,
                        latest_class = EXCLUDED.latest_class,
                        work_class = EXCLUDED.work_class;
                END IF;
            END LOOP;
            DELETE FROM sv_steps WHERE at <= moment;
            -- The workers figure is the desk workers alone
            -- (GR #1365): a standing that comes only from
            -- queue jobs is a job holder's, counted in the
            -- record's counts, not in the series' workers.
            -- A standing on an item the board has closed by
            -- this moment confers nothing (GR #1539), as
            -- the fold's prefix fold judges it.
            SELECT count(*) INTO wcount
FROM sv_lc w
            WHERE EXISTS (
                SELECT 1
                FROM jsonb_array_elements_text(w.keys) k
                WHERE (k = '' OR coalesce(
                           (SELECT kind FROM sv_item_kind
                            WHERE ikey = k), '') <> 'job')
                  AND NOT coalesce((
                          SELECT c.closed FROM sv_item_closed c
                          WHERE c.ikey = k AND c.at <= moment
                          ORDER BY c.at DESC, c.seq DESC
                          LIMIT 1), false));
            -- The desks figure at a moment (GR #1436):
            -- the declared population, standing at every
            -- moment by existing, plus any foreign desk
            -- whose lifecycle standing has begun by the
            -- moment (GR #1323) — the lifecycle steps
            -- applied so far name them, as the fold's
            -- finish reads its own desks. A foreign
            -- desk's standing on items the board has
            -- closed by the moment confers nothing
            -- (GR #1539), as the workers figure above
            -- judges it; the declared population stands
            -- regardless — desks never dissolve.
            SELECT count(*) INTO dcount FROM (
                SELECT unnest(house_desks) AS desk
                UNION
                SELECT wdesk FROM sv_lc w
                WHERE wdesk IS NOT NULL
                  AND EXISTS (
                      SELECT 1
                      FROM jsonb_array_elements_text(w.keys) k
                      WHERE NOT coalesce((
                              SELECT c.closed FROM sv_item_closed c
                              WHERE c.ikey = k AND c.at <= moment
                              ORDER BY c.at DESC, c.seq DESC
                              LIMIT 1), false))
            ) u;
            users_val := 0;
            IF p_samples IS NOT NULL
               AND jsonb_array_length(p_samples) > 0 THEN
                users_val := (p_samples->0->>'viewers')::int;
                FOR smp IN SELECT value
                           FROM jsonb_array_elements(p_samples) LOOP
                    IF (smp->>'at')::double precision <= moment THEN
                        users_val := (smp->>'viewers')::int;
                    END IF;
                END LOOP;
            END IF;
            pts := pts || jsonb_build_object(
                't', moment * 1000.0, 'desks', dcount,
                'workers', wcount, 'users', users_val);
        END LOOP;
        DROP TABLE IF EXISTS sv_steps;
        DROP TABLE IF EXISTS sv_lc;
        DROP TABLE IF EXISTS sv_items;
        DROP TABLE IF EXISTS sv_item_kind;
        DROP TABLE IF EXISTS sv_item_closed;
        RETURN jsonb_build_object(
            't0', p_moments[1] * 1000.0,
            't1', p_moments[array_length(p_moments, 1)] * 1000.0,
            'pts', pts);
    END $$
    """,
    # ------------------------------------------------------
    # The record: the subjects, the figures, and the
    # default series (the last 10 minutes, 41 points at
    # 15-second spacing), assembled at one head.
    # ------------------------------------------------------
    """
    CREATE OR REPLACE FUNCTION signal_record(
        p_max_seq bigint, p_since double precision,
        p_now double precision, p_samples jsonb)
    RETURNS jsonb LANGUAGE plpgsql AS $$
    DECLARE
        result jsonb;
    BEGIN
        -- The stage stands as this function's own first
        -- statement: the assembly's reads below, and the
        -- consumers', read the staged rows a statement
        -- later — never inside the statement whose calls
        -- staged them, where rows written mid-statement
        -- are invisible to that statement's other reads
        -- (GR #1300).
        PERFORM signal_stage(p_max_seq, p_since);
        SELECT signal_subjects(p_max_seq, p_since)
               || jsonb_build_object(
                   'figures', signal_figures(
                       p_max_seq, p_since, p_now),
                   'series', signal_series_json(
                       p_max_seq, p_since,
                       ARRAY(SELECT p_now - 600.0 + i * 15.0
                             FROM generate_series(0, 40) AS i),
                       p_samples))
            INTO result;
        RETURN result;
    END $$
    """,
    """
    CREATE OR REPLACE FUNCTION signal_long_series(
        p_max_seq bigint, p_since double precision,
        p_now double precision, p_samples jsonb)
    RETURNS jsonb LANGUAGE sql AS $$
        SELECT signal_series_json(
            p_max_seq, p_since,
            ARRAY(SELECT p_now - 86400.0 + i * 900.0
                  FROM generate_series(0, 96) AS i),
            p_samples)
    $$
    """,
    """
    CREATE OR REPLACE FUNCTION signal_counts_at(
        p_max_seq bigint, p_since double precision,
        p_at double precision, p_samples jsonb)
    RETURNS jsonb LANGUAGE plpgsql AS $$
    DECLARE
        series jsonb := signal_series_json(
            p_max_seq, p_since, ARRAY[p_at], p_samples);
    BEGIN
        RETURN jsonb_build_object(
            'desks', (series->'pts'->0->>'desks')::int,
            'workers', (series->'pts'->0->>'workers')::int);
    END $$
    """,
    # ------------------------------------------------------
    # The view itself: one row, the record at the
    # journal's head over the standing 24-hour window —
    # the record and the head it stands at are one
    # snapshot of one statement.
    # ------------------------------------------------------
    """
    CREATE OR REPLACE VIEW signal_state AS
    SELECT
        (SELECT max(seq) FROM events) AS latest,
        signal_record(
            (SELECT max(seq) FROM events),
            extract(epoch FROM now()) - 86400.0,
            extract(epoch FROM now()),
            (SELECT coalesce(jsonb_agg(
                        jsonb_build_object(
                            'at', at, 'viewers', viewers)
                        ORDER BY id), '[]'::jsonb)
             FROM viewer_samples
             WHERE at >= extract(epoch FROM now())
                         - 86400.0 - 3600.0)) AS record
    """,
)


#: The bounded initial record and its maintained cache
#: (GR #1354). Appended last: the derivation reads the
#: helpers and the record function the earlier families
#: define.
INITIAL_VIEW: tuple[str, ...] = (
    # ------------------------------------------------------
    # The cache: one row, the bounded record as last
    # refreshed, the head it stands at, and the moment it
    # was computed. The refresh is the pump's act (the
    # publisher's, on the append signal's cadence); the
    # initial read is this row alone — one indexed read of
    # a present-sized record, inside the Author's 0.5s bar
    # at any journal scale, because its cost is the
    # present's size, never the journal's.
    # ------------------------------------------------------
    """
    CREATE TABLE IF NOT EXISTS signal_initial_cache (
        id INT PRIMARY KEY,
        seq BIGINT NOT NULL,
        record JSONB NOT NULL,
        computed_at DOUBLE PRECISION NOT NULL
    )
    """,
    # ------------------------------------------------------
    # The derivation: statefold.bounded_record, in SQL —
    # the whole record bounded to the present set (the
    # open workers whole, their items and the desk-level
    # items still standing open, the desks with their
    # worker lists bounded to the open set, the triggers'
    # latest firing per trigger and repo, and the small
    # aggregates whole). A pure function of the record, so
    # the paint and the record it previews cannot disagree.
    # ------------------------------------------------------
    """
    CREATE OR REPLACE FUNCTION signal_bounded(r jsonb)
    RETURNS jsonb LANGUAGE plpgsql IMMUTABLE AS $$
    DECLARE
        open_workers jsonb;
        items jsonb;
        desks jsonb := '{}'::jsonb;
        fired jsonb;
        d record;
        kept_workers jsonb;
    BEGIN
        SELECT coalesce(jsonb_object_agg(key, value),
                        '{}'::jsonb)
            INTO open_workers
        FROM jsonb_each(coalesce(r->'workers', '{}'::jsonb))
        WHERE (value->>'open')::boolean;
        SELECT coalesce(jsonb_object_agg(key, value),
                        '{}'::jsonb)
            INTO items
        FROM jsonb_each(coalesce(r->'items', '{}'::jsonb)) e
        WHERE key IN (
                SELECT jsonb_array_elements_text(w->'items')
                FROM jsonb_each(open_workers) AS o(k, w))
           OR (nullif(e.value->>'worker', '') IS NULL
               AND nullif(e.value->>'desk', '') IS NOT NULL
               AND signal_type_class(signal_norm_type(
                       e.value->'workLatest'->>'type'))
                   IN ('move', 'wait', 'blocked'));
        FOR d IN SELECT key, value
                 FROM jsonb_each(coalesce(r->'desks',
                                          '{}'::jsonb))
        LOOP
            SELECT coalesce(jsonb_agg(x ORDER BY ord),
                            '[]'::jsonb)
                INTO kept_workers
            FROM (SELECT x, ord
                  FROM jsonb_array_elements_text(
                           coalesce(d.value->'workers',
                                    '[]'::jsonb))
                       WITH ORDINALITY AS t(x, ord)
                  WHERE open_workers ? x) s;
            desks := jsonb_set(desks, ARRAY[d.key],
                (d.value - 'workers')
                || jsonb_build_object('workers', kept_workers));
        END LOOP;
        SELECT coalesce(jsonb_agg(f ORDER BY at),
                        '[]'::jsonb)
            INTO fired
        FROM (
            SELECT DISTINCT ON (k, rp) f,
                   (f->>'at')::double precision AS at
            FROM (
                SELECT f,
                       coalesce(f->>'key', '') AS k,
                       coalesce(f->>'repo', '') AS rp
                FROM jsonb_array_elements(
                    coalesce(r->'triggers'->'fired',
                             '[]'::jsonb)) AS f
            ) s
            ORDER BY k, rp,
                     (f->>'at')::double precision DESC
        ) t;
        RETURN r || jsonb_build_object(
            'items', items,
            'workers', open_workers,
            'desks', desks,
            'triggers', coalesce(r->'triggers', '{}'::jsonb)
                || jsonb_build_object('fired', fired));
    END $$
    """,
    # ------------------------------------------------------
    # The refresh: the whole record at the head, bounded,
    # stored. One statement's snapshot throughout — the
    # stage stands as the first act, per the staged
    # family's discipline (GR #1300).
    # ------------------------------------------------------
    """
    CREATE OR REPLACE FUNCTION signal_refresh_initial(
        p_max_seq bigint, p_since double precision,
        p_now double precision, p_samples jsonb)
    RETURNS bigint LANGUAGE plpgsql AS $$
    DECLARE
        rec jsonb;
    BEGIN
        PERFORM signal_stage(p_max_seq, p_since);
        rec := signal_bounded(signal_record(
            p_max_seq, p_since, p_now, p_samples));
        INSERT INTO signal_initial_cache
            (id, seq, record, computed_at)
        VALUES (1, p_max_seq, rec, p_now)
        ON CONFLICT (id) DO UPDATE
            SET seq = EXCLUDED.seq,
                record = EXCLUDED.record,
                computed_at = EXCLUDED.computed_at;
        RETURN p_max_seq;
    END $$
    """,
)


#: The schema, in application order.
SCHEMA_STATEMENTS: tuple[str, ...] = (
    TABLES_AND_HELPERS + FACTS_AND_WALKS + ITEMS_AND_FIGURES
    + SUBJECTS + SERIES_AND_VIEW + INITIAL_VIEW
)
