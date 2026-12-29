# Doc refactor recipe

Status: current plan
Read when: splitting or refolding an oversized design doc; migrating a legacy manual from `docs/` into `design/`; updating `design/README.md` or `design/routes.yaml`

Use this recipe when refolding a system's documentation into GameRight's `design/` Design Database layout (matching `WhatDwellsBelow-demo/design/`).

## Folder boundaries

- `design/` — single human- and machine-readable source of truth for the project's design, architecture, and decisions.
- `protocol/` — `AGENTS.md` routing and agent harness protocols only (flat files, no nested subdirectories).
- `state/` — glance view of current codebase state, baselines, benchmarks, and divergence from intended design.
- `docs/` — outside the GameRight harness machinery; the doors' manuals (usage, never design), one-off studies, and one-shot repo setup guides.

## Facade + flat sibling pattern

Each documented system has one flat facade door `design/<system>.md` and flat single-concern siblings `design/<system>-<concern>.md`:

1. **Facade header:** `# <System>`, `Status: current plan` (or `settled`), `Read when:`, `Code:` pointing to the system's `design/code-map.md` row(s), core invariants, and a `| Job | Open |` table linking every flat sibling.
2. **Sibling header:** `# <Title>`, `Status: current plan` (or `record`), `Read when:`. One cohesive concern per file; never split mid-paragraph or by mechanical byte slicing.
3. **Wire every file in the same change:**
   - Add or update the door and its `jobs:` in `design/routes.yaml`.
   - Link the facade row in `design/README.md` (index covers table-linked flat siblings).
   - Remove the superseded `docs/<system>*` files once all content and links are moved.
4. **Verify in one batch:** run `gameright prove load-graph`, `gameright prove docs-size`, `gameright prove word-ban`, and `gameright doc code-map check`.
