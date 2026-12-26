# Gather — assembly (the deterministic packet)
Skill: flow-gather-assembly
Version: 4
Applies when: a flow run reaches the gather step with impl: assembly — the packet is built by the harness, not by a model
Summary: The assembly implementation's contract, stated: targets derived from the task's own naming, one look-context packet per target under one header, missing sources named on the packet's face.

Address: this step stands at `job-cycle.gather` — resolve it with `gameright look route --job job-cycle.gather` and read the manual it names only on FAIL or for a flag; the packet the arm composes is built at `look.context`.

This text is the contract statement for a registered implementation, not instructions to a model: `gameright flow gather` runs the assembly arm itself, and no model cost is spent building the packet. The packet is a pure function of the tree and the task — the same task over the same tree assembles a byte-identical packet, and no instant and no run id stand in it.

1. Targets are derived, never chosen: the declared code-map areas and routes the task names — a name matches when the whole name stands in the task's text, or every word of it (three letters or more) stands among the task's words — in declaration order, areas first, capped at five. Derivation is bounded to what the task names; when no declared name matches, the one target is the task text itself, and the packet names it as the fallback on its face.
2. Assembly composes one `gameright look context` packet per target under the step's own header into the run's one packet artefact (`packet.md`): the header carries the task, the arm, the targets with the source each derived from, and the sources missing.
3. A source the tree does not declare is recorded in the header's missing line — never silently skipped, and never replaced with a guess.
4. The arm's caps are its own: at most five targets, and inside each target's packet look context's per-section caps under its hard packet cap. The arm carries no narrowing or refining procedure: a named target is gathered as it stands.
5. The arm needs the gameright-look toolset (its look context packet builder), imported lazily — an optional install, never a hard dependency of core. An install without it records the gather step failed in plain words; no packet is fabricated.
6. The packet is the artefact the declaration's contract hands on (`produces: packet`): the steps downstream work from it and do not re-gather what it holds.
