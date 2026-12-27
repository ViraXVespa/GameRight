# The pieces: the Surface Monitor

Status: current plan
Read when: signal — The pieces: the Surface Monitor

- **The Surface Monitor** (GR #1724) is the Surface
  Adapter's ingestion part, and it reverses the worker
  runtime's default: programmatic observation is the
  default wherever a system has access to its own session
  logs, and the reported path above stands as the fallback
  for a surface with no readable session store — kept,
  named as fallback, and never the default where a store
  stands readable. The Monitor stands on an ingestion
  driver's read (GR #1723: the driver makes the surface's
  records ingestible, whole and keyed) and derives what
  the records mean, per store shape. Over the previous
  generation's transcript store it derived a spawned
  session's `worker.started` and `worker.finished`,
  keyed exactly as the runtime adapter's observed
  derivation keys them, so a movement both paths derive
  fires once — the finish from the parent's completion
  handoff, the work label from the worker's own brief,
  the desk from its lineage root, and no death: a quiet
  worker reads running, and its death stays the runtime
  adapter's one heartbeat-missed derivation over the same
  records. It also derived `worker.activity` — the
  session reader's tool-call supply in product form: one
  event per tool call a worker's own transcript records,
  its summary the tool's name and a screened digest of
  its salient argument under the reader screen's
  discipline. That derivation stands proved over the
  store that then stood (GR #1724's face), and its reader
  stands in the tree for any store that carries that
  shape; it is not the standing Muse derivation — the
  standing store's derivation is stated below, on its own
  terms. That supply is the chat-history-to-readable
  piece in its first home (the Author's "It's both."):
  the Monitor's uniform logic turning what the driver
  reads into readable form. Its second home — an internal
  writer standing after the Monitor — stands staged under
  GR #1727. The Monitor's first cycle is a silent
  baseline, as every adapter's is: movement is what
  changes after it. Two store shapes stand under it, one
  per surface's own records. Grok
  Build's is its session store, on its own machine — the
  layout the Author's Question 4 answer names, organized
  first by working directory and second by session id —
  and the Grok Build driver (GR #1742,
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
  restored: the process read — a process identity
  recorded at a start, liveness read from the
  table, an exit where the supervisor reaped it —
  designed and built in the retired generation
  (GR #1069's pidfile discipline and warden,
  GR #1584's NOTIFY-wired departure records for
  unexpectedly exited workers, GR #1822's launcher
  writing a wrapped process's exit as
  died-unexpectedly with its exit state). Its
  boundary, re-derived against this feed on
  GR #2182's face: the read stands for the
  processes the house wraps, whose exits the layer
  carries today; the current runtime's seats stand
  in no process table on the Monitor's machine and
  the runtime writes no per-seat process identity
  into any store — the observation the leg needs
  is the runtime's to write, and until it stands,
  a runtime seat's death is not an observable, and
  the layer derives the two silence forms above
  instead of stating one. The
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
  **The Monitor's domain landing (GR #1957)** carries
  the derivation onto the domain layer, where the
  deployment now stands: the Monitor's sink is
  `gameright.signal.domainmonitor`'s domain sink — each
  derived movement lands as one row of the domain
  schema's `surface_observations`, in its own
  transaction, keyed by the movement's own source key
  so the same movement derived twice lands once — and
  the landing writes the worker's liveness onto its
  own row in the same transaction (GR #2239): the
  row stands up under the movement's worker name
  where none stands, and takes the stamp — alive
  where the latest lifecycle movement is no finish,
  last-seen the newest movement's own moment — so a
  seat's being alive stands as a fact on its row,
  written when it was observed, not reconstructed
  by whichever reader comes next; a movement that
  lands no row (its key taken) stamps nothing — and
  the read layer composes each observed worker's
  standing observation (its last movement, its current
  act, its lifecycle state) as the prepared state's
  `surface_observations` member, the member the page's
  dynamic components read: a seat's status as an
  observation, not a stamp. A deployment runner stands
  the Monitor up over the Muse surface's standing
  store beside the domain consumers, on the wake
  GR #1723 settled — the watchdog package's filesystem
  events as the accelerator, the kept cursor as the
  truth, a slow backstop cycle behind both, the first
  cycle a silent baseline. The Grok driver's domain
  form is ``build_grok_monitor`` (GR #2256), riding
  the same sink. The local surface's main session is
  the author's contact. The Monitor observes the
  subagents that session spawns; a session with no
  parent is not a worker. Egress is the domain
  consumer on ``gameright_domain`` and the wake
  channel: a NOTIFY wakes a re-read. The desk route
  raises a delivery addressed to this surface's own
  desk or to a layer desk it is sitting. The exception
  route raises a wake addressed to the owner by name
  only when its subject stands in this surface's own
  observations. The journal-era realizer is not
  that path.

**The adapter boundary.** What is one is the layer's
side of the boundary: the normalization that makes a
surface's records ingestible, the sink they land in,
and the notice shape — the form in which a surface's
records enter the layer is the same for every surface.
The surface's side of its adapter is shaped by where
the surface lives: a local surface reads its own
machine's store directly; a cloud surface has no local
store to read, and its records move by the remote form
— signed egress and the serve's observation route. A
difference on the surface's side is its design working,
not a second dialect of the layer's side. The Monitor
is the local form of that boundary — the derivation
above reads the surface's own store on the Monitor's
own machine; the boundary itself stands in the Surface
Adapter piece, and the cloud form in the
reported-path-only ingress piece.
