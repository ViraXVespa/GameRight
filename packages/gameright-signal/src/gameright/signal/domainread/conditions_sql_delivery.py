from __future__ import annotations
from .conditions_declare import FIRED, Branch


#: The actuator's failure form (GR #2448, leg 5 of
#: its build): a delivery carrying an ask, acked —
#: its delivered mark standing — with no started
#: observation naming it, standing past the
#: standing hour from its ack. The ack stands at
#: machinery speed on receipt, before any work the
#: delivery carries is taken up (the driver
#: piece's form); the ask is the row's own
#: statement of what uptake means (the adapter
#: piece's ask passage), and the started
#: observation naming the delivery in the standing
#: source-key form — the surface's own firing
#: record (delivery 2356's triplet:
#: grok-bot:<name>:delivery:<id>:started) — is
#: the uptake's standing evidence. A row standing
#: past the hour with the ack standing and no such
#: observation is the second co-orchestrator
#: test's specimen as a state: the ask was never
#: taken up, and nothing named it. The branch
#: names it. The posture is fired — the pass
#: carries the instance to main once, in the
#: standing-condition wake's form — with no
#: escalation lead: the instance's consumer is
#: main's read of the wake and the desk's own
#: uptake, not a decision the stop forces on the
#: Author. The notice form never pictures: a
#: delivery carrying no ask asks for nothing and
#: is filed quietly by design. An unacked ask
#: never pictures either — its silence is the
#: delivery chain's, priced on its own cards; this
#: branch watches the span after the ack, where
#: the surface's own firing is the only actor.
_DELIVERY_UNACTUATED_BRANCH = """SELECT 'delivery-unactuated', 'deliveries', d.id,
       'delivery #' || d.id::text,
       'the delivery to the ' || d.desk || ' desk'
       || CASE WHEN d.addressee IS NOT NULL
               THEN ', addressed to ' || d.addressee
               ELSE '' END
       || ', stands acked at ' || d.delivered_at::text
       || ' carrying the ask: ' || d.ask
       || ' — no started observation names the'
       || ' delivery, and the standing hour since its'
       || ' ack has passed with the ask untaken: the'
       || ' ack stands, and the work the delivery asks'
       || ' for has not begun under the surface''s own'
       || ' firing (GR #2448)',
       d.delivered_at
FROM deliveries d
WHERE d.ask IS NOT NULL
  AND d.delivered_at IS NOT NULL
  AND d.delivered_at < clock_timestamp() - interval '1 hour'
  AND NOT EXISTS (SELECT 1 FROM surface_observations o
                  WHERE o.kind = 'started'
                    AND o.source_key LIKE
                        '%:delivery:' || d.id::text
                        || ':started')"""


#: This module's declarations (GR #2356): each
#: branch's kind and posture, stated once here;
#: the composition in conditions_sql discovers
#: them, and the reconciler's firing and
#: escalation sets compose from them.
BRANCHES = (
    Branch("delivery-unactuated",
           _DELIVERY_UNACTUATED_BRANCH, FIRED),
)
