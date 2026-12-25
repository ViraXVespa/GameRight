from __future__ import annotations

FACTS_AND_WALKS_LIFECYCLE: tuple[str, ...] = (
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
)
