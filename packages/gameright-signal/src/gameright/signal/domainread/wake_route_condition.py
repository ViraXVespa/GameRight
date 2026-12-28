from __future__ import annotations
from .wake_route_declare import WakeRoute


#: The standing condition's routes (GR #2201):
#: a condition whose refs carry its escalation
#: to main or the Author routes to the Author's
#: surface, past the owning desk; a condition
#: standing on a worker routes to that worker's
#: desk, with the seat-name fallback; a
#: condition standing on a pull request routes
#: to the owning desk of the request's
#: repository.
ROUTES: tuple[WakeRoute, ...] = (
    WakeRoute(8, """WHEN e.kind = 'standing-condition'
     AND e.refs ->> 'escalated' IN ('main', 'author')
     THEN author.author_surface"""),
    WakeRoute(9, """WHEN e.kind = 'standing-condition'
     AND e.worker_id IS NOT NULL THEN
    COALESCE(
        (SELECT ww.desk_name FROM standing_workers ww
         JOIN workers wr ON wr.id = ww.desk_id
         WHERE ww.id = e.worker_id AND wr.kind = 'desk'),
        seatfb.desk_name)"""),
    WakeRoute(10, """WHEN e.kind = 'standing-condition'
     AND e.pull_request_id IS NOT NULL THEN
    (SELECT ow.name FROM assignments oa
     JOIN workers ow ON ow.id = oa.root_worker_id
     WHERE oa.repository_id = p.repository_id
        OR oa.repository_id IS NULL
     ORDER BY (oa.repository_id IS NULL), oa.id
     LIMIT 1)"""),
)
