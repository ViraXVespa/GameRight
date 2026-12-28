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
  its summary the call's act stated under the reader
  screen's discipline — in the per-tool display form
  where a rule names the tool (GR #2422, slice D: a
  read states `read {filename}`, an exec its command's
  head, a search its query as the statement), the
  tool's name and a screened digest of its salient
  argument where no rule names it, and the tool's name
  alone with the withholding stated where the screen
  withholds — a withheld call stays name-alone under
  every form, by design. That derivation stands proved over the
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
  per surface's own records.
  The two store shapes under it, the derivation over Muse's standing store, and the silence and death legs stand in [the Surface Monitor's store shapes](signal-pieces-surface-monitor-stores.md).
  The Monitor's domain landing (GR #1957) stands in [the Surface Monitor's domain landing](signal-pieces-surface-monitor-domain-landing.md).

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
