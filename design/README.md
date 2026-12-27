# Design database

Status: index  
Read when: you need a topic file  

This folder is the single human- and machine-readable source of truth for GameRight's design, direction, and decisions.  
It is not a boot file. Do not open its tables "for context".

## Four-folder layout

| Folder | Role |
|---|---|
| `design/` | Single source of truth for project design, direction, and decisions (this database) |
| `protocol/` | `AGENTS.md` routing and agent harness protocols |
| `state/` | Current codebase state, divergence from design, baselines, and benchmarks |
| `docs/` | One-off studies and one-shot repo setup/onboarding guides (outside the harness) |

## Status key

Kinds (the `Status:` header in a design doc): `current plan` (settled design the repo builds to), `index` (a front door like this file), `record` (a measured or decided record).

Lifecycle (the Status column in tables below): `settled` (decided and in force), `in build` (being built), `open` (owner decision pending).

## Specimen convention (for refolding families)

Each system has one flat facade door `design/<system>.md` and flat single-concern siblings `design/<system>-<concern>.md`:
- Facade header: `# <System>`, `Status: current plan`, `Read when:`, `Code:` (pointing to `design/code-map-rows.md` rows), concise invariants, and a `| Job | Open |` table linking every flat sibling.
- Sibling header: `# <Title>`, `Status: current plan` (or `record`), `Read when:`. Every file stays under 8,192 bytes (`subpage` tier).
- Wire every facade and sibling into `design/routes.yaml` and link the facade here. Specimen: `design/signal.md` + `design/signal-*.md`.

## Foundation documents

| Doc | What it is | Status |
|---|---|---|
| `overview.md` | Project vision, architecture, 9-package map, four-folder split | settled |
| `constraints.md` | Hard invariants, must / must-not rules | settled |
| `code-map-rows.md` | The code map's authored rows, one row per system — the live map's source; the map itself is its render, published at the Pages publish and materialized on demand | settled |

## Topic map

| When the work is about… | File |
|---|---|
| Signaling, journal, domain serve, adapters, router, reconciler, board actors (specimen) | `signal.md` |
| Generated-surfaces decision record (freeze, pull, generate) | `freeze-pull-generate.md` |
| Chroma-plate keyer matte tuned constants (record) | `img-keyer-constants.md` |
| `imglib.key` plate helper tuned constants (record) | `img-keyer-plate-constants.md` |
| GameRight ↔ DepthDriver coupling instantiation (record) | `coupling.md` |
| Test-ratio target and righting course (record) | `test-ratio.md` |
| Prove selection — what a change must prove, where it runs, budgets, repetition | `prove-selection.md` |
| Decoupling — generated surfaces allocated and rendered at the merge, CI as conformance | `decoupling.md` |
| The Godot toolsets — the shot protocol, runtime gates, lint writers, the godot-qa kit | `godot.md` |
| The media toolset — clip and compose, the panel-book line, the verification group | `media.md` |
| The look group — the read-only lookup surface and its context packet | `look.md` |
| The img toolset and imglib beyond the keyer — geometry, colour, programmatic eyes | `img.md` |
| Core platform — metapackage, registry, MCP, changelog, deps, status/watch/sweep | `core-platform.md` |
| The doc system's own design — design documents, roadmap machinery, code map, guards | `doc-system.md` |
| Prove's design, completed — baselines and sizes, cases, static checks, triage, ruleset | `prove.md` |
| The workflow doors — the door/job system and the fourteen workflow doors | `workflow-doors.md` |
| The root suite — the tree's doorless guard layer | `root-suite.md` |
| Setup beyond generation — the starter, standup, scenario profiles, the CI checks | `setup.md` |
| The one-breath loop — design landings in one breath, the re-triage signal, the state document check | `one-breath-loop.md` |
| Splitting/extracting/relocating Python modules (recipe) | `refactor.md` |
| Hostify splits, GDScript types on moved lines, shared calculations (recipe) | `refactor-hostify.md` |
| Refolding or splitting design docs into `design/` (recipe) | `doc-refactor.md` |
| Session carry — the settled scope of the slice carry, transcribed from GR #1334's record (record) | `session-carry.md` |

Remaining package/subsystem families still in `docs/` are being refolded into `design/` against the `signal.md` specimen (GR #2066, #2055).
