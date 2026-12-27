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
  the records mean: a spawned session's `worker.started`
  and `worker.finished`, keyed exactly as the runtime
  adapter's observed derivation keys them, so a movement
  both paths derive fires once — the finish from the
  parent's completion handoff, the work label from the
  worker's own brief, the desk from its lineage root, and
  no death: a quiet worker reads running, and its death
  stays the runtime adapter's one heartbeat-missed
  derivation over the same records. It also derives
  `worker.activity` — the session reader's tool-call
  supply in product form: one event per tool call a
  worker's own transcript records, its summary the tool's
  name and a screened digest of its salient argument
  under the reader screen's discipline. That supply is
  the chat-history-to-readable piece in its first home
  (the Author's "It's both."): the Monitor's uniform
  logic turning what the driver reads into readable form.
  Its second home — an internal writer standing after the
  Monitor — stands staged under GR #1727. The Monitor's
  first poll is a silent baseline, as every adapter's is:
  movement is what changes after it. Two drivers stand
  beside each other under it: the Muse driver, over the
  runtime's session tables, and the Grok Build driver
  (GR #1742, `gameright.signal.grokdriver`), over Grok
  Build's session store on its own machine — the layout the
  Author's Question 4 answer names, organized first by
  working directory and second by session id. The Grok
  driver reads the three records that state a session's
  movement and nothing else: `summary.json` states the
  session and its birth; `subagents/<child>/meta.json`,
  the surface's own spawn record, states the join (its
  brief riding the spawn call, so the label derivation
  reads it unchanged) and the finish (its header's fields
  alone — the child's report body is never read into a
  record); and `updates.jsonl` states the session's tool
  calls, for the activity supply. A child whose own
  session directory stands outside the store the driver
  is pointed at still has its birth stated, by its spawn
  record's start. The driver reads its store and never
  writes it; the deployment's route to the store is the
  deployment's act, as the Monitor's wiring is.
  **The Muse driver's store, stated from its founding
  faces** (the house's form: a design statement about the
  runtime's stores cites the live read it was proved
  against — statement and proof travel together). The
  runtime keeps every agent and its transcript items as
  tables — `agent.agents` (births, parentage, state),
  `agent.subagent_items` (a subagent's items),
  `agent.context_items` (a root agent's) — on the
  platform's side by design: the store answers through
  the runtime's own interface, agent-mediated, with no
  wire endpoint, file, CLI, or DSN on the deployment's
  machine (GR #1310's probe census, standing as fact).
  The driver reads those tables through that interface
  (the Author's ruling, GR #2144, 2026-12-27): agents
  born past its watermark, each known agent's items past
  its sequence frontier, a session header synthesized
  from the agent's birth — a subagent's transcript keyed
  on its agent id, the identity its spawn record's
  output names, its `session_id` standing NULL in the
  store. The driver's first form read the store's former
  shape — session transcripts as JSONL under
  `~/agents/agent-<agent_id>/sessions/<session_id>.jsonl`,
  appended live — and that shape stood and was proved:
  GR #1723's landing record (PR #1744, merged 2026-12-21)
  over a specimen and live roots, GR #1724's proof
  record (PR #1740, merged 2026-12-22) deriving a
  worker's started, label, and activity over six real
  session files plus an appended spawn, the desk's
  reader census of 2026-12-19 counting 11,217 session
  files standing. The store changed form in the window
  2026-12-22–27: the live reads of 2026-12-27
  (GR #2144's re-grounding, comment 8114619800) found
  `~/agents` emptied (its entries last changed
  2026-12-22 05:46 UTC), no transcript file standing
  under the home tree, and the tables carrying every
  record the derivation keys on. The folder reader is
  struck; the table form stands in its place — one
  generation. What the runtime writes to a folder today
  is a different thing, and is stated in its own proved
  shape: `~/workspace/agents`, one directory per agent
  id holding its backgrounded processes' output
  (`exec-logs/`) and saved tool results (`tool-output/`),
  written as the work happens — a live feed of process
  activity, the feed the house reads seat activity from.
  It carries no session lifecycle and no driver reads it
  for one; its place in this design is the cycle's wake.
  **The Monitor's domain landing (GR #1957)** carries
  the derivation onto the domain layer, where the
  deployment now stands: the Monitor's sink is
  `gameright.signal.domainmonitor`'s domain sink — each
  derived movement lands as one row of the domain
  schema's `surface_observations`, in its own
  transaction, keyed by the movement's own source key
  so the same movement derived twice lands once — and
  the read layer composes each observed worker's
  standing observation (its last movement, its current
  act, its lifecycle state) as the prepared state's
  `surface_observations` member, the member the page's
  dynamic components read: a seat's status as an
  observation, not a stamp. A deployment runner stands
  the Monitor up over the Muse driver's table form,
  beside the domain consumers. Its cycle's wake is the
  form GR #1723's face settled (its watchdog weighing,
  comment 7938867647): filesystem events as the
  accelerator, the driver's kept cursor as the truth —
  a write to the agents-folder feed wakes the cycle, an
  agent stages the tables' delta through the runtime's
  interface, and the runner reads the stage and derives;
  no timed poll discovers movement, and a missed event
  costs at most the delay to the next write, the cursor
  — never the event — stating what has been read. The
  Grok driver's domain form is GR #1955's piece, riding
  the same sink. The realization half of the journal-era
  Adapter (surfacerealizer) has no domain form in this
  build: notices ride the domain layer's own relay and
  deliveries, and the module stands as the journal
  layer's, beside the drivers' journal forms.
