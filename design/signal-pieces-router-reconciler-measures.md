# The pieces: the router, the reconciler, the measures and derived signals

Status: record
Read when: signal — The pieces: the router, the reconciler, the measures and derived signals

The record of the journal generation's router,
reconciler, and measures. The standing forms are the
domain layer's consumers — the BoardRouter and the
DomainReconciler — and the standing conditions the
reconciler-noticing design carries; the measures and
the sustained-condition primitive carry forward in
those forms. What follows stands as the generation's
own account.

- **The router** dedupes on each event's source identity, orders,
  live-resolves before acting, runs the timers (claim stalls,
  flag ageing, question deadlines, a green PR gone quiet), and
  applies the duplicate guard and the gate check before any
  dispatch. Its actuators are **notify-only**: they prepare the
  exact dispatch packet and signal the responsible seat; they do
  not fire.
- **The reconciler** replays the journal against the live
  sources, appends correction events for divergence, flags
  proof-less closures, and runs the **lost-waits census** as its
  standing measurement: open items whose wait is declared
  somewhere but not carried on the item's own face.
- **The measures** ship with the core: movement latency, lost
  waits, signal coverage, and coordination cost per landing —
  the instrumentation an efficiency benchmark reads, built in
  from the start rather than bolted on.
- **Derived signals** evaluate a condition read from the
  records on a caller's cadence — the pool-staffing signal
  fires when a pool's open worker set stands below its
  standing order while buildable work stands unstaffed.
  Its counted set excludes the read-only class (issue
  #1453): a worker whose started event carries the
  read-only standing stands in the fold — present, and
  named in the reading and the firing's evidence — and
  outside the count the order judges, per the Author's
  worker policy (2026-12-10). The standing's path to
  the page (issue #1455) is the one marking the whole
  way: stated on the started emission (`signal emit
  --readonly`), carried on the started event's refs by
  the runtime adapter, read by the staffing comparison
  from those refs, and carried through both folds —
  the SQL view's lifecycle walk and the event fold —
  onto the worker record the page renders from. On
  the page a read-only worker draws as a hollow
  triangle in its desk's colour — present in the
  scene, visibly not a counted seat — and its card
  and the legend name the standing in words. A worker
  the data does not mark draws as a write worker;
  there is no third state. Their
  episode arithmetic is one **sustained-condition primitive**:
  a condition stated with a hold fires once per episode,
  at the first read where the condition has stood continuously
  for the hold, carrying that read's evidence, and then
  latches until the condition clears. The primitive owns only
  the timing and latching; the watching stays the caller's,
  and a firing is a payload the caller answers — it actuates
  nothing.
