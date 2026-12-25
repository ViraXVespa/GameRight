from __future__ import annotations

#: The subjects assembly. Appended to the schema in order.
SUBJECTS_DIRECT =     """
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

        -- The tracked firings only (GR #1728, the receipts
        -- rule): the failed outcomes — refused, failed. A
        -- successful firing's receipt (delivered, quiet,
        -- latched, or one naming no outcome, which reads as
        -- delivered) stands in the journal as history and
        -- enters no standing evidence — the fold's
        -- TRACKED_FIRING_OUTCOMES in this leg's own form.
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
              AND coalesce(refs->>'outcome', 'delivered')
                  IN ('refused', 'failed')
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
"""
