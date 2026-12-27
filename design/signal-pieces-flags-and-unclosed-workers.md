# The pieces: flags as journal events and the unclosed-worker cures

Status: record
Read when: signal — The pieces: flags as journal events and the unclosed-worker cures

The record of the journal generation's flag and
unclosed-worker pieces. The standing forms: the
reconciler's flags stand in the domain layer's
standing conditions; the unclosed-worker cures stand
as GR #2135's work records (a finish writes its
record), GR #2168's observed finishes, and GR #1951's
machinery close over them. What follows stands as the
generation's own account.

- **The reconciler's flags as journal events** (#1183): a
  flag raised on a face arrived nowhere as a signal, so
  triage decay stayed silent until the Author's eyeball
  found it. The grouping axis's flags now live in the
  journal outright (issue #1368): their face posts were
  the comment traffic audit's largest class — 838
  reconciler flag comments in 24 hours, 694 of them the
  one grouping kind, cycles re-posting what should stand
  once — and the journal was already their only real
  reader. Under `--apply` with a journal named, each flag
  an apply run raises is written into the signal
  journal as an event at the moment it is raised — type
  `triage.flagged`, the flag's kind, board, issue, and
  evidence carried whole — and routed to the board's owning
  desk and the orchestrator through the deployment's inbox
  of record, the interim form until the board-event router
  (#1172) succeeds it. A standing flag fires once per
  episode, latched silent until it clears and recurs — the
  staffing signal's latch discipline, through the
  sustained-condition primitive — under a latch record
  persisted beside the journal. Emission is an act of the
  apply run: a report run raises nothing anywhere. A board
  whose owning desk no record names still journals
  its flags and routes them to the orchestrator alone, and
  the run names the board as desk-unnamed; a desk is never
  guessed. The flags stand in the triggers view's census
  (#1173) as a named trigger source, beside the other
  firings — the grouping kinds among them (#1181, narrowed
  by #1230): a `grouping-no-milestone`, `grouping-no-door`,
  or `grouping-undeclared-door` firing is
  the census's record that a family stood bare on a board
  the reconciler reads, its evidence (the issue's milestone,
  parent, and door read as read) committed in the event's
  source hash. The house deployment's standing run is a VM-side
  runner in the staffing runner's form — board reads native
  through the VM's `gh`, firings appended through the
  deployment's publish route and delivered to the inbox of
  record over the SSH file route, written to a durable
  outbox before delivery and verified by read-back — on a
  thirty-minute cadence the latch keeps silent when nothing
  changes.
- **The unclosed-worker cures** (issue #1419): the census
  on that issue's face counted the finishes that land with
  no standing start and the finishes that never arrive.
  Both are journal-visible in the act now, and neither is
  left to the stale count. A `worker.finished` the publish
  intake accepts with no standing start under its key —
  judged against the journal's own lifecycle record, kept
  by the intake under the fold's matching — is flagged in
  the act: type `worker.orphan_finish`, provenance
  `derived`, its refs carrying the worker, the finish's
  item, the form (`mis-keyed`, where a start stands open
  under another key; `duplicate`, where the key's lifecycle
  already finished; `orphan`, where no start stands
  anywhere), and the finish's journal sequence. The finish
  itself stands as published; the flag is the visibility,
  not a refusal. And on the reconciler's cycle, an open
  desk worker's lifecycle whose item the board shows
  closed or merged receives its closing derivation: a
  derived `worker.finished` (provenance `derived`, ingress
  `reconciler`, `workerclose/`) keyed to the same item
  and worker, its source key the lifecycle's identity, so
  the fold closes the record by its own matching and a
  re-derivation dedupes in the journal. Job holders and
  ref-less lifecycles are never candidates: a holder's
  standing comes from queue jobs and stands as designed,
  and a ref-less lifecycle names no item the board can be
  asked about. The census's third class — a `gpu.job_queued`
  the queue never progressed — takes the same derivation
  judged by the live queue instead of the board: a queued
  job the queue shows terminal (its staged entry
  withdrawn, or the job itself in the queue's done) or
  absent from every queue section receives a derived
  `gpu.job_finished` on the same cycle, so its holder
  records dissolve and the channel's staged list carries
  only live entries. The terminal derivation stands over a
  visible aging because a withdrawn entry is the queue's
  positive showing that the job will never run — a
  terminal fact, not a silence. A dispatched staged entry
  is neither absent nor terminal (the queue handed the
  work to a job under another identity and records no
  link), so it derives nothing and stands named in the
  census until the queue's record turns or links it.
