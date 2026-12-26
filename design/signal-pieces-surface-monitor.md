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
  session files the runtime writes on the Monitor's own
  machine, and the Grok Build driver (GR #1742,
  `gameright.signal.grokdriver`), over Grok Build's
  session store on its own machine — the layout the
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
  the Monitor up over the Muse driver's store on its
  poll cadence, beside the domain consumers; the Grok
  driver's domain form is GR #1955's piece, riding the
  same sink. The realization half of the journal-era
  Adapter (surfacerealizer) has no domain form in this
  build: notices ride the domain layer's own relay and
  deliveries, and the module stands as the journal
  layer's, beside the drivers' journal forms.
