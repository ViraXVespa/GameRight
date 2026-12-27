# The figure reconciliation pass

Status: record — retired (GR #2212, 2026-12-27)
Read when: signal — The figure reconciliation pass

The pass stood as a journal read path: GR #2212 retired
it with the route — the `figcheck` command and its module
are removed, and the domain layer is the only store a
figure is read from. What follows stands as the retired
form's own account.

The served record's figures are derivations, and a
derivation can drift from the thing it derives from. The
chain-derivation census of 2026-12-20 (issues #1539–#1542)
found the drift standing in four families at once — a
worker standing twice under two ids, job holders counted
over jobs the queue had already closed, a GPU tenant
standing as running ten hours after the queue closed it,
the record node's count reading its window as its length
— reconciled against their primaries by nothing, so the
divergence was invisible until a census was commissioned
by hand. The cures and the standing watch:

- **Identity is canonical at ingest.** A worker is keyed
  by its runtime id. The publish intake binds a
  desk-emitted name to that id as an alias — by a binding
  the layer already carries, or by the same-item
  standing join (exactly one runtime-id worker at the
  desk standing on the event's item) — rewrites the
  emission under the id with the name carried in its
  refs (`worker_named`), and closes the name's own
  standing lifecycles in the act with a derived finish.
  A name never binds to another name, and never on an
  ambiguous join; an unprovable name stands as emitted.
- **Job holders read the channel's jobs map.** A job
  item confers holder standing only while the read
  layer's (or
  the view's) own jobs map holds the job queued or
  running — never from the item's latest event alone, so
  a holder falls the act its job's terminal lands. A
  lifecycle standing on an item the board has closed (a
  merged or closed PR, a closed issue) confers no
  standing at all.
- **The tenant reads the queue's reads.** The read
  layer and
  the view carry the latest queue read's standing
  (`gpu.queue_unreadable` / `gpu.queue_readable`, the
  record's `queueRead`): while an unreadable read stands
  latest, the channel serves no tenant and no staged
  set, and claims neither rest nor held — the tenant is
  unknown, not idle. A job the queue has no record of is
  closed by a derived `gpu.job_retracted`, never left
  standing as running.
- **The record's count is the record's length.** The
  served record's count leg carries `total` — the
  layer's
  own movement count at the record's head — and `window`, the
  window's count under its own name; the page's node
  reads both, labelled. (Sequences are not dense: the
  total is a count, never a maximum sequence.)
- **The stale figure follows the runtime's record.** A
  worker the runtime's events have pronounced dead
  (`worker.heartbeat_missed`, `worker.died`) ages out of
  the running figure at once; a worker the runtime still
  holds — its record seen in the window, no death
  derived — does not age out on silence. The two-hour
  silence remains the backstop for a worker the runtime
  has never spoken for.

Over those derivations stands the pass itself
(`gameright signal figcheck`, `figcheck/`): on the
deployment's own cycle it compares each served figure
against its primary derivation — the worker set against
the runtime's live seat record (the worker-set check's
comparison), the job holders and the GPU tenant against
the queue's own snapshot, the record figure against the
layer's own count. A divergence stands as a
`reconcile.diverged` record naming the figure, the
derived value, and the primary value, keyed by the
judged state's fingerprint, so a standing divergence
re-derived next cycle dedupes and a changed one fires
afresh. For the queue figures the pass also carries the
correction: a job the record holds open that the queue
holds terminal earns the queue adapter's own terminal
event (the adapter's source key, so the adapter's later
derivation dedupes to one), and a record-standing job no
queue record anywhere names earns its retraction once
its last recorded movement stands an hour old. The pass
writes no receipt for its own cycle (GR #1728, the
receipts rule): a cycle is a successful firing whatever
it finds, and its findings stand in their own records. A
figure whose primary cannot be read is named, never
improvised around: a failed queue read marks its figures
unreadable for the cycle and retracts nothing, and an
unreadable runtime record leaves the worker figure
uncompared, stated in the run's report.
