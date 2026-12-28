# Triggers

Status: current plan
Read when: signal — Triggers

The board's **triggers view** (#1173, the Author's
direction of 2026-12-18: "The point of the signal page
is to see every signal as it happens so I can diagnose
issues visually") stands in the Triggers panel, last in
the panel family — the machinery's own state standing
after the movement it carries. **Every signal trigger
stands named, with its last tracked firing, its cadence,
and its state** — under the receipts rule (GR #1728) the
standing firing is the trigger's latest failure, the
tracked population; a trigger whose firings have all
succeeded stands with no firing on its row, its trace in
the layer's history. A firing, a silence, and a
failure are three different visible states, and a
trigger with no tracked firing yet reads as never
failed, not as absent. The view reads
the layer as it stands; it authors nothing. The
panel's region is bounded and scrolls inside itself:
the census stands seventeen rows tall, and opening the
panel never takes the scene the page exists to show;
the fit holds in the panel's open state as in its shut
one.

The triggers also stand **in the graph itself** (#1233,
the Author's form, 2026-12-18: "Like... More points in
the graph."): one point per censused trigger in the GPU
lane's own form, scattered through the graph's flow at
the place its function belongs (#1343, the Author's
correction of 2026-12-19: the triggers "should be
scattered throughout the rest of the graph where they
logically belong") — each repo's webhook in its own
desk's place, the assigner in the GameRight desk's, the
queue poller in the lane, the boards' round trip and
the staffing chains standing as chains off the root, the
Author's own point at the root alone — integrated into
the main area as points of the one scene, present
without opening the panel. No branch stands over them
and no vertical list of them stands anywhere. A
point's state is the view's own fold read in the
scene's language: firing filled in the working green,
latched filled in the triggers' hue, quiet a hollow
ring in the triggers' hue, stale a hollow amber ring,
refused and failed filled in the defect red, never
fired a hollow grey ring; its name stands beneath it,
and a tap opens its flyout with the card's facts. The
points stand at the workers' depth, their homes at
their own, as the lane's do. The panel's view stands
as the detail view; the graph's points are the same
triggers standing in the scene she opens to.

Each trigger's **routing** — where its firing actually
goes — stands on its census row and on the page (#1246,
from the routing census on #1233's face, read from the
system's live consumers, not its producers): a point's
label names its routing beside its state, and its card
and its flyout state the routing in plain words —
delivered to a named consumer, acted on where it fires,
recorded only, cannot fire, or still being built — so
a firing that reaches no consumer reads as one at a
glance, in the scene and in the panel alike. The facts
are the census's own, kept current the way the census
is; where a delivery is itself a build in flight (the
board-event router, #1172), the row states the standing
fact, not the finished one.

A trigger's failed firing stands in the layer's record
as a firing of type `trigger.fired`, provenance
`reported`, its ingress server-stamped as standing: `refs` carry `trigger`
(the census key below), `outcome` — one of
**delivered** (fired and its work landed), **quiet**
(fired and found nothing to do), **latched** (fired and
a standing state held, so nothing new was emitted),
**refused** (the firing could not run or was refused),
**failed** (the firing ran and errored) — a short plain
`detail` where one adds anything, and `repo` on webhook
receipts only; the summary names the trigger's act and
outcome in plain words. The `source_key` is
`trigger:<key>:<epoch-ms>`, unique per firing, so the
layer's dedupe makes re-delivery harmless.

**The receipts rule** (GR #1728, the Author's word on
GR #1716's Question 5: "You don't track successful
events. You track the failed ones."): a receipt is
written only for the failed outcomes — **refused** and
**failed**, the actionable ones. A successful firing
(delivered, quiet, latched) writes no receipt: it has
already completed its action, and its trace is db
history — the layer's own record of the work it did.
The standing derivations follow the same rule: the
read layer, the view, and the write-time standing carry a
trigger's latest *failed* firing as its standing
evidence, and a successful firing's receipt standing in
the record from before the rule folds into none of
them. Write-before-deliver stands throughout: a failed
firing that cannot reach the endpoint stands in its
producer's outbox and lands with its true time. Cyclic
triggers' failures fire at the moment, off-cadence.

**A trigger that has never succeeded is a defect
standing** (GR #2014): a row carrying failed firings
and no success — its route broken, or its producer a
relic that can only record failures — is pictured by
the read layer's `trigger-never-succeeded` condition,
with its ground (the failed count and the last fire's
moment), until the route is cured or the relic
retired. A retired producer's row does not stand as
the table's memory: the deployment's act removes it,
producers first, so no route remains that can
resurrect it.

**Every trigger's fire condition names its scope**
(GR #1498, the Author's rule: triggers are scoped so
everything only fires under scoped circumstances), and
a trigger fires only when a circumstance inside its
scope matches. A firing that records an evaluation
rather than a matched circumstance is chatter by
construction — the firing is itself a record
every consumer reads and pays for, and for a
NOTIFY-driven consumer the record of an evaluation is
the next evaluation's wake. A cyclic trigger's scope
is its cycle, traced at the coarse cadence above; an
event-driven consumer's scope is its match, stated in
its census row. A trigger whose scope is genuinely
everything names that as its scope, with its reason.
Before this build, the wiring consumer and the
board-event router each recorded every pass that read
an event — the pair's firings stood at 96% of the
record in the census on #1498's face, every one of
them an evaluation that had matched nothing — and an
idle house's record read as anything but idle. Their
scopes stand in their census rows below.
