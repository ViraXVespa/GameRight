The census — every named trigger in the chain, its
journal presence, and its gap, as denominated on
#1173's face:

- **The three repo webhooks** (key `webhook`, one row
  per repo: GameRight, DepthDriver, WhatDwellsBelow).
  A delivered delivery's payload events are its firing's
  presence. The gap was the invisible firing: a refused
  delivery vanished. The intake now journals a
  `trigger.fired` receipt for every refused delivery
  (signature or payload, latched per reason for an hour
  so a flood reads as one standing refusal) — the failed
  firing, tracked under the receipts rule (GR #1728). A
  delivery mapping to no event leaves no receipt: it
  fired and completed its action, and a successful
  firing is not tracked (GR #1173's quiet receipt, and
  GR #1514's latch that bounded it — 24,556 receipts in
  the 2026-12-20 window count, 92.8% of them check_run
  residue after GR #1479 — retire with the rule). A
  receipt is the intake's own firing, never a repo's
  payload evidence: the folds read a repo's last
  delivery only from events a delivery derived, so a
  refusal receipt stands on the webhook's row as a
  refused firing, never as a movement. The
  receiver is shipped package code, live at the
  deployment's next upgrade. Its
  routing is journaled only: a delivery reaches the
  journal and this page and no consumer, until the
  board-event router (#1172, in flight) carries it to
  the seat holding the work.
- **Queue poller** (key `queue-poller`): traces every
  five minutes, at the moment on a read failure and its
  recovery. Its routing is acted-on where it fires: its
  reads land in the journal at the firing, and the GPU
  facts it reads are also read directly by the
  smoke-fallback hook, which fires to HQ.
- **Runtime poller** (key `runtime-poller`): the same
  form over its five-second cycle. Its routing is
  delivered-to: the staffing evaluator's mirror consumes
  the lifecycle events it lands.
- **Script reader** (key `script-reader`): the same
  form over its three-second cycle. Its routing is
  delivered-to: the staffing evaluator's mirror consumes
  it, and the staffing evaluations are computed from
  its events.
- **Safety pass** (key `safety-pass`): a firing per
  cycle that withheld a line, from both relay points
  (the reader's screen summary, the activity publish),
  naming the count withheld.
  Its routing is acted-on where it fires: the
  withholding itself is the act, taken before the firing
  is recorded.
- **Activity poller** (key `activity-poller`): a firing
  per run — delivered or quiet at the run's end, refused
  or failed journaled through the outbox before the run
  exits. Its routing is journaled and displayed beyond
  its ingress act: this page reads it; the evaluator
  reads lifecycle, not activity.
- **Staffing runner** (key `staffing-runner`): a firing
  per five-minute cycle — latched when it fires,
  quiet when staffed, failed on defects. Its routing is
  delivered-to the inbox of record — the laptop
  deployment's inbox — and the staffing consumer
  (#1309, below) carries the journal's failure and
  divergence deliveries onward as wakes.
- **Staffing consumer** (key `staffing-consumer`): a
  firing per pass that reads the journal — delivered
  when a wake lands, quiet when the read wakes nothing,
  failed on defects. Its routing is acted-on where it
  fires: each wake publishes a `staffing.wake` journal
  event and an inbox signal line addressed to the
  owning desk in the pass, and per-desk hooks carry
  the wake from the journal to that desk's chat. Its
  feeds are the queue's job failures (`gpu.job_failed`)
  and the worker-set divergence flags (#1285's forms in
  the one `triage.flagged` family); the successor feed
  — a finished worker waking its desk with the declared
  successor — stages behind #1187.
- **Staffing listener** (key `staffing-listener`):
  denominated only — each NOTIFY wake emits the staffing
  firing under this key when the Postgres switch (#1180)
  lands; its wiring rides that act.
  Its routing is acted-on where it fires: the wake is
  the act — each notice drives the runner's cycle.
- **Emit route** (key `emit-route`): an accepted
  emission already stands as its own reported event;
  every refusal now journals a `trigger.fired`
  (refused) under the caller's name. Its routing is
  journaled and displayed only: a refusal's receipt
  reaches the journal, and this page is its only
  reader.
- **Board reconciler** (key `board-reconciler`): a
  firing per thirty-minute cycle — delivered when flags
  fired, quiet when none, refused on a board-read
  refusal. Its flags stand in this census as a named
  trigger source, beside the other triggers. Its
  routing is acted-on where it fires: the reconcile
  acts and the label/link flags land on the boards'
  faces; the grouping flags' delivery is the journal
  itself (issue #1368).
- **Figure reconciler** (key `figure-reconciler`): the
  pass writes no receipt for its own cycle (GR #1728):
  its findings stand as `reconcile.diverged` events and
  its failed reads as `gpu.queue_unreadable`, and the
  cycle itself — a successful firing, delivered or
  quiet — stands untracked. Its routing is the journal
  itself, and this page is their reader (issues
  #1539–#1542; the pass's own account stands at the end
  of this document).
- **Warden** (key `warden`): a firing at each relaunch
  of the reader, naming the exit it answers.
  Its routing is acted-on where it fires: the relaunch
  is the act.
- **Boot recovery** (key `boot-recovery`): a firing
  only when the ensure act restores a link or starts a
  unit, naming what it restored; a healthy ensure fires
  nothing — its act is the restoration.
  Its routing is acted-on where it fires: the
  restoration is the act.
- **Router timers** (key `router-timers`): a named row
  only — the timer engine stands built (#881) and run
  by nothing; #1204, the card that would have run it,
  stands closed not planned (its face carries why).
  Its routing is cannot-fire: no standing process runs
  the engine, so no firing reaches anyone.
- **Postgres notices** (key `postgres-notify`):
  denominated form only — under the Postgres backend
  every append is a notice; the switch (#1180) records
  its firings under this key when it lands. Its routing
  is delivered-to: the staffing listener consumes every
  notice as its wake.
- **Board-event router** (key `router-listen`): landed
  (#1172) — board events delivered to the seat holding
  the work, in the proven inbox form. Its firing is
  scoped (#1498): it fires when it routes — a delivery
  queued or verified, or a row disposition it names —
  and on a refusal or a failure; a pass whose events
  journaled only fires nothing. Its routing is
  delivered-to: the holder's inbox of record, and the
  chat wakes that ride it. A merge also carries the
  **landing wake** (#1503): the merged PR's predecessor
  issue's standing staging record — its successor
  declaration, or the landing record's successor line
  in that declaration's place — addresses a
  `board.landing_wake` delivery to the staged
  successor's holder, carrying the merge whole (the
  PR, its merged-at, the predecessor, the successor);
  a predecessor staging no successor is counted
  addressed-to-no-one in the router's status, so the
  silence is an addressing, not an absence. The
  recipient derivation itself stands in the store form
  (#1598): the holder join is a query over the journal's
  claim derivation (GR #1729) and a delivery is a row,
  derived by the shipped
  `boardroute` read — the registry had named this
  derivation since the rewire, and until this landing
  no shipped module carried it; the inbox form's
  consumer held the rule alone, in deployment code.
  The derivation carries the default in the store's
  own terms: a board event on an issue no worker
  holds is addressed to the owning desk, which holds
  its pool's unclaimed work, and the row reads as
  defaulted in its own refs
  (`routed: no-holder`, the join `no-holder-fallback`),
  never indistinguishable from a held delivery, which
  names its holder and its join. A derivation that
  yields an empty desk refuses by name and writes no
  row — an empty recipient is a defect in the pass,
  not a delivery. Two clauses of the table still await
  an ingress that journals them, as the router's own
  account has always stated: a priority raise and a
  blocked-by link derive no journal event, so no
  derivation routes them yet; the day an ingress
  journals them, the derivation's rows consume them.
- **Wiring consumer** (key `wiring-consumer`): landed
  (#1409) — main's carried due conditions, watched
  against the journal; when one lands, a `wiring.fired`
  event stands and a signal goes to main's seat. Its
  firing is scoped (#1498): it fires when a watched
  due condition fires, when its standing set is named
  or changes, and on a refusal or a failure; a pass
  that matched nothing fires nothing. Its routing is
  delivered-to: main's seat, through the inbox of
  record and the wiring-fired hook.

The deployment-side producers emit through a shared
helper beside them (the deployment's own `trigfire`
module, over the standing outbox and publish route);
the webhook receipts are the shipped package's own, in
the publish endpoint.
