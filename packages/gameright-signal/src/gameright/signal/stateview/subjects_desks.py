from __future__ import annotations

SUBJECTS_DESKS =     """                'runtimeSeen', coalesce(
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
    """
