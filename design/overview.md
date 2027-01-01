# GameRight — Overview

Status: current plan  
Read when: you need the project vision, architecture, package map, or four-folder layout  
Code: `packages/`, `design/code-map.md`

GameRight is a portable, token-efficient agent coding harness for game development (and general software trees). Its center is one discipline: an agent session works from a maintained index of what the project knows — seeded from the project's design database, changed only through bounded tools, with every change verified against intent and recorded cleanly.

## Four-folder documentation architecture

- **`design/`** — Single human- and machine-readable source of truth for the project's design, direction, and decisions. Organized as a flat Design Database: `design/README.md` (topic index, never a boot file), project-wide doors (`overview.md`, `constraints.md`, `code-map.md`), config/rule files (`routes.yaml`, `prove_rules.yaml`, `affected.yaml`, `roadmap.yaml`, `word-ban.toml`), and per-system facades (`design/<system>.md`) with flat single-concern siblings (`design/<system>-<concern>.md`).
- **`protocol/`** — Strictly `AGENTS.md` routing and agent harness protocols (surfaces, worker rules, slice cycle, closing checks, filing, maintenance charter).
- **`state/`** — Glance view of current codebase state and how it diverges from intended design: `state/baseline-records/`, `state/benchmarks/`, and the Course Correction Plan's working list, which stands as rows in the design database's `state` schema (GR #3070).
- **`docs/`** — The human-readable manuals and the one-off material, outside the harness machinery. One manual per door (`docs/<door>.md` with its part folders), stating how its commands are used — the design itself stands in `design/`, never only in a manual — beside one-off studies and one-shot repo setup/onboarding guides (`what-is-gameright.md`, `install.md`, `adopting/`, `game-setup/`, `non-godot.md`, `publishing.md`, `credits/`, and one-shot signal setup guides). No design, protocol, or state lives here.

## Package architecture

GameRight ships as nine federated Python distributions under `packages/` (plus the root metapackage `gameright`). `gameright-core` never requires any toolset; each installed toolset registers its commands through the `gameright.commands` entry-point group.

| Package | Responsibility |
|---|---|
| `gameright-core` | CLI (`gameright` / `gr`), federated command registry, bounded stdout + output store, changelog, MCP server, setup/CI/starter, flow, status, watch, sweep, skills, agent routes, slice |
| `gameright-doc` | Bounded doc writing (`patch`, `task`, `tunable`, `new`), code-map, roadmap, drift guard, log pruning |
| `gameright-prove` | Generic static checks (`contracts`, `catalogs`, `load-graph`, `docs-size`, `file-cap`, `facade-graph`, `word-ban`, `floor-check`, `affected-tests`), baselines, diff-driven prove umbrella |
| `gameright-look` | Context packet assembly, find batch (`xref`, `func`, `route`, `stat`, `changed`), run summaries, paged output |
| `gameright-media` | Non-generative media utilities: ffmpeg clip ops, placeholder SFX, panel books, animatics, media review |
| `gameright-img` | Image commands (`key`, `remap`, `matte`, `compare`, `keytest`) over `imglib` |
| `gameright-godot` | Godot toolset: GDScript look/lint writers, `script-cap`, runtime gates, `ship` export targets, `godot-qa` bridges |
| `gameright-godot-shot` | Screenshot protocol, capture flows, curve/bake, diff/crop/zoom, OCR, review |
| `gameright-signal` | Excludable multi-agent signaling: domain serve, Postgres store, adapters, router, reconciler, board actors, landing, staffing, resource monitor |

## Two surfaces, one registry

Every command is defined once in its package and served identically through:
- **CLI**: `gameright <group> <command>` (alias `gr`)
- **MCP**: `gameright doc mcp` (stdio; read-only unless `--write`)
- **Catalog**: `generated/catalog.md` (generated from the same definitions, never hand-edited)
