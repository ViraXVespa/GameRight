# Code map

This tree's systems and the code files that are theirs — one
row per distribution package under `packages/` (the tree's
declared code roots), and one row for the root suite: the
tests at the tree's root that no package holds (issue #1008).
A folder tick covers every code file
under it, so a row claims its package's whole tree: the
package's modules under `src/` and its test suite under
`tests/`; the root-suite row claims the root `tests/` folder
the same way. `gameright doc code-map check` diffs this map
against the live files: a code file no row covers is
UNMAPPED, a ticked path that does not exist is MISSING, a
file in two rows is a DUPLICATE.

| System | Live files |
| --- | --- |
| gameright-core — the CLI framework, the federated registry, the contract kit, generation, the MCP server, and the tree readers every toolset stands on | `packages/gameright-core/src/` + `packages/gameright-core/tests/` |
| gameright-doc — the doc group: changelog, roadmap, code map, task, tunable, prune | `packages/gameright-doc/src/` + `packages/gameright-doc/tests/` |
| gameright-prove — the static checks, the diff-driven umbrella, bot-status and the cluster report | `packages/gameright-prove/src/` + `packages/gameright-prove/tests/` |
| gameright-look — context packets and the find batch | `packages/gameright-look/src/` + `packages/gameright-look/tests/` |
| gameright-media — clip edits and placeholder SFX over the compose pipeline | `packages/gameright-media/src/` + `packages/gameright-media/tests/` |
| gameright-img — the image commands over the imglib library | `packages/gameright-img/src/` + `packages/gameright-img/tests/` |
| gameright-godot — the Godot halves of look and prove, the runtime gates, the lint writers, the ship group, and the godot-qa kit it carries | `packages/gameright-godot/src/` + `packages/gameright-godot/tests/` |
| gameright-godot-shot — screenshots and image evidence through the shot protocol | `packages/gameright-godot-shot/src/` + `packages/gameright-godot-shot/tests/` |
| gameright-signal — the excludable movement-signaling module: the append-only journal, the four conventions, the adapters of record, the router, and the reconciler | `packages/gameright-signal/src/` + `packages/gameright-signal/tests/` |
| root suite — the tree's own guard layer: the package guards, the command-coverage map, the metapackage and benchmark records, and the integration tests no package suite holds | `tests/` |
