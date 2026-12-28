## Known seams

Named plainly, because a portable claim that hides its seams
isn't worth much:

- **`doc code-map check` diffs `.gd` and `.py` code.**
  The code-map table itself — rows, `row`, `patch`, `sweep`
  — is a Markdown format any project can keep, and `check`
  diffs the map against the tree's live code files under
  its code roots (`scripts/` and `tools/data/` by default,
  or the `code_roots` list declared in
  `design/routes.yaml`). The live set was `.gd` alone until
  issue #93; it now counts `.py` modules as the same kind of
  mappable unit, so a Python codebase (DepthDriver, which is
  adopting the map) gets the full UNMAPPED / MISSING /
  DUPLICATE diff. The whole diff is exact: MISSING and
  DUPLICATE resolve listings to exact paths, and UNMAPPED
  coverage does too — a live file counts as mapped only
  when a row lists its exact resolved path (bare ticks
  resolving against their folder, as everywhere in the
  format) or a folder tick stands above it, so on a
  package tree — where basenames repeat by design — an
  omitted `__init__.py` or `cli.py` is named UNMAPPED even
  while a same-named sibling listing stands (issue #147,
  closed; the exact-path fix shipped in 0.2.0 — the
  basename tolerance survives only where it belongs, in
  the `row` and `patch` lookups). Exact-path coverage is
  the check's contract, and the completion checks in
  adopting.md's non-Godot full tier are stated against
  that contract. On a tree whose code is neither, `check`
  says so (INFO) instead of passing over the empty
  universe. `code-map sweep`'s cluster detection is
  per-language by design: shapes are registered per file
  suffix — GDScript's facade helpers and Python's packages
  today (issue #106), one function and one registry entry
  per language — and a language with no registered shape
  simply gets no cluster lines. The one neighbour that
  stays Godot-shaped by design is `prove script-cap`: it
  still lives in the Godot toolset and checks Godot trees,
  and the generic surface beside it is `prove file-cap`
  (issue #101) — a size and duplicate-basename cap over
  whatever file types a tree declares in
  `design/routes.yaml` (python and gdscript at 10,000 bytes
  by default), with no Godot layout assumptions.
- **The portable claim is proven once, and the proof's
  seams are on the record.** The generic path has now been
  exercised end to end on a project that owes WDB nothing:
  **attrs** (python-attrs/attrs — the Python classes-without-
  boilerplate library, MIT-licensed, ~5,900 GitHub stars),
  adopted from the published 0.1.5 packages and these docs
  alone, issue #97. The adoption stood up the prescribed
  layout in an attrs checkout — `design/` + `protocol/`
  split, a code map over `src/` (19 of 19 modules mapped,
  check passing non-vacuously), routed design docs, task
  files, a roadmap, the changelog entry discipline running
  alongside attrs' own towncrier fragments, and a CI
  workflow from `gameright setup ci` — and every check the
  adoption names ran green: deps, code-map, task, load-graph,
  changelog (the CI way), catalogs, roadmap. The full record
  is on issue #97. The friction it found, stated plainly:
  the design index itself needs a routes door or load-graph
  fails (#162, docs now say so); `doc task`'s owner
  vocabulary was the origin project's closed set
  (`build`/`web`/`bot`) (#163, fixed: an owner is now any
  kebab name the project chooses, declared as
  `task_owners` in `design/routes.yaml` when the tree
  wants the set enforced); the roadmaps guide
  misdescribed what `roadmap init` does with the README
  markers (#164, guide corrected); and `prove file-cap`'s
  duplicate-basename rule failed normal Python packaging —
  one `__init__.py` per package, deliberate shim modules —
  with no opt-out, so the generated CI's file-cap job was red
  on the attrs tree for structural reasons under the
  published rule (#165, fixed:
  the rule now counts duplicates in a per-type scope —
  package scope for a Python type — and the attrs tree's
  file-cap run passes under its declared types; the fix
  rides 0.2.0, so published 0.1.6 still carries the
  defect).
  One boot-context measurement was taken during the proof
  (a fresh session answering five orientation questions,
  with the harness vs by hand): on this small, well-kept
  tree the harness boot cost *more*, not less — the numbers
  are recorded on #97 in the benchmark style. Portable is
  proven, and every seam the proof itself found has since
  been fixed — #162 and #164 in the docs, #163 and #165 in
  the tools.
