from __future__ import annotations

SUBJECTS_WALKS =     """            SELECT DISTINCT ON (wkey)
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
"""
