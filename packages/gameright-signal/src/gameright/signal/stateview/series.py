from __future__ import annotations

#: The window fold's SQL composition, retired (GR #1656,
#: completed by GR #1682). Appended to the schema in order.
SERIES_AND_VIEW: tuple[str, ...] = (
    # ------------------------------------------------------
    # The view, the record function, and its sibling
    # readers, retired whole. The page reads standing
    # rows: the publisher's standing answer composes from
    # the standing projection's rows and the standing_samples table,
    # and no standing code calls signal_state,
    # signal_record, signal_long_series, or
    # signal_counts_at. Their CREATEs stand removed;
    # these DROPs, in dependency order (the view before
    # the function it reads; the series reader before the
    # function it called), remove what earlier opens
    # created on a standing deployment. GR #1656's first
    # form dropped signal_series_json while the other
    # three still called it, and a Postgres open died
    # inside this set (GR #1682); the retirement
    # completes here, all four at once.
    # ------------------------------------------------------
    """
    DROP VIEW IF EXISTS signal_state;
    """,
    """
    DROP FUNCTION IF EXISTS signal_long_series(
        bigint, double precision, double precision, jsonb);
    """,
    """
    DROP FUNCTION IF EXISTS signal_counts_at(
        bigint, double precision, double precision, jsonb);
    """,
    """
    DROP FUNCTION IF EXISTS signal_record(
        bigint, double precision, double precision, jsonb);
    """,
    """
    DROP FUNCTION IF EXISTS signal_series_json(
        bigint, double precision, double precision[], jsonb);
    -- Retired with the window fold (GR #1656). The page
    -- reads standing_samples.
    """,
)
