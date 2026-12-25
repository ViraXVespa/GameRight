from __future__ import annotations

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
