from __future__ import annotations

SUBJECTS_STANDING =     """                    -- an item the board has closed confers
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
"""
