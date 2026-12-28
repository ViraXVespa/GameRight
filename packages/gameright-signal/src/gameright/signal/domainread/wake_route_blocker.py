from __future__ import annotations
from .wake_route_declare import WakeRoute


#: The blocker card's cross-desk branch (GR
#: #2184): a card blocked by a card under
#: another desk is a cross-desk collision and
#: routes to the Author's surface; a card
#: blocked under its own desk falls through to
#: the issue kinds' owning-desk route
#: (wake_route_kinds).
ROUTES: tuple[WakeRoute, ...] = (
    WakeRoute(6, """WHEN e.kind = 'blocker-card'
     AND e.refs ? 'blocked_by_number' THEN
    CASE WHEN (
        SELECT bow.name FROM assignments ba
        JOIN workers bow
          ON bow.id = ba.root_worker_id
        WHERE ba.repository_id = (
            SELECT bi.repository_id FROM issues bi
            JOIN repositories br
              ON br.id = bi.repository_id
            WHERE br.owner || '/' || br.name
                  = e.refs ->> 'blocked_by_repo'
              AND bi.number
                  = (e.refs ->> 'blocked_by_number')::int)
           OR ba.repository_id IS NULL
        ORDER BY (ba.repository_id IS NULL), ba.id
        LIMIT 1)
    IS DISTINCT FROM (
        SELECT ow.name FROM assignments oa
        JOIN workers ow ON ow.id = oa.root_worker_id
        WHERE oa.repository_id = i.repository_id
           OR oa.repository_id IS NULL
        ORDER BY (oa.repository_id IS NULL), oa.id
        LIMIT 1)
    THEN author.author_surface
    ELSE (
        SELECT ow.name FROM assignments oa
        JOIN workers ow ON ow.id = oa.root_worker_id
        WHERE oa.repository_id = i.repository_id
           OR oa.repository_id IS NULL
        ORDER BY (oa.repository_id IS NULL), oa.id
        LIMIT 1)
    END"""),
)
