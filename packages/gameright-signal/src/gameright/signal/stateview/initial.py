from __future__ import annotations

#: The bounded initial record and its maintained cache
#: (GR #1354). Appended last. Its refresh function is
#: retired with the window fold's composition (GR #1656,
#: completed by GR #1682); signal_bounded and the cache
#: stand, unread by any standing code.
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
    # latest tracked firing per trigger and repo (the failed
    # firings, GR #1728), and the small aggregates whole).
    # A pure function of the record, so the paint and the
    # record it previews cannot disagree.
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
    # The refresh function, retired (GR #1656, completed
    # by GR #1682): its only path to a record was
    # signal_record, retired in SERIES_AND_VIEW above,
    # and no standing code calls it — the serve's initial
    # read is statefold.bounded_record over the standing
    # record. The DROP removes what earlier opens created
    # on a standing deployment. signal_bounded and the
    # cache table stand: self-contained, consistent, and
    # unread; their removal is the fold/view layer's
    # general retirement (GR #1634), not this
    # completion's.
    # ------------------------------------------------------
    """
    DROP FUNCTION IF EXISTS signal_refresh_initial(
        bigint, double precision, double precision, jsonb);
    """,
)
