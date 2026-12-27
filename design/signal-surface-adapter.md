# The Surface Adapter (GR #1723)

Status: current plan
Read when: signal — The Surface Adapter (GR #1723)

The new signal system's per-surface app (the design of
record, GR #1721), in the Author's naming: the app as a
whole is the **Surface Adapter**; its ingestion part is the
Surface Monitor; its outbound part — uniform NOTIFY events
converted into predictable agentic responses from the
configured surface — is the Surface Realizer. Her
distillation places the same step on both sides of the
journal: Surface Input -> Made ingestible -> Logged to
Journal; Journal Event -> Made ingestible -> Surface
Processes NOTIFY — and the made-ingestible step is the
swappable drivers.

`surfaceadapter` is that app: one process per surface, its
governing logics — the poll cycle's shape, the cursor's
keeping, the notify cycle's shape — identical on every
surface, and its per-surface difference carried entirely by
its drivers. An ingestion driver reads its surface's input
and makes each record an envelope event; a realization
driver makes a journal event into the surface's notice.
A new surface is added by writing its drivers and
registering their factory, never by forking the app.

The first driver set is Muse's (`musedriver`): its
sessions stand in the runtime's own store as tables —
`agent.agents`, `agent.subagent_items`,
`agent.context_items` — on the platform's side by design,
answering through the runtime's own interface,
agent-mediated, with no file, CLI, or DSN on the
deployment's machine (GR #1310's probe census; the
statement's proving reads stand whole in the Monitor
piece, `signal-pieces-surface-monitor.md`, and on
GR #2144's face). Its ingestion driver reads the agents
born past its watermark and each known agent's items
past a per-agent sequence frontier — a session header
synthesized from the agent's birth, a subagent's
transcript keyed on its agent id — making each record
ingestible as a `surface.record` event keyed by the
record's own identity, so the same record read twice
keys identically. The store's former shape — session
transcripts as JSONL under one root,
`agent-<agent_id>/sessions/<session_id>.jsonl`, read
past a per-file byte cursor — stood and was proved
(GR #1723's landing record, PR #1744; GR #1724's proof,
PR #1740; the 2026-12-19 census's 11,217 session files)
and was removed when the runtime changed its store's
form in the window 2026-12-22–27; the folder reader is
struck, and the table form stands in its place. What a
record means — the lifecycle the Monitor derives from
session data — is GR #1724's build on the ingestion
driver's shape; the response machinery that answers a
notice is GR #1725's build on the notice form. The second
driver set is Grok Build's (`grokdriver`, GR #1749): the
Monitor's Grok driver standing under the same interface,
its records made ingestible in the same form and its
factory registered beside Muse's, so the app polls the
Grok store as it polls Muse's sessions; it carries the
ingestion half only, no realization driver standing for
the surface yet. The process
form stands as `gameright signal adapter` (one cycle), and
the module's `main` with `--interval` stands as the
per-surface process.
