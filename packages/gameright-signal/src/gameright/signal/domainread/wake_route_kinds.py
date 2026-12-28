from __future__ import annotations
from .wake_route_declare import WakeRoute


#: The kind-only routes: the retired classes
#: state `record` — complete as written,
#: awaiting no act — and the genuinely outside
#: opening routes to the Author's surface (GR
#: #2184, GR #2256); the issue kinds (a blocker
#: card without a cross-desk block, a principal
#: comment, a discharged grouping) route to the
#: owning desk of the subject's repository, in
#: the assignments derivation every card class
#: reads.
ROUTES: tuple[WakeRoute, ...] = (
    WakeRoute(1, """WHEN e.kind IN ('seat-unrefilled', 'claim-refused')
    THEN 'record'"""),
    WakeRoute(2, """WHEN e.kind = 'outside-pr' THEN author.author_surface"""),
    WakeRoute(7, """WHEN e.kind IN ('blocker-card', 'principal-comment',
                'grouping-discharged') THEN
    (SELECT ow.name FROM assignments oa
     JOIN workers ow ON ow.id = oa.root_worker_id
     WHERE oa.repository_id = i.repository_id
        OR oa.repository_id IS NULL
     ORDER BY (oa.repository_id IS NULL), oa.id
     LIMIT 1)"""),
)
