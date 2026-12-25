## 2. What the game repo itself carries

The commands work on the game tree through `--root <tree>`;
what they read and write follows the layout the demo
established:

- **`design/`** — the doc surfaces: `design/routes.yaml` (the
  doors `gameright look route` reads and `gameright prove
  load-graph` checks against the design docs; its top-level
  `code_roots` list, when present, declares where the tree's
  own code lives for `doc code-map check`, `prove script-cap`,
  and the lint group — default `scripts/` and `tools/data/`),
  `design/code-map.md` (`gameright doc code-map`),
  `design/tunables*.md` (`gameright doc tunable`), and
  `design/tasks/` (`gameright doc task`). `gameright look
  context` assembles its packets from a tree's declared
  sources — routes, codemap, the catalog, README/CONVENTIONS,
  and the Markdown under `design/` — naming any source that is
  absent rather than erroring. The declaration is one line —
  `code_roots: [src]` — and the default roots hold whatever
  code the project puts there: `scripts/` holds Python
  modules as legitimately as GDScript.
- **`protocol/`** — the project's working rules: operating
  procedures, machine protocols, checklists, and standing
  discipline, with its own `README.md` index. (The
  `protocol/` prescription is carried in GameRight 0.1.6 and
  later; older releases prescribe `design/` only.) It is the second
  folder of the split the design-documentation
  system prescribes — `design/` holds what the project *is*,
  `protocol/` holds how agents work on it, `state/` holds
  where the project stands now, and the kinds never
  mix in one file. No command reads `protocol/` today — the
  checkers and context packets cover the `design/` surfaces —
  so the folder is held true by its index and its readers; it
  is prescribed because the split is what keeps working rules
  from dissolving into the design docs, as they did in the
  demo's single folder. The shapes (both indexes, the
  protocol doc's Status line and Decided record, the
  closed status vocabulary) are specified in
  [doc.md](../doc/design-documentation-system.md#the-design-documentation-system).
- **`tools/data/`** — the data files the Godot-side tools
  read: shot flows (`shot-flows/*.json` and
  `shot-flows/states.json`), the movie catalog (`movies.json`),
  the tutorial manifest (`tutorial_shots.json`), text-size
  measurements (`text-size.json`), SFX cue specs
  (`sfx-cues.json`), and the godot-qa allow/hold files
  (`dupes_allow.json`, `unused_hold.json`).
- **`_logs/`** — run logs in the demo's layout (an index plus
  one stamped summary per run): `gameright look summary` reads
  them back in brief, and `gameright doc prune` keeps the tree
  under a size budget, always keeping each job's newest run.
- **`SETUP_NOTES.md`** — at the root: the setup's record of
  itself (what was configured, what was deliberately skipped
  and why, any layout seams found). The starter writes the
  skeleton once, at lay-down, and never touches it again;
  an adopting repo writes its own during setup
  ([adopting.md](../adopting.md)'s closing section).
- **A changelog of its own** — see the next section.

A tree that lacks a piece degrades in plain words: the checks
and lookups that need it report INFO with exit 0, never a stack
trace. A project can adopt the surfaces one at a time.

A brand-new project gets the design/protocol/state half of this
layout laid down in one run: `gameright setup starter` writes
the folders' system, under the default `documentation/` container, (the shapes are specified in
[doc.md](../doc/design-documentation-system.md#the-design-documentation-system), the command
in [core.md](../core.md)) — and, create-once, the two records
above: `SETUP_NOTES.md` and the changelog scheme's local
record, `changelog/README.md`.
