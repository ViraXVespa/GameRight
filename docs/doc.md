# gameright-doc — the writing commands

Part of [GameRight](../README.md). The doc group is the repo's
writing surface: bounded document edits, shared task files, the
tunables numbers layer, the code-map table, and log pruning —
`gameright-doc` (PyPI). One member of the group is not here:
`gameright doc changelog` is gameright-core's (the changelog
mechanics live in core, by the standing ruling that what
everything requires lives there) and is covered in
[core.md](core.md); the mechanics themselves are specified in
[changelog/README.md](../changelog/README.md).

## The design-documentation system

The doc group is one surface of a system, and it is worth
seeing whole, because the pieces are designed to keep each
other true. A project that adopts GameRight keeps its design
knowledge in files an agent session can boot from — not in
chat history — and the tools exist to keep those files, the
code, and the release record in sync:

- **`design/`** holds the living documents: `routes.yaml`
  (the doors between design docs), the design Markdown
  itself, `code-map.md` (one row per system, naming its live
  files), `tunables*.md` (the numbers layer), `tasks/`
  (one file per open task), and `roadmap.yaml` (the plan:
  milestones and the pieces of work under them). `gameright look context`
  assembles a bounded packet from exactly these surfaces, so
  a fresh session starts from the project's own docs instead
  of re-deriving them.
- **`changelog/unreleased/`** holds one entry per change,
  each declaring its bump and whether it ships; the version
  is derived, never hand-written, and a release assembles the
  entries into the record. The machinery is core's
  `gameright doc changelog`; the scheme is specified in
  [changelog/README.md](../changelog/README.md).
- **`_logs/`** holds the run evidence: one stamped summary
  per run, read back in brief by `gameright look summary`
  and kept under a size budget by `doc prune` below.

What keeps them in sync is checks, not care: `doc changelog
check` in CI (every change carries an entry), `gameright
prove load-graph` (every design doc is routed, every route
exists), `gameright prove catalogs` (the docs name only real
commands), `doc code-map check` (the map against the live
files), `doc task check` (the task format), and `doc roadmap
check` (the roadmap source, and that its rendered outputs are
fresh). Humans and
agents write through the same files — an agent's edit goes
through `doc patch`, with its refusal-before-write safety; a
human's goes through their editor — and the checks do not
care who wrote. The recommended layout for an agent-driven
project is the one those surfaces imply:

```
design/            routes.yaml, the design docs, code-map.md,
                   tunables*.md, tasks/, roadmap.yaml
changelog/         unreleased/ (one entry per change)
tools/data/        the data files the commands read
_logs/             run summaries, pruned to a budget
generated/         the catalog surfaces, generated, never
                   hand-edited
```

[game-setup.md](game-setup.md) walks through adopting the
layout from a game project's side; most of it is engine-free,
and [non-godot.md](non-godot.md) covers the portable path.

## `gameright doc prune`: automatic log pruning

The demo's `session.py clean`, reborn the way the audit's redesign
asked for it: instead of a weekly `--new-week` wipe ritual, pruning is
by **total size**. The command measures a tree's whole `_logs/`, and
when it exceeds the budget (default 100 MB, `--max-mb N` to change)
it deletes the **oldest runs first** — a run is a stamped summary
plus its same-stamp companions — until the tree fits.

```
gameright doc prune --root ~/path/to/game-repo
gameright doc prune --root ~/path/to/game-repo --max-mb 50 --apply
```

Safety is the design centre, because this command deletes:

- **Dry-run by default.** Without `--apply` it only reports what it
  would delete (each file with its size and age). Deletion never
  happens on a plain run.
- **Nothing outside `<root>/_logs/` is ever touched.** A symlinked
  `_logs/` is refused in plain words, symlinked files are never
  candidates, and every file is re-checked against its job folder
  before it is unlinked.
- **Each job's newest run is always kept**, so `gameright look summary`
  always has something to read; legacy `summary.txt` files are kept
  too. `index.txt` is never deleted — after a prune it is rewritten
  keeping only the rows whose summary file still exists.
- A tree with no `_logs/`, or one already under budget, degrades to a
  plain-words INFO result with exit 0, like the rest of the group.

It lives in the doc group — the repo's writing group, home of the
doc-patch library — because it deletes; the look group stays purely
read-only (Vira's ruling, 2026-12-07). It still pairs with
`gameright look summary`: prune keeps each job's newest run, and summary
is how you read what remains. The write is explicit in its help
and the `--apply` flag. Validated on a copy of the
demo's real logs (prove, build-gate, gd-load-check, dupes;
1,553,945 bytes): a 1 MB budget freed 546,606 bytes across 17 old
runs, every job's newest run survived, and `gameright look summary` read
the pruned jobs back correctly.

## The doc write batch: `gameright doc patch`, `gameright doc task`, `gameright doc tunable`

The rest of the doc group — the demo's `docs.py`, rebuilt. Where
`doc changelog` covers the release record, these three cover the
day-to-day writing the demo routed through one entry: bounded doc
edits, shared task files, and the tunables numbers layer. All three
take `--root` like the rest of the CLI, speak the same RESULT
grammar, and preserve a file's BOM and line endings on every write.

```bash
gameright doc patch replace --file design/combat.md --old "x" --new "y" [--root <tree>] [--dry-run]
gameright doc task list [--owner build|web|bot] [--root <tree>]
gameright doc tunable get --key CAM_PITCH [--root <tree>]
```

**`doc patch`** is the sanctioned edit route: `replace` (first
occurrence, idempotent — an already-applied edit is a skip),
`ensure-line` (append, or after an `--after` anchor),
`set-read-when`, `write` (create/overwrite from `--text`,
`--text-file`, or `--b64`; `--append` to append), `replace-file`
(whole-file rewrite of an existing file, with added/removed line
counts), and `apply` (a JSON plan of those ops, validated up front
before anything is written). Safety is inherited from the demo's
invariants: an edit that would leave a `.py` file uncompilable — or
push its `from __future__` import off the first statement — is
refused before writing; `.gd` text is normalized to tab indentation;
`write`/`replace-file` refuse an empty body (no blanking a file by
accident); a target escaping `--root` or pointing into `.git` is
refused; `--dry-run` validates and reports without writing. The
demo's `patch changelog` / `next-label` are not carried over — the
label system they served is superseded by `gameright doc changelog` — and
its GDScript function surgery is code editing, not doc editing.

**`doc task`** is the task-file lifecycle over a tree's
`design/tasks/`: `list`, `show`, `new`, `update` (status / needs /
one `## ` section), `done`, `index`, `check`. The format is the
demo's — one `<id>.md` per open task, header fields (id, owner,
status, done-when, resume, needs), a generated README index between
markers — and so are the rules `check` enforces: kebab ids equal to
the file name, owner in build/web/bot, status in open/active/blocked,
filled done-when, needs naming open tasks only, blocked tasks naming
what they wait on. `done` deletes the file (there is no archive),
unblocks its dependants, and refreshes the index; the demo's
automatic bullet into the game repo's legacy `design/changelog`
files is now an opt-in, `done --changelog <file>`. The demo's
resume/command lint (validated against that repo's routes and tool
table) is game-repo wiring and is not ported; `check` validates the
task format only, and `task compact` is slice tooling, left there.

**`doc tunable`** is the numbers layer in `design/tunables*.md`:
`get` (a row by key or alias — exact, then substring, then
token-set), `set` (one row's Live cell; exactly one match or it
refuses, naming the candidates), `add` (a row below an anchor key's
row, other cells `-`), `list` (every row, filterable by `--key`
fragment or `--system`), and `diff` (the same key defined twice with
different Live values is drift and fails). The demo's code side —
rewriting GDScript balance defaults, slider rows, and enemy stat
ranges, and diffing docs against code — is not ported: those formats
are the game repo's own balance system (the audit classifies them as
game-repo data formats), so they stay with the game repos, and this
command owns the doc layer every game repo shares.

Validated against the frozen demo (read paths, read-only) and a
scratch copy of its design tree (write paths).

## `gameright doc code-map <check|row|patch|sweep>`

The demo's `docs.py code-map`, ported on Vira's ruling that code-map
and its load-graph tooling belong in the tools system. The target
tree's `design/code-map.md` is one table — one row per system, live
files as backtick-ticked paths, a bare basename inheriting the folder
of the last full-path tick before it, a tick ending in `/` covering
its folder's children.

```
gameright doc code-map check --root ~/path/to/game-repo
gameright doc code-map row --path scripts/foo/bar.gd --root ~/path/to/game-repo
gameright doc code-map patch --system Debug --add scripts/x.gd --root ~/path/to/game-repo
gameright doc code-map sweep --system Dungeon --root ~/path/to/game-repo
```

`check` diffs the tree's live code files — `.gd` and `.py` (the
tree's code roots — `scripts/`, `tools/data/` by default, or the
top-level `code_roots` list the tree declares in
`design/routes.yaml`) against the rows —
UNMAPPED / MISSING / DUPLICATE, with the fix named for each; when the
roots hold no live code at all, `check` reports INFO saying so rather
than passing over an empty universe; `row` prints the one row for a script path or system name
instead of reading the whole ~21 KB map; `patch` mutates one row
(`--add` / `--remove` / `--rename old=new`, comma-separated where the
demo repeated flags; `--dry-run` writes nothing) with the demo's
tick-placement rules and its BOM/EOL-preserving write discipline;
`sweep` prints a per-system coverage checklist. Validated against the
frozen demo: check reproduces the demo tool's verdict exactly
(593 scripts, all mapped), a patch applied by both tools to scratch
copies of the demo's map is byte-identical, and sweep reproduces the
demo's results including its folder-tick wart (a folder tick is
checked with `is_file()`, so it reports missing — kept deliberately,
not silently fixed).

Sweep's cluster lines — the files that belong with a listed file —
are per-language by design. `CLUSTER_SHAPES` in
`gameright.doc.codemap` maps a file suffix to one shape function
with the contract *(root, listed path) → cluster-member paths*;
`sweep` consults the registry and holds no per-language conditionals
of its own. Two shapes are registered: GDScript (the sibling
`<stem>/` folder's `*.gd` helpers — the facade shape) and Python
(the package is the cluster unit: a listed `__init__.py` anchor
clusters its package's direct modules and its direct subpackages'
anchors; a listed module with a same-stem package directory
clusters that package's direct modules). Cluster lines never affect
the sweep's verdict. **Adding a cluster shape** for a new language
is one shape function, one registry entry, and tests; a suffix with
no registered shape simply gets no cluster lines.

## `gameright doc roadmap <init|pillar|milestone|add|set|list|show|render|check|issues>`

A project's roadmap as a single source of truth: one file,
`design/roadmap.yaml`, that is easy to create and edit, with the
progress rendered from it dynamically — into the README, into a
full `ROADMAP.md`, and into a live badge — instead of being
maintained by hand in prose. The shape is DepthDriver's proven
bespoke system (its spec items, its generated ROADMAP.md, its
mechanical milestone-state rule), rebuilt as a format any project
can adopt.

```bash
gameright doc roadmap init [--root <tree>]
gameright doc roadmap pillar --id P1 --title "Foundations" [--root <tree>]
gameright doc roadmap milestone --id M1 --title "Core harness" [--pillar P1] [--root <tree>]
gameright doc roadmap add --id first-piece --title "First piece" --milestone M1 [--needs gpu] [--subgroup rendering] [--want "..."] [--issue 123] [--root <tree>]
gameright doc roadmap add --id new-idea --title "New idea" [--root <tree>]   # no --milestone: the holding pen
gameright doc roadmap set --id first-piece --status done [--root <tree>]
gameright doc roadmap render [--root <tree>]
gameright doc roadmap check [--root <tree>]
gameright doc roadmap issues [--repo owner/name] [--root <tree>]   # read-only drift read
```

**Which tree `--root` defaults to.** Like every tree command in
the CLI, the default root is the project tree the working
directory stands in: the nearest ancestor of the current
directory (itself included) carrying a project marker — a `.git`
entry, a `design/` folder, a `project.godot` file, or the
changelog layout (`CHANGELOG.md` beside a `changelog/` folder).
Run a
roadmap command from anywhere inside your tree, root or nested
subdirectory, and no `--root` is needed, pip-installed or not.
Outside any project tree the command refuses in plain words,
naming the markers it looked for, rather than guessing a root —
an invented root once made these commands read (and `init`
write) a venv's `site-packages` as if it were a project
(issue #137). `--root` always wins when given; the workflows
`gameright setup ci` generates pass `--root .` so CI never
depends on where it happens to stand.

**The format** is a strict block-style subset (the routes.yaml
discipline — this repo is stdlib-only, so there is no YAML library;
anything outside the subset is a plain-words refusal naming the
line). The model is a hierarchy with a holding pen beside it:

- **`pillars:`** (optional) — the top layer: a map of pillar id →
  what the pillar is. A milestone joins a pillar by taking the
  nested shape (`M1:` with `title:` and `pillar:` fields under it)
  instead of the plain `M1: title` line. A roadmap with no pillars
  renders exactly as one without the layer — pillars are an
  organizing layer, not a tax on small roadmaps.
- **`milestones:`** — a map of milestone id → what the milestone
  brings, as above.
- **`items:`** — one item per piece of work with `id` (lowercase
  kebab), `title`, `milestone`, `status`, and optional `needs`,
  `group`, `want` (long text as a folded `>-` block), and `issue`
  (the GitHub issue number the item tracks — see the tie-in
  below). Statuses
  are `planned`, `in-progress`, `done`, `pending-verification`; an
  absent status means planned.
- **The holding pen** — an item with **no `milestone:`** is in the
  holding pen: the landing spot for new issues and findings that
  come up along the way, before anyone decides which milestone
  they belong to. It renders as its own section in the README block
  and in `ROADMAP.md`, after the pillars, and its items count in
  **no** milestone's progress — the overall line counts them
  separately ("…and N in the holding pen"). Assigning one is a
  `set --milestone` away; `set --milestone ""` moves an item back.

**Milestone state is derived, never stored.** A milestone is
`planned` when it has no work items yet, `audited` when it has
items and none has started, `in-progress` when at least one piece
is started or done but not all are done, and `done` when every
piece is done — the state counts done pieces only, and
`pending-verification` (built, confirmation outstanding) never
counts as done. **Audited is the recommended — but optional —
step** between planning a milestone and working it: the pass that
splits the milestone into separate, planned, independently
tackleable work items. Nothing forces a milestone to pause there;
an item moving straight to `in-progress` moves its milestone with
it. Because the state is computed from the items at read time, it
cannot drift from them.

**Conditional subgroups.** Within a milestone, the open work in
`ROADMAP.md`'s what-remains list and in `list` output renders
grouped when — and only when — the milestone's items actually
split across more than one subgroup key. The key is an item's
`group:` when set, else its `needs:` (the CPU/GPU split is the
motivating case: `needs: none` work and `needs: gpu` work land in
different subgroups). Groups order no-hardware first, then
alphabetical. A milestone whose items share one key renders flat.
The README block stays at milestone granularity — it is a summary,
and stays one.

**Recording progress** goes through the tool, not through edits to
generated output: `pillar`, `milestone`, and `add` append to the
source, `set` rewrites only the target item's field lines
(`--status`, `--milestone`, `--issue`, `--title`, `--needs`,
`--subgroup`, `--want`; an empty `--needs`, `--subgroup`,
`--issue`, or `--want` clears the field, and an empty
`--milestone` moves the item to the holding
pen). `milestone --pillar` on an existing milestone moves it
between pillars (an empty `--pillar` clears it). One spelling
note: the item's subgroup field is written with `--subgroup`,
because `--group` is the CLI's own phase-group selector. Edits
are in place — comments and unrelated lines survive, as do the
file's BOM and line endings.

**Rendering** (`render`) regenerates every output from the source
alone: the progress block between `<!-- roadmap:begin -->` /
`<!-- roadmap:end -->` markers in the tree's README.md — overall
progress with a bar, milestones grouped under their pillars, the
holding-pen count — a full `ROADMAP.md` at the tree root
(progress, milestone table, the sequential what-remains list with
any subgroups, the holding pen, and completed work grouped by
milestone), and `roadmap-badge.json`, a
[shields.io endpoint](https://shields.io/badges/endpoint-badge)
badge carrying the same derived counts (holding pen excluded).
Embed the badge in any README with one line:

```markdown
![roadmap](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/<owner>/<repo>/main/roadmap-badge.json)
```

The project places the markers where the progress belongs; when
they are absent, render refuses in plain words and writes nothing.
`check` validates the source (unique kebab ids, declared
milestones and pillars, known statuses) and fails when any
rendered output — block, `ROADMAP.md`, or badge — has drifted
from it, so a hand-edited render is caught the way a stale catalog
is. Every surface renders through the one model and derivation in
`gameright.doc.roadmap` — the README block, `ROADMAP.md`, the
badge, `list`/`show`, and the MCP tool (which dispatches to the
same handler) — so they cannot disagree. A tree with no roadmap
degrades to a plain-words INFO, like the rest of the group. This
repo dogfoods it: GameRight's own `design/roadmap.yaml`, README
block, `ROADMAP.md`, and badge are maintained with these commands.

**The GitHub tie-in.** A roadmap item and a GitHub issue can name
each other, from both sides. From the roadmap side, an item's
`issue:` field records the number of the issue it tracks (one
item per issue; `add --issue` and `set --issue` write it, an
empty `set --issue ""` clears it). From the GitHub side, one
label per milestone — **`milestone:<id>`**, e.g. `milestone:M3` —
is applied to the milestone's issues. Creating those labels is a
human act: the tool never writes to GitHub. Reports show the tie
where a reader is working through items — the what-remains
entries in `ROADMAP.md` and `list` output carry the linked issue
as `#123` — while the README block and the badge stay at summary
granularity.

`gameright doc roadmap issues` reconciles the two sides. It is a
**read-only drift read**: through the `gh` CLI (the repo is
`--repo owner/name`, or inferred from the tree's git origin) it
reads the issues carrying milestone labels and the issues items
name, and reports, in plain words, every disagreement — an issue
carrying a milestone label no roadmap item claims, an item naming
an issue that does not carry its milestone's label, a closed
issue whose item is not done, and an open issue whose item is
done. No drift is a PASS; nothing readable to reconcile (no
labels, no `issue:` fields) is an INFO, never a vacuous PASS;
and a missing `gh`, a failed read, or an uninferable repo degrades
to a plain-words INFO rather than a crash.
