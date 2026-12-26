# How GameRight Works


GameRight is a portable agent coding harness, and it hangs together around one centre: a registry where every command is defined once, with the CLI parser and the MCP tool list generated from those definitions — so the surface an agent gets is exactly the toolsets installed, and the CLI and MCP surfaces are the same surface. Around that centre sits the discipline the harness exists to carry: a session works from a maintained, stingy index of what the project knows, fed by the project's own design documents, and builds its context packet from that index. Prove, status, and the signal system wrap around the work — checking it, reporting it as current state, and recording it as events — and the domain toolsets register their commands onto the same core rather than standing as separate tools.

For what GameRight is — and why it exists — see [What is GameRight?](what-is-gameright.md).

**[Core registry & generated surfaces](how/core.md)** — Every command in GameRight is defined once in a federated registry, and the CLI parser, the MCP tool list, and the catalog are generated from those definitions. This is the centre: it is what makes the CLI and the MCP surface one surface, and what makes the surface you get exactly the toolsets you installed.

**[The slice/session system](how/slice.md)** — The discipline at the harness's heart. A session works from a maintained index of what the project knows — seeded from the project's map, changed only through the tool, every change kept in a delta log — and its context packet is expanded from that index, small because the index is stingy.

**[The design-doc system](how/design-doc.md)** — The project's design documents kept as maintained data: routes, code map, roadmap, tunables, tasks, plus the changelog pool and landing machinery. It is the discipline's largest surface, and it feeds the slice index the map it starts from.

**[Prove](how/prove.md)** — The verification system: checks run over a change range, baselines that can only move with a reasoned raise, and file-cap and docs-size gates. A baseline raise is a labelled confession — the check records that a limit moved, and why.

**[The signal system](how/signal.md)** — The domain system a new setup stands up: standing records on PostgreSQL, a write side that takes movement in, and a read layer whose prepared views the serve answers from. The published signaling pages are generated from it, so what the pages show is the domain layer's own account, not a second one. The journal form is the prior generation, named where its history stands.

**[Status](how/status.md)** — Current state read as one projection: the claims board, the status packet, PR verification, and seat-span records. It reads the signal system's domain layer and GitHub, and its packet is the house's status instrument.

**[Setup](how/setup.md)** — How a project adopts GameRight: starter generation, install, warm-venv proof, and CI setup forms. It writes a consumer project's design directory and CI from the doc and prove forms — and its newest face is the guided Grok Build setup.

**[Watch](how/watch.md)** — The PR watcher: it reads a pull request's CI state to a verdict. Its verdicts are what Prove's board half is read through, so a red PR is a known state, not a discovery someone makes later.

**[Skills](how/skills.md)** — Skill packs for the harness: a registry, pins, guards, and settings. Packs register into the core surface, and flow settings — like the Understand flow's web-search toggle — ride here.

**[Sweep](how/sweep.md)** — Board and repo sweeps, and the retire machinery that stands things down cleanly. It operates over GitHub boards and the doc system.

**[CI forms](how/ci-forms.md)** — A consumer repo's CI workflow as generated, checked forms: steps, provisions, and deviations, all stated rather than improvised. This is the carrier that takes prove and setup into a project's GitHub Actions.

**[The toolset packages](how/toolsets.md)** — The domain toolsets that register onto core: **img** (image operations), **look** (visual review), **media**, **godot** (Godot project tooling), and **godot-shot** (screenshot tooling). Optional and modular — the harness's foundation is generic, and the Godot toolsets are the included example, not the premise.
