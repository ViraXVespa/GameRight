# GameRight — Constraints

Status: current plan  
Read when: before making architectural, tooling, or documentation changes  
Code: `packages/`, `design/prove_rules.yaml`, `design/routes.yaml`

Hard invariants that every change in GameRight must uphold.

## Architecture & command invariants

- **Federated, one-way dependency graph**: `gameright-core` never requires any toolset package. Toolsets register commands via `gameright.commands` entry points; an uninstalled toolset degrades to a plain-words `INFO` naming its distribution, never a crash or silent skip.
- **Define once, serve everywhere**: CLI, MCP tool list, and `generated/catalog.md` derive from one command definition. Never duplicate command definitions across surfaces.
- **Bounded output & `RESULT` grammar**: Every command bounds stdout (overflowing to `_logs/output-store` with a handle for `gameright look output`) and closes with one machine-readable `RESULT <PASS|FAIL|INFO> ...` line.
- **Fail loudly, confess bypasses**: A missing or invalid required asset/dependency fails loudly in plain words; never invent a silent fallback without owner approval. Any baseline raise carries an explicit reason and issue number.
- **No silent size-cap leakage to Local/Chat-only**: Size-cap enforcement stands only where `surface_config` in `design/routes.yaml` declares it (today: the Cloud shape's standing instances). Never put size-cap rules into Local or Chat-only protocol docs.
- **Gate posture**: Never change a surface's size enforcement in `design/routes.yaml`'s `surface_config`, or the prove ruleset's fallback `gate:` key in `design/prove_rules.yaml`, without explicit owner authorization (GR #1751, GR #1942).

## Documentation & routing invariants

- **Four-folder boundary**: Design lives in `design/`; agent harness protocols live in `protocol/`; current state/divergence lives in `state/`; the doors' manuals (how the commands are used, never the design itself), one-off studies, and one-shot setup guides live in `docs/`. Never mix design and procedure in one file.
- **No boot-file bloat**: `design/README.md` is a topic index, never a boot file. Cold-start reads stay within `boot_max` in `design/routes.yaml`.
- **Every design doc is routed and indexed**: Every `design/*.md` file is wired into `design/routes.yaml` and covered by `design/README.md` (directly or via its indexed facade door's `| Job | Open |` table), verified by `gameright prove load-graph`.
- **Code map stays true**: Every live `.py` / `.gd` file under `packages/` is covered by exactly one row in `design/code-map.md`, verified by `gameright doc code-map check`.
- **Generated surfaces are never hand-edited**: `generated/catalog.md`, `ROADMAP.md`, and generated workflows derive from their sources.

## Verification & delivery invariants

- **Prove against intent**: State the intended outcome in one line before changing behavior and verify against intent and real checks — report "gates pass", never "proved" without owner confirmation on visual/audio outcomes.
- **Never push `main` directly, never force-push; a seat never merges PRs**: Work on a feature/bot branch, keep commits clean and logical, include a `changelog/unreleased/` entry, and open a PR. The landing itself is the desk's act — a settled board is landed by the desk (or main's hand), never by the seat that built it.
