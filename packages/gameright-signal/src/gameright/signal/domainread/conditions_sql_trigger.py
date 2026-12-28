from __future__ import annotations
from .conditions_declare import FIRED, Branch


#: A trigger that has never succeeded (GR #2014):
#: a row in the triggers table carrying failed
#: firings and no success — last_success_at never
#: stamped. Under the triggers' receipts rule
#: (design/signal-triggers.md), a firing's
#: receipts are the only record of a cyclic
#: trigger's act, and a success stamps the row;
#: a row standing with fires and no stamp is a
#: producer that has never once completed its
#: act — either a live route failing every time
#: it fires, or a retired-form producer that can
#: only record failures (the census's specimen:
#: the deployment-local journal-era emit helper,
#: which journals only its refusals under the
#: emit-route key, so no accepted emission can
#: ever stamp that row — 32 failed fires, last
#: success never, at the census's read). Both
#: forms are the same standing state: a defect
#: standing, pictured until the route is cured
#: or the relic retired and its row removed by
#: the deployment's act. The posture is fired —
#: the pass carries the instance to main once,
#: in the standing-condition wake's form — with
#: no escalation lead: the instance's consumer
#: is main's read of the wake and the owning
#: desk's cure or retirement act, not a decision
#: the stop forces on the Author. A trigger
#: carrying no firings never pictures: nothing
#: has fired, so nothing has failed to succeed —
#: the silence before a first fire is not this
#: condition's ground.
_TRIGGER_NEVER_SUCCEEDED_BRANCH = """SELECT 'trigger-never-succeeded', 'triggers', t.id,
       'trigger ' || t.name,
       'the trigger ' || t.name || ' has never succeeded: '
       || agg.failed_count::text || ' failed firing'
       || CASE WHEN agg.failed_count = 1 THEN '' ELSE 's' END
       || ' stand against it, the last at '
       || agg.last_fire::text
       || ' — its route stands broken, or its producer is a'
       || ' relic that can only record failures: a trigger'
       || ' that has never succeeded is a defect standing'
       || ' (GR #2014)',
       agg.last_fire
FROM triggers t
JOIN LATERAL (
    SELECT count(*) AS failed_count,
           max(f.fired_at) AS last_fire
    FROM trigger_fires f
    WHERE f.trigger_id = t.id
) agg ON agg.failed_count > 0
WHERE t.last_success_at IS NULL"""


#: This module's declarations (GR #2356): each
#: branch's kind and posture, stated once here;
#: the composition discovers them, and the
#: reconciler's firing and escalation sets
#: compose from them.
BRANCHES = (
    Branch("trigger-never-succeeded",
           _TRIGGER_NEVER_SUCCEEDED_BRANCH, FIRED),
)
