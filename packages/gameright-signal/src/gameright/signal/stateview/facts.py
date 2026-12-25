from __future__ import annotations

#: The facts, the two sequential walks (lifecycles, GPU), and
#: the interval machinery the series samples. Appended to the
#: schema in order.
FACTS_AND_WALKS_EVENTS: tuple[str, ...] = (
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
)
