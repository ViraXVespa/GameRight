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
- Wire every facade and sibling into `design/routes.yaml`. A doc's header is its index entry — its `Status:` and `Read when:` lines stand in its head, and the index below renders from those headers; no line is appended to the index by hand. Specimen: `design/signal.md` + `design/signal-*.md`.

## Index

Every design doc in this folder, rendered from the docs' own headers — `Status:` and `Read when:` stand in each doc's head, and the table between the markers below is composed from them (the composition stands in the doc toolset's `designindex/`); it is not edited by hand, and a specimen pins it to the composition. The foundation documents are `overview.md` (the project vision and architecture), `constraints.md` (the hard invariants), and `code-map-rows.md` (the code map's authored rows) — they stand in the one table by their own Read when lines, as every doc does.

<!-- design-index:begin -->
| Doc | Kind | Read when |
| --- | --- | --- |
| `code-map-rows.md` | index | authoring a system's placement — the rows are decisions |
| `code-map.md` | index | authoring a system's placement — the rows are decisions |
| `constraints.md` | current plan | before making architectural, tooling, or documentation changes |
| `core-platform-changelog.md` | current plan | the changelog machinery's design — entries, the pool, the derivation modes, and landing assignment |
| `core-platform-registry-and-mcp.md` | current plan | the federated command registry, the generated catalog and job index, or the MCP server's design |
| `core-platform-status-and-watch.md` | current plan | the standing reads' design — the status packet family, the PR watcher, and the public-surface sweep |
| `core-platform.md` | current plan | the core platform's design — the metapackage, the registry, MCP, the changelog machinery, dependencies, and the status/watch/sweep surfaces |
| `coupling.md` | record | GameRight <-> DepthDriver coupling instantiation |
| `decoupling-the-division.md` | current plan | what CI judges on a pull request, what the merge act performs, and what neither may do |
| `decoupling-the-measure.md` | record | what the decoupling is measured against — the end state, the baseline figure, and how the proof re-reads |
| `decoupling-the-surfaces.md` | current plan | how each generated surface decouples — what its PR carries, where its generation is performed, and the one named exception |
| `decoupling.md` | current plan | why a pull request carries no generated global state, where generated surfaces are produced, and what a landing may and may not pay for — the generated-surfaces architecture |
| `doc-refactor.md` | current plan | splitting or refolding an oversized design doc; migrating a legacy manual from `docs/` into `design/`; updating `design/README.md` or `design/routes.yaml` |
| `doc-system-carry-over-checks.md` | record | the carry-over inventory's first half — every check and gate the demo carried, and where each stands in the current machinery |
| `doc-system-carry-over.md` | record | the carry-over inventory — what the demo's design-docs system had that the current system lacked, where each piece stands, and what the Design Inbox consumer requires of the carried-over system |
| `doc-system-code-map-and-guards.md` | current plan | the code map's design, the bounded write batch, the drift guard, or log pruning |
| `doc-system-design-docs.md` | current plan | the design database's own form — facades and siblings, scaffolding, tasks, and tunables |
| `doc-system-roadmap.md` | current plan | the roadmap system's design — its source file, modes, axes, renders, and diagnosis |
| `doc-system.md` | current plan | the doc system's own design — the design-document system, the roadmap machinery, the code map, bounded writing, and the guards |
| `freeze-pull-generate.md` | record | generated-surfaces design record (GR #1403) |
| `godot-gates.md` | current plan | the prove group's Godot half — checks executed inside the real project, and the baselines they ratchet against |
| `godot-lint.md` | current plan | the lint group's design — the GDScript restructuring writers, and why they live in the Godot package |
| `godot-qa-kit.md` | current plan | the folded hygiene kit's design — its registry, its Report grammar, and its one-way dependency |
| `godot-ship.md` | current plan | the ship group's design — the tree's declaration, the targets, and the stamp |
| `godot-shot-capture.md` | current plan | how the shot group drives a game, surveys a project's shot coverage, and records the modes beyond the still capture |
| `godot-shot-images.md` | current plan | the shot group's image work after capture — and why it stands on its own PNG codec |
| `godot-shot-protocol.md` | current plan | the shot protocol's design — the contract between the tool and a game it captures |
| `godot.md` | current plan | the Godot toolsets' design — what is Godot-shaped, where it lives, and why |
| `img-geometry.md` | current plan | imglib's geometry design — how images are sized, fitted, and shrunk without losing pixel art |
| `img-keyer-constants.md` | record | chroma-plate keyer matte tuned constants |
| `img-keyer-plate-constants.md` | record | imglib.key plate helper tuned constants |
| `img-measure.md` | current plan | imglib's measurement half — colour facts, image comparison, and text reports of what an image holds |
| `img.md` | current plan | the img group's design — the thin command surface and the library it stands on |
| `look-context.md` | current plan | `look context`'s design — the bounded packet that replaces assembling routing docs by hand |
| `look.md` | current plan | the look group's design — the read-only lookup surface, both halves |
| `media-clip.md` | current plan | the clip wrapper's design — ops as importable functions, and the recipe layer standing on them |
| `media-panel-books.md` | current plan | the panel-book data model and the three consumers that share it |
| `media-verification.md` | current plan | media's verify-side design — proving things about media files instead of making them |
| `media.md` | current plan | the media toolset's design — the non-generative media utilities, their shape, and their seams |
| `one-breath-loop.md` | current plan | a design change's landing, the design documents as source of truth, the re-triage signal, the state document check |
| `overview.md` | current plan | you need the project vision, architecture, package map, or four-folder layout |
| `prove-baselines-and-sizes.md` | current plan | the size baselines' design — the records, the claim form, the size checks, and the component tier |
| `prove-cases.md` | current plan | prove cases' design — cases as data, their derivation, execution, ledger, coverage, and reach |
| `prove-platform.md` | current plan | the platform sweep's design — what it holds, how it runs, and how tests move into it |
| `prove-selection-budgets.md` | current plan | what a change class may cost, on either path, and how the figures are kept honest |
| `prove-selection-by-reach.md` | current plan | how a change's selection is derived — the classes, the keying, the safe default |
| `prove-selection-repetition.md` | current plan | what counts as a repeated execution, the roads that refuse it, and the one repetition the design prices |
| `prove-selection-two-halves.md` | current plan | which half of Prove runs where, and how the halves divide the work instead of repeating it |
| `prove-selection.md` | current plan | what a change must prove, where the proof runs, and what it may cost — the selection system's design |
| `prove-static-checks.md` | current plan | the static checks' design — the catalogue, what each check judges, and the diff-semantics detectors |
| `prove-triage-and-ruleset.md` | current plan | prove triage's design — failures sorted into kinds, the delta-scoped re-gate — and the ruleset as per-tree data |
| `prove.md` | current plan | prove's design as a whole — what the verification surface is, and where each part's design stands |
| `refactor-hostify.md` | current plan | a size split or extract batch moves methods onto `static func(host, ...)` helpers, retypes moved lines, or a smoke asserts a gameplay formula |
| `refactor.md` | current plan | splitting a Python module or test file; extracting a shared helper; relocating a module or moving code between packages |
| `root-suite.md` | current plan | the root suite's design — what it judges, why it stands doorless, and where its record lives |
| `session-carry-scope.md` | record | what GR #1334's taken decision settles, item by item — (a) pc-offload, (b) the satellites, (c) the premise, (d) the card and the issue, (e) configuration, (f) runner |
| `session-carry.md` | record | the session carry's settled scope — what crossed from the demo's slice system, what did not, and what the carry's configuration surface is |
| `setup-scenarios-and-ci.md` | current plan | scenario profiles' design, the generated CI's design, and the deviations form |
| `setup-starter-and-standup.md` | current plan | the starter's design — what it lays down, the modules, and how a setup is proved |
| `setup.md` | current plan | setup's design beyond generation — the starter, standup, scenario profiles, and the CI checks |
| `signal-authors-ingress-route.md` | current plan | signal — The Author's ingress route (GR #1730) |
| `signal-board-doors-and-grouping-part2.md` | current plan | signal — Board Doors And Grouping (continued) |
| `signal-board-doors-and-grouping.md` | current plan | signal — Board Doors And Grouping |
| `signal-board-views-part2.md` | current plan | signal — Board Views (continued) |
| `signal-board-views.md` | current plan | signal — Board Views |
| `signal-chain-record.md` | current plan | signal — The chain record (GR #2575) |
| `signal-checks-carriage.md` | current plan | signal — The checks carriage (GR #1852) |
| `signal-claiming-at-the-trigger.md` | record | signal — Claiming at the trigger (GR #1729) |
| `signal-consumption-wake-and-reread.md` | current plan | signal — Consumption: wake-and-reread (GR #1768) |
| `signal-conventions.md` | current plan | signal — The conventions |
| `signal-corpus-population.md` | current plan | signal — Corpus population at initialization (GR #1772) |
| `signal-current-set.md` | current plan | signal — The current set (GR #1843) |
| `signal-domain-serve.md` | current plan | signal — The domain serve (GR #1769, GR #1813) |
| `signal-figure-reconciliation.md` | record — retired (GR #2212, 2026-12-27) | signal — The figure reconciliation pass |
| `signal-finely-tuned-machine.md` | current plan | signal — The finely-tuned machine (GR #2035) |
| `signal-github-access-token.md` | current plan | signal — The GitHub access token (GR #1586) |
| `signal-grok-bot-driver.md` | current plan | signal — Grok Bot ingress and egress drivers, POST /observations, HMAC webhook delivery, or automatic setup |
| `signal-grok-build.md` | current plan | signal — Grok Build's surface record: its name and desk identity, reporting path, receiving form and wake, identity split, and setup |
| `signal-grok-cli-driver-conformance.md` | current plan | signal — The Grok CLI driver's conformance (GR #1851) |
| `signal-house-order.md` | current plan | signal — The house order (GR #1558) |
| `signal-journal-record.md` | record | signal — The journal is the record |
| `signal-livestream-mode.md` | current plan | signal — Livestream Mode |
| `signal-merge-event-regeneration.md` | record | signal — The merge-event regeneration |
| `signal-open-questions-of-the-locked-design.md` | current plan | signal — The locked design's open questions (GR #1760, GR #2035) |
| `signal-open-texture-of-the-locked-design.md` | current plan | signal — the locked design's open texture: the questioned trio, the inefficiency note, the design's own hedges, the ingress set's openness |
| `signal-owner-login.md` | current plan | signal — the repo owner's own login on the signal page, the gate behind her writes, and the design-note intake |
| `signal-panel-system.md` | current plan | signal — Panel System |
| `signal-pieces-adapters-and-runtime.md` | record | signal — The pieces |
| `signal-pieces-flag-stop-gpu-and-review.md` | current plan | signal — The pieces: the flag stop, the GPU lane's account and the review capture |
| `signal-pieces-flags-and-unclosed-workers.md` | record | signal — The pieces: flags as journal events and the unclosed-worker cures |
| `signal-pieces-router-reconciler-measures.md` | record | signal — The pieces: the router, the reconciler, the measures and derived signals |
| `signal-pieces-staffing-and-board-reconciler.md` | record | signal — The pieces: the staffing runner and the board-state reconciler |
| `signal-pieces-surface-monitor-domain-landing.md` | current plan | signal — The pieces: the Surface Monitor's domain landing (GR #1957) |
| `signal-pieces-surface-monitor-stores.md` | current plan | signal — The pieces: the Surface Monitor's store shapes, the Muse derivation, and the silence and death legs |
| `signal-pieces-surface-monitor.md` | current plan | signal — The pieces: the Surface Monitor |
| `signal-pr-verdict-read.md` | current plan | signal — The pr-verdict read (GR #1698) |
| `signal-presence.md` | current plan | signal — Presence is automatic |
| `signal-reconciler-condition-responses.md` | current plan | signal — the reconciler noticing: the response each condition kind carries (fired, corrected, or pictured) |
| `signal-reconciler-noticing-and-launcher-part2.md` | current plan | signal — The reconciler noticing and the launcher (GR #1822) (continued) |
| `signal-reconciler-noticing-and-launcher.md` | current plan | signal — The reconciler noticing and the launcher (GR #1822) |
| `signal-reconciler-standing-condition-slices.md` | current plan | signal — the reconciler noticing: the standing-condition slices, the firing classes, and systemic-red |
| `signal-relay.md` | current plan | signal — The relay (GR #1821) |
| `signal-reported-path-only-ingress.md` | current plan | signal — The reported-path-only ingress |
| `signal-resource-monitor.md` | current plan | signal — The Resource Monitor: one resource queue system (GR #1726) |
| `signal-setup-shipped-surface.md` | current plan | signal — Setup is a shipped surface |
| `signal-shadow-discipline.md` | current plan | signal — The shadow discipline and the assignment record (GR #1187) |
| `signal-standing-state-part2.md` | record | signal — The standing state, journal form (the prior generation) (continued) |
| `signal-standing-state.md` | record | signal — The standing state, journal form (the prior generation) |
| `signal-surface-adapter-shapes-and-configurations.md` | current plan | signal — the Surface Adapter: surface shapes, orchestration as a mode, the support configuration, and Author-primary |
| `signal-surface-adapter.md` | current plan | signal — The Surface Adapter (GR #1723) |
| `signal-surface-auth.md` | current plan | signal — how a surface declares its identity and how the domain serve verifies it |
| `signal-surface-realizer.md` | record | signal — The Surface Realizer (GR #1725) |
| `signal-surface-registration.md` | current plan | signal — surface registration, per-surface display configurations, triage assignment, the Orchestrator-to-Surface rename |
| `signal-trigger-census-part2.md` | record | signal — Trigger Census (continued) |
| `signal-trigger-census.md` | record | signal — Trigger Census |
| `signal-triggers.md` | current plan | signal — Triggers |
| `signal-typed-store.md` | record | signal — The typed store (GR #1565) |
| `signal-verification-state.md` | current plan | signal — The verification state (GR #1579) |
| `signal-wake-surface.md` | current plan | signal — The wake surface (GR #1855) |
| `signal-worktree-assignment-pool-author-design.md` | current plan | signal — the worktree queue: the Author's statement of the design, carried whole |
| `signal-worktree-assignment-pool-form.md` | current plan | signal — the worktree queue: the claim, the cut, the flags, the phase prep, cleanup, and the merge-beneath flag |
| `signal-worktree-assignment-pool-routing-and-scope.md` | current plan | signal — the worktree queue: the routing as a variable, and every specialized protocol |
| `signal-worktree-assignment-pool-standing-state.md` | current plan | signal — the worktree queue: the landed first slices and the standing state |
| `signal-worktree-assignment-pool.md` | current plan | signal — the worktree queue: the mechanical prepper for the GUIP lifecycle |
| `signal-write-side.md` | current plan | signal — The write side (GR #1765) |
| `signal.md` | current plan | the signaling module, domain serve, adapters, router, reconciler, board actors, or movement signals |
| `test-ratio.md` | record | test-ratio target and righting course |
| `workflow-doors-agent-configuration.md` | current plan | the design of the doors that declare how agents are set up — agent-routes, conventions, skills |
| `workflow-doors-project-lifecycle.md` | current plan | the design of the doors that bring a project into the harness and carry it to release |
| `workflow-doors-work-cycle.md` | current plan | the design of the doors that carry a piece of work — slice, filing, job-cycle, flow |
| `workflow-doors.md` | current plan | the workflow doors' design — what a door is, the routing table, and the thirteen doors stated by cluster |
<!-- design-index:end -->

Remaining package/subsystem families still in `docs/` are being refolded into `design/` against the `signal.md` specimen (GR #2066, #2055).
