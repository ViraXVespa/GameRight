from __future__ import annotations

FACTS_AND_WALKS_CHANNEL: tuple[str, ...] = (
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
