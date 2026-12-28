from __future__ import annotations
from .wake_route_declare import WakeRoute


#: The stopped worker's routes, in their
#: standing sequence: the flag stop to the
#: Author's surface (GR #2256 — the act is the
#: Author's to answer); the relay form to the
#: desk of the worker it names as its target;
#: the general form to the stopped worker's own
#: desk, with the seat-name fallback where the
#: composition derives no desk (GR #2267).
ROUTES: tuple[WakeRoute, ...] = (
    WakeRoute(3, """WHEN e.kind = 'worker-stopped'
     AND e.refs ->> 'form' = 'flag-stop'
     THEN author.author_surface"""),
    WakeRoute(4, """WHEN e.kind = 'worker-stopped'
     AND e.refs ->> 'form' = 'relay' THEN
    (SELECT tw.desk_name FROM standing_workers tw
     JOIN workers tr ON tr.id = tw.desk_id
     WHERE tw.name = e.refs ->> 'target'
       AND tr.kind = 'desk'
     ORDER BY tw.id LIMIT 1)"""),
    WakeRoute(5, """WHEN e.kind = 'worker-stopped' THEN
    COALESCE(
        (SELECT ww.desk_name FROM standing_workers ww
         JOIN workers wr ON wr.id = ww.desk_id
         WHERE ww.id = e.worker_id AND wr.kind = 'desk'),
        seatfb.desk_name)"""),
)
