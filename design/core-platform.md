# Core platform

Status: current plan  
Read when: the core platform's design — the metapackage, the registry, MCP, the changelog machinery, dependencies, and the status/watch/sweep surfaces  
Code: `packages/gameright-core/` (code-map: `gameright-core`, `changelog`, `mcp`, `generation`, `deps`, `status packet`, `status report`, `status claims`, `status receipts`, `status pr verify`, `status landing`, `status board actors`, `status gates`, `status cross-checks`, `status orient`, `watch`, `sweep`)

The core platform is the layer every toolset stands on. It ships the `gameright` CLI itself, the one command registry every surface serves, and the platform machinery no single toolset owns: the changelog, the MCP server, dependency manifests, and the standing reads (status, watch, sweep) that report the work's state. The root metapackage `gameright` carries no code and no entry points of its own: it pins the nine distributions at one unified version, and each toolset is also installable alone.

## Core invariants

- **Core never requires a toolset.** Each installed toolset registers its commands through the `gameright.commands` entry-point group, exactly as a third-party toolset would. The surface an install serves is exactly the toolsets it installed — signal is the standing specimen: an install without it simply omits the `signal` group.
- **Define once, serve everywhere.** A command is defined exactly once in its package; the CLI parser, the MCP tool list, the catalog, and the job index are all generated from those definitions, never hand-kept.
- **What everything requires lives in core.** The changelog mechanics stand in core by the standing ruling, though the `doc` group serves the command; the same rule places the registry, the contract kit, and the shared lookups here.
- **Bounded output, whole record.** Every command ends with the machine-readable `RESULT` line and the exit-code convention; a body that exceeds the stdout budget is kept whole in the output store and the caller is served the bounded form with the route to the whole.

## The parts, and where they live

- **The registry and the MCP surface** — [core-platform-registry-and-mcp.md](core-platform-registry-and-mcp.md): the federated registry, the generated surfaces, and the MCP server that serves the same definitions to agents.
- **The changelog** — [core-platform-changelog.md](core-platform-changelog.md): one entry per change, in the change's own PR; numbering allocated at the landing, never claimed in the branch.
- **The standing reads** — [core-platform-status-and-watch.md](core-platform-status-and-watch.md): the status packet and its family, the PR watcher, and the public-surface sweep — the reads that report state without deriving it a second time.
- **Generation** — the generated surfaces' design record stands at [decoupling.md](decoupling.md) (freeze-pull-generate its ancestor record): generation happens at the merge from the registry, in landing order, and the renders are produced at the Pages publish — never in every branch.
- **Dependencies** — each toolset declares its external programs in its own deps fragment set; `gameright prove deps` aggregates the manifests of the toolsets actually installed and judges that install, so a partial install is only ever asked for its own toolsets' deps. A tree may carry a deps declaration of its own, judged merged with the declarations. The setup family's record carries the setup-side form ([setup.md](setup.md)).
- **Flow** — the flow group's design (the GUIP cycle declared as data) is carried by the workflow doors' record ([workflow-doors.md](workflow-doors.md)), where the flow door stands among the fourteen.

## Jobs

| Job | Open |
|---|---|
| The registry and the MCP surface | [core-platform-registry-and-mcp.md](core-platform-registry-and-mcp.md) |
| The changelog | [core-platform-changelog.md](core-platform-changelog.md) |
| Status, watch, and sweep | [core-platform-status-and-watch.md](core-platform-status-and-watch.md) |

- **The guarded seam is not a requirement.** The law is the dependency direction: core requires no other package, and every other package may require core, never the reverse (the Author's ruling on GR #2937, 2026-12-30 — design statement 76). A deferred, guarded import of a toolset's module — one that degrades in plain words with the toolset absent and leaves core standing whole — is the federation seam the federation runs on, not a requirement and not a breach of this platform's law. The status packet's db leg reading signal's statusread under that guard is the standing specimen.
