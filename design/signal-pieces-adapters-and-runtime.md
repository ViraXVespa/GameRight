# The pieces

Status: record
Read when: signal — The pieces

The record of the journal generation's adapter and
runtime pieces. The standing forms: movement enters
the domain layer through its ingress (the domain write
side's docs), and the worker runtime's observed path
is the Monitor's derivation over the agents folder
(GR #2009, GR #2168 — the Surface Monitor piece), not
the session-file source stated below. What follows
stands as the generation's own account.

- **Adapters** translate each source's movement into envelope
  events: GitHub (webhook-first; polling is the reconciliation
  fallback only, and issue and review comments are in the
  subscribed set), the GPU queue (job lifecycle and the two
  tenant conditions — idle, and busy only with verification
  while productive work waits), worker runtimes, the gates
  registry, and the flag surface. The principal's comment is a
  first-class event type of its own. A check-run delivery
  derives the settlement's events (GR #1479, GR #1538,
  GR #1698): judged against the head's whole check set
  through the watcher's verdict core, every settlement
  enters the journal as its record, `ci.settled` — the
  fact itself, holder-free, its judged run set riding its
  refs — and the routing forms fire beside it: a settled
  red enters as `ci.red` and routes to the holding desk,
  and a settled green enters as `ci.wake` — addressed to
  the one seat the claims record names as holding an issue
  the PR references, and to no one else, so the seat
  waiting on that green is woken by the settlement itself
  instead of polling for it. The holder gate governs the
  wake's addressing, never the record: an unheld settled
  green records and wakes no one; red-so-far derives
  nothing. A PR movement's refs likewise carry the
  verdict's facts (head, state, merge instant,
  mergeability reading, draft hold) — the journal
  persists the envelope, never the source record, so
  the facts a journal-side composition reads ride the
  refs the derivation stamps.
- **The worker runtime** runs two deliberately redundant paths.
  Desks report through the shipped dispatch/finish wrapper
  (`gameright signal emit`), which appends one record per act
  to the deployment's emissions file; the runtime adapter's
  intake tails that file. The file carries two standing record
  shapes — the wrapper's nested record and the flat record a
  deployment's local emit form writes — and both derive
  through the adapter's one conversion point
  (`derive_emission`, #1577), the way a directed record
  derives through the shipped direction builder: whichever
  shape a record stands in, its movement keys identically
  and fires once. A record in neither shape is refused in
  plain words at the intake, and the carrying door announces
  the refusal where the record died — a dropped record is a
  visible state with its reason standing, never a silent
  skip a cursor passes over. The observed path cross-checks it
  against the runtime's own record through a live source —
  the session-file source reads the transcripts the runtime
  writes (one folder per agent under a configured root),
  joining parentage from the parents' own spawn records and
  finishes from their completion handoffs, with per-file
  cursors as the read's frontier. A worker the reported path
  missed still starts, finishes, or is named heartbeat-lost
  from the observed record; the same movement derived by both
  paths keys identically and fires once.
