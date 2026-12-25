# GameRight without Godot — the portable path

Part of [GameRight](../README.md). Six of the toolsets are
generic: they work on any project tree, whatever the engine —
Unity, Unreal, Godot, or a custom one. This page is the setup
for that path: install only the generic toolsets and skip the
Godot packages entirely. What the generic toolsets assume about
a project is a layout of documents and data files, not an
engine; the Godot-specific surface (the shot protocol, the
runtime gates, the godot-qa checkers, web export) lives in the
two Godot toolsets and the ship group, covered by
[game-setup.md](game-setup.md) §4 and the Godot pages.

## Install

```
pip install --upgrade gameright-look gameright-prove gameright-doc \
            gameright-media gameright-img
```

`gameright-core` comes with any of them — it is the foundation
every toolset stands on — so the line above is the whole
install: a working `gameright` CLI (alias `gr`) whose surface
is exactly the generic groups. Matched versions are the
supported configuration; the distributions share one unified
version line. See [install.md](install.md) for the full and
from-checkout shapes.

Machine expectations beyond pip: **Python 3.11+** and **git**
(everything needs them). **ffmpeg/ffprobe** if you install
`gameright-media` — its clip commands shell out to them. The
image library's Python deps (numpy, OpenCV, Pillow) are
declared in `gameright-img`'s own pyproject and install with
it. Nothing on this path needs a Godot binary, a display, or
an engine install of any kind.

The platform itself is an expectation this path states
plainly: the toolsets run on **Windows, Linux and macOS**,
and Windows is a stated platform, not an afterthought —
the console script resolves by its Windows name, declared
command lines split by the Windows argv grammar, and a tree
records its platform as a declared fact its generated CI
follows (setup.md, "The platform fact", states the record
and what reads it).

## What you get

- **core** — the CLI itself, the federated registry, the
  generated CLI/MCP/catalog surfaces, the MCP server that
  serves them (`gameright doc mcp`, read-only unless
  `--write`), the changelog machinery
  (`gameright doc changelog`), and the deps gate
  (`gameright prove deps`, which judges the toolsets actually
  installed — on this path its universe is the generic toolsets'
  own deps, and Godot is never in it).
- **look** — context packets and the find batch: assemble a
  bounded packet from a tree's declared sources instead of
  dumping files into a session, find definitions and
  references, read run-log summaries back in brief.
- **prove** — the engine-free static checks: the registry
  contracts check, catalog-vs-docs checks, the routes/design
  load-graph, the doc-size sweep, a tree's own selftests, and
  the diff-driven umbrella that selects checks from a change
  set. ([prove.md](prove.md))
- **doc** — the design-documentation system: bounded doc
  edits (`doc patch`), the task-file lifecycle (`doc task`),
  the tunables numbers layer (`doc tunable`), the code-map
  table (`doc code-map`), and log pruning (`doc prune`).
  [doc.md](doc.md) presents the group as the system it is.
- **media** — ffmpeg clip edits with the compose layer, and
  placeholder SFX generation. ([media.md](media.md))
- **img** — the image commands (info, compare, key, matte,
  remap) over the imglib library. ([img.md](img.md))

## What you don't get

The Godot toolsets are the screenshot-and-gates half of the
harness, and they are genuinely Godot-shaped: `shot capture`
and `shot flow` drive a Godot project through the shot
protocol the game itself implements; the runtime gates load
and run a Godot project; the godot-qa checkers read GDScript.
On another engine, GameRight's evidence story is the generic
half — static checks, diffs, image comparison, logs — and
screenshot evidence from your own engine's tooling plugs into
the same `_logs/` discipline rather than coming from
GameRight. The ship group (Godot release exports — the web/Pages
target and the itch.io target — and its stamping) also
stays behind: it ships in the `gameright-godot` distribution
and exports Godot builds.

## What a project adopts

The generic commands work on a tree through `--root <tree>`,
and what they read is documents, not engine files:

- **`design/`** — `design/routes.yaml` (the doors `look
  route` reads and `prove load-graph` checks), the Markdown
  under `design/` (the sources `look context` assembles
  packets from, alongside the tree's README/CONVENTIONS and
  catalog), `design/code-map.md`, `design/tunables*.md`, and
  `design/tasks/`. [game-setup.md](game-setup.md) §2 describes
  the same surfaces from a game project's side; they are
  engine-free.
- **A changelog of the project's own** — one entry file per
  change in `changelog/unreleased/`, the version derived from
  the latest release plus pending bumps, CI running
  `gameright doc changelog check` per PR. The scheme is
  specified in [changelog/README.md](../changelog/README.md)
  and [game-setup.md](game-setup.md) §3 walks through adopting
  it.
- **`protocol/`** — the project's working rules (procedures,
  checklists, standing discipline), one folder of the
  prescribed layout in
  [doc.md](doc/design-documentation-system.md#the-design-documentation-system) (carried
  in GameRight 0.1.6 and later; older releases prescribe
  `design/` only). No generic
  command reads it; it is part of the layout a project adopts,
  not a surface the tools consume.
- **`_logs/`** — run logs in the layout `look summary` reads
  back and `doc prune` keeps under a size budget.

A tree that lacks a piece degrades in plain words — INFO with
exit 0, never a stack trace — so a project can adopt the
surfaces one at a time. For an existing project adopting them
incrementally, [adopting.md](adopting.md) is the step-by-step
path.

Adopting *fully* — every surface, held by the checks — has a
prescribed shape on this path too:
[adopting.md](adopting/full-setup-non-godot.md#full-setup-for-a-non-godot-python-package-project)
defines the full tier for a Python-package project — the
`code_roots` declaration standing in for any layout move
(a packaged layout is never moved to suit the checkers),
code-map completion over the declared roots' `.py` universe,
file-cap with per-type scopes, the remaining surfaces
restated per surface, and the engine-only pieces (the shot
protocol, `script-cap`, the runtime gates) named not
applicable rather than silently unmet. DepthDriver is the
project whose adoption asked the question (issue #132);
attrs, below, is the worked example that satisfies the tier.

These pages describe the current release; where a page
names a version below, it records when a behaviour arrived,
and the behaviour stands in that version and every later
one.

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
