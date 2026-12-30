# The pieces: the Surface Monitor's store shapes

Status: current plan
Read when: signal — The pieces: the Surface Monitor's store shapes, the Muse derivation, and the silence and death legs

- **The Surface Monitor's store shapes** (continued from [the Surface Monitor](signal-pieces-surface-monitor.md)):
  Grok
  Build's is its session store, on its own machine — the
  layout the Author's Question 4 answer names, organized
  first by working directory and second by session id —
  and the Grok CLI driver (GR #1742,
  `gameright.signal.grokdriver`) reads the three records
  that state a session's movement and nothing else:
  `summary.json` states the session and its birth;
  `subagents/<child>/meta.json`, the surface's own spawn
  record, states the join (its brief riding the spawn
  call, so the label derivation reads it unchanged) and
  the finish (its header's fields alone — the child's
  report body is never read into a record); and
  `updates.jsonl` states the session's tool calls, for
  the activity supply. A child whose own session
  directory stands outside the store the driver is
  pointed at still has its birth stated, by its spawn
  record's start. The driver reads its store and never
  writes it; the deployment's route to the store is the
  deployment's act, as the Monitor's wiring is.
  Muse's standing store is the agents folder the
  current runtime writes on the Monitor's own machine
  (GR #2009, `gameright.signal.agentfeed`): one directory
  per agent, named by the agent's own id, holding a
  backgrounded exec session's output appended live
  (`exec-logs/`) and a tool result's snapshot where the
  result overflowed (`tool-output/`) — the surface's own
  records, read by observation; the shape is proved on
  GR #2009's face (a live census of the standing root:
  6,088 agent directories, the two record forms as
  stated). The derivation over this store states what
  its records carry: an `activity` for each artifact
  write — the tool's name (a snapshot's from its
  filename; a proc log's is the exec surface) and a
  screened digest of the first substantive line, under
  the reader screen's discipline — stamped at the
  write's own moment, and a `screen` stating the
  worker's current act from its newest write. And,
  since GR #2168, the lifecycle this store states no
  event for, derived and carrying the envelope's
  `derived` provenance with its ground stated in the
  movement: a `started` at the worker's first recorded
  act — the earliest artifact write the reader states
  for it; the store states acts, not births, and the
  movement claims the act, the birth standing earlier
  and unrecorded by an unbounded gap (the GR #2168
  census's specimens: a seat working nine minutes with
  no directory standing at all) — carrying no label and
  no lineage, which the store states nowhere; and a
  `finished` under the design's own death-detection
  terms (GR #1365's weighing, the domain layer's stale
  age): a worker whose last recorded act stands more
  than the stale age behind the feed's head — the
  newest write the census states, the record's own
  head, never the wall clock — derives a finish at its
  last act's moment, the species of end unstated, the
  store being unable to tell a completion from a
  silence from a lapse. A write landing after a derived
  finish derives a fresh `started` — the record carries
  the inference and its correction both, as the
  domain's stale mark un-ages on a new movement — and
  finishes derive on whole-root reads, where the head
  stands known. The store's one finish-adjacent trace,
  a child's report file in its parent's
  `subagent-output/`, stands refused as a ground: a
  finish read from a worker's own report is the
  reported path, not observation. A worker this
  derivation observes stands observed in the read
  layer's standing view until a lifecycle row stands
  for it, and a worker the store never states — a seat
  that neither backgrounds an exec nor overflows a
  result, start to end (the census's specimen stands on
  GR #2168's face) — carries no lifecycle here at all.
  The supply
  is partial by the store's nature — a call that neither
  backgrounds an exec nor overflows writes nothing here
  — and the statement of this feed is this one, not the
  fuller one the transcript store carried. Beside
  the lifecycle stands the silence the lifecycle
  cannot state (GR #2182): a seat whose acts cease
  while its course stands open. The standing
  conditions carry it as `open-course-silence`,
  keyed on the worker row's own liveness stamp
  joined to the course (GR #2239: the stamp below,
  written at observation — the derivation over the
  feed at read that first carried this condition
  stands retired where the stamp replaces it) — a
  start derived and no finish, the last act past the hour
  (past the longest silence a live seat has shown
  between movements, GR #1365's weighing, at the
  wake layer's standing bound, inside the stale
  age's backstop), an open Job's issue standing
  open, no named wait explaining the quiet — and,
  in its second leg, a row claimed past the
  observation bound whose name the feed states no
  act for, pictured as the divergence it is: the
  supply above is partial, so the picture names a
  claim standing unobserved, not a death. That
  leg's bound is proportioned to the observation
  interval, not the silence hour (GR #2285): a
  seat that has shown no act has no silence between
  movements to weigh, so the measure is the feed's
  own chance to state it — three whole-root
  reconciliations at the backstop interval — and a
  stop the feed cannot state names itself inside
  minutes of the claim, not up to an hour behind
  it. The hour the leg first carried was the
  stall's measure borrowed, and GR #2282's
  specimens priced it: a seat killed inside its
  first sweep, and standing seats the feed never
  stated at any lifetime, all invisible until it
  aged. The death itself is the
  older leg this piece lost and now carries
  restored in its true width: the process read —
  a process identity recorded at a start, liveness
  read from the table, an exit where the supervisor
  reaped it — designed and built in the retired
  generation (GR #1069's pidfile discipline and
  warden, GR #1584's NOTIFY-wired departure records
  for unexpectedly exited workers, GR #1822's
  launcher writing a wrapped process's exit as
  died-unexpectedly with its exit state). That
  wrapped-process leg stands verified and
  previously built, and no passage states the
  process form as simply unavailable. Its true
  narrow boundary, re-derived against this feed
  on GR #2182's corrected face: the read stands
  for the processes the house wraps, whose exits
  the layer carries today; what the observation
  genuinely lacks is a per-seat process identity
  for the runtime's own seats — seats run inside
  the runtime, and only their exec children stand
  in the process table. That remainder is covered
  by the legs below, not by writing the process
  form down whole. Beside it stands the anchor
  leg (GR #2673): at the moment the derivation
  creates a worker row, the seat is by
  construction active, and its newest exec
  process stands in the table joinable through
  its proc log's directory — the only join from
  an exec process to its seat. The row's creator
  records that newest process instance at
  creation and refreshes it at each movement
  read, and the death leg reads the anchor: a
  seat whose anchor's tree stands empty past its
  movement bound, with no exit signal, is the
  died-unexpectedly read in process form, for
  the exec-bearing population. The honest
  remainder stands stated: a seat inside a long
  turn with no exec running has no child
  standing — that population is the stall leg's,
  below. The Monitor reads both
  stores that stand, in two reader legs joined
  by agent id (GR #2673): the filesystem leg
  above — movement, the exec logs and output
  snapshots under each seat's directory, the
  directory name being the agent id — and a
  runtime leg, new: the runtime's own agent
  records, read for lifecycle — existence,
  status, and the termination moment each record
  carries at its terminal transition (the
  population read whole on GR #2673's face:
  every session the runtime has run carries a
  terminal status with its moment) — and, since
  GR #2825, for lineage: each record carries its
  parent agent id where the runtime's store
  states one, and the leg states each record's
  root, the highest ancestor the population
  names, which may itself stand outside the
  exported population. The lineage is what the
  Monitor's desk statement reads: a seat's desk
  is its dispatching desk, the name the
  deployment declares for the seat's root, and
  the Monitor hands the resolved pairs to the
  sink as a standing reconcile, so a
  runtime-derived worker's row stands parented
  under its desk in the layer's own record. A worker
  row's standing derives from both: movement
  from the one, ending from the other, and a
  seat whose runtime row stands terminal with
  its course unclosed in the layer is closed on
  that record, with its moment. Where the legs
  disagree the derivation states the
  disagreement rather than assuming a standing:
  a terminal runtime row against a still-moving
  filesystem leg reads closed on the runtime
  record — the ending is the lifecycle leg's
  fact — with any movement after it stated as
  the anomaly it is; a running runtime row
  against a filesystem leg past its stale age
  derives the finish the filesystem form already
  derives, the species of end unstated, and
  stands corrected by any later record from
  either leg. The runtime leg carries one
  caution, stated and not smoothed: the
  runtime's record store is its own — its schema
  is internal, not a published surface, and it
  can move under a deployment. Its schema check
  is deployment-triggered: at the boot/update
  event the house already detects (the
  boot-recovery acts' event; the runtime's own
  restart record where no replacement stands),
  the leg re-verifies the fields it joins on
  against the new deployment's store before its
  reads count again, and between checks it reads
  on the verified schema — no timer, no per-read
  check, no polling. A schema break reads as a
  named silence on the leg — the picture states
  the leg is down — never as a wrong standing
  inferred from a partial read; the filesystem
  leg's failure forms stand as the model. The
  exit signal covers the runtime-seat leg in
  the layer's own terms (the worker protocol's
  act, GR #2673): a seat's final act in every
  course, before its turn closes, is writing its
  own close — the finished movement through the
  standing workerclose/emission route, carrying
  its card and its outcome — and a row with its
  exit signal standing is already closed by the
  seat's own act. The reaper's input is the
  absence: a row whose seat wrote no exit signal
  and shows no movement past the bound reads as
  died-unexpectedly (GR #1822's word), and the
  reaper closes it in that form. The legs'
  boundaries, re-derived on this ground: the
  wrapped-process leg prices the processes the
  house wraps; the anchor leg prices the
  exec-bearing population; the runtime
  termination record prices every session the
  runtime has run; the exit signal prices the
  runtime-seat leg in the layer's own terms; and
  worker-silent (GR #2778) stands for the one
  population none of them sees — the live
  process with the dead turn inside it: a
  session whose runtime row still reads running,
  no anchor emptied, no close written, its last
  movement past the bound with its course open.
  Each population is named against its leg; no
  leg's read is inherited from another's
  write-down. Beside every leg stands the one
  designed exception (GR #2793): a session a
  dispatch marks private does not stand in the
  layer at all — no worker row, no movement, no
  count in any figure or extent. An unnamed row
  is not privacy: a privately-run session standing
  as an unnamed worker row still leaks its
  existence and its timing, so the exception
  excludes the standing itself, at every
  ingestion path. The mark is the dispatch's own
  act, set in the dispatch act itself: the
  dispatch states the private standing on its
  started record (the worker record's `private`,
  in the read-only standing's form), and the
  reported path's writer records the mark in the
  layer's own marks table (`private_marks`) under
  every name the record states — the worker name
  the dispatch emits under, and the seat's agent
  id where the record states it, the two names
  the paths key differently — landing nothing
  else for it. Each path then honors the mark at
  its own landing point, reading the one home:
  the write side's worker events and the
  launcher's terminal write check the name before
  they land; the Monitor's two legs check it at
  their one landing point, the domain sink, on
  the connection the sink already holds — the
  filesystem leg's movements and the runtime
  leg's terminal closures refused by the same
  read, each proved at its own path; and the
  serve's composed standings exclude a name whose
  mark stands at or before its earliest
  observation, in their own form beside the
  landing points' checks. The mark is never
  inferred from content and never retroactive:
  it governs what enters from the marked dispatch
  forward, each path honors it from the moment
  the mark stands in the layer, and a name whose
  evidence predates its mark is pre-mark history
  the mark does not reach. There is no unmark
  act: a dispatch that should not have been
  private is a new dispatch, not a retraction.
  The
  transcript layout this piece carried before —
  `agent-<agent_id>/sessions/<session_id>.jsonl`, one
  transcript per session — was the previous runtime
  generation's store, and the statement stood wrong
  from the moment the runtime changed under it: the
  derivation over transcripts stands proved over the
  store that then stood (GR #1724's face: PR #1740,
  live transcripts on this machine, the reader census's
  14 canonical root transcripts), and its reader stands
  in the tree for any store that carries that shape; the
  current runtime writes no such file on this machine
  (the bounded search stands on GR #2009's face). A
  design statement about a surface's store cites the
  live read it was proved against; this one cites the
  census above.

## Open questions standing over these stores (GR #1760)

The locked design's open questions stand named here,
where a builder of these stores reads — open, not
resolved by any build's momentum; a build that
reaches one stops and surfaces it, and the question
is answered as a design act. Their standing record
is `design/signal-open-questions-of-the-locked-design.md`;
this section carries the three that stand over the
stores themselves.

1. **The raw intake.** Does an ingress need a raw
   landing row before domain writes — a slim intake
   table holding the webhook and emit payloads as
   received, processed into domain rows and pruned —
   as a debugging surface? It is the one place an
   append-shaped table survives the design's
   scrutiny, as staging, not record. The design
   takes no position; whether the debugging value
   pays for the table stands undecided.
2. **History retention.** The history twins and the
   samples grow without bound as designed. The
   design needs a stated retention — or
   partitioning — per table, set by how far back
   tracing actually reaches. No retention stands
   stated. The question is load-bearing now, not
   theoretical: the host-load series (GR #2788)
   writes its `host_samples` rows at a 60-second
   cadence — 1,440 rows a day, growing against this
   unanswered question — and every sampler and
   history twin stands under the same standing.
3. **Logical decoding.** No current consumer needs
   a durable external feed. If one appears — an
   outside subscriber who must not miss changes
   while offline — logical decoding, a replication
   slot over the write-ahead log, is the mechanism,
   adopted then, with its WAL-retention monitoring.
   It is not carried speculatively now.

## The layer's members, named (design-coverage census, 2026-12-29)

The schema's designed members stand named here —
the tables and standing views a builder of these
stores reads for, each with its derivation in the
layer's own form. The census found three tables and
sixteen standing views named nowhere in the corpus;
they stand here as the designed members they are.

**Tables.**

- **deployment_cycle_standings** — the deployment
  updater's per-cycle standing record: one row the
  cycle writes as it runs (its result, and the
  failure's standing since when it fails), from
  which the layer's readers price deployment health.
- **pull_request_files** — the per-file record
  under `pull_requests`: a pull request's changed
  paths as a delivery stated them, keyed by pull
  request and path; the landing and composition
  reads walk it, and a delivery carrying no file
  list writes none.
- **schema_standings** — the layer's own record of
  which schema form stands applied: one row the
  schema's apply writes and the deployment's
  schema-adopt reads back before its work counts.

**Standing views.** Every standing read is a view
over the record; these are the family's members.

- **standing_state** — the serve's composed
  standing read: the prepared panels gathered into
  the one state document (each panel's rows as
  JSON, in their standing order) from which the
  credentialed /state answer and the signal page's
  document derive.
- **standing_worker_movements** — the Monitor's
  movement read: each worker's last movement,
  derived as the greatest of the moments the record
  carries for it — its own row's birth, its Jobs'
  starts and finishes, its claims, its flag stops,
  its pull requests' updates, and the session
  record's acts: the newest `surface_observations`
  moment under the worker's name, the acts the
  Monitor derives from the worker's own session
  record in its own course (GR #2857) — so a seat
  inside a build span reads its last movement at
  its session's latest act, not at its last
  emission-shaped act, and the emission record
  stands for claims and finishes alone — the
  derivation the standing workers and the reaper
  read from.
- **issue_claim** — the claim standing computed at
  read: an issue's holder, from the issue row's own
  claim fields, never a second store; the board
  derivation joins it.
- **standing_corrections** — the reconciler's
  corrections as standing rows, over
  `reconciler_corrections`.
- **standing_doors** — the door axis: the doors the
  standing workers state, with their desks, their
  standing and parked workers, their open Jobs, and
  their assignments' caps.
- **standing_figures** — the figures: each flag's
  standing count over the sanitized texts' flags.
- **standing_flag_stops** — the flag stops with
  their workers' names and each stop's open
  standing, from its cleared moment.
- **standing_pull_requests** — the pull requests
  with their repos' names, over `pull_requests`.
- **standing_relations** — the assignments as
  relations: their roots, repos, and doors.
- **standing_relay_entries** — the direction
  relays with their senders' and targets' names.
- **standing_resource_entries** — the resource
  queues' entries with their workers' names and
  their issues' numbers.
- **standing_triggers** — the triggers with their
  last successes and their failed-fire counts.
- **standing_wake_entries** — the wake entries with
  their subjects resolved against the issues they
  name.
- **standing_work_records** — the Jobs as work
  records: their workers' names and the items they
  stand on, finished and open alike.
- **standing_worktree_entries** — the worktree
  queue's entries with their repos' names.
