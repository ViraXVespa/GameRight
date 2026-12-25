from __future__ import annotations

FACTS_AND_WALKS_GPU: tuple[str, ...] = (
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
)
