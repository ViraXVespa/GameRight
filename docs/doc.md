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

These pages describe the current release. Where a page
names a version, it records when a behaviour arrived; the
behaviour stands in that version and every later one, and
a defect recorded against an older release is history about
that release, not a claim about a current install.

## The design-documentation system

The doc group is one surface of a system, and it is worth
seeing whole, because the pieces are designed to keep each
other true. A project that adopts GameRight keeps its design
knowledge in files an agent session can boot from — not in
chat history — and the tools exist to keep those files, the
code, and the release record in sync:

- **`design/`** holds the living documents: `routes.yaml`
  (the doors between design docs — and the routes buckets:
  `conflicts_with`, `boot_max` and `fetch_ban`, plus the
  `boot_budgets` byte budgets, all enforced by
  `gameright prove load-graph` when a tree declares them;
  see docs/prove.md), the design Markdown
  itself, `code-map.md` (one row per system, naming its live
  files), `tunables*.md` (the numbers layer), `tasks/`
  (one file per open task), and `roadmap.yaml` (the plan:
  milestones and the pieces of work under them). `gameright look context`
  assembles a bounded packet from exactly these surfaces, so
  a fresh session starts from the project's own docs instead
  of re-deriving them.
- **`protocol/`** holds how agents work in and around the
  repo: operating procedures, machine protocols, checklists,
  and standing working rules — the changelog mechanics, the
  worker discipline, the diagnosis playbooks. It is one
  folder of the split described below.
- **`state/`** holds where the project stands now and how
  that differs from the design of record, plus benchmark
  results and the recorded size baselines
  (`state/baseline-records/`). A state page describes the
  present; it is not a history of changes.
- **`changelog/unreleased/`** holds one entry per change,
  each declaring its bump and whether it ships; the version
  is derived, never hand-written, and a release assembles the
  entries into the record. The machinery is core's
  `gameright doc changelog`; the scheme is specified in
  [changelog/README.md](../changelog/README.md).
- **`_logs/`** holds the run evidence: one stamped summary
  per run, read back in brief by `gameright look summary`
  and kept under a size budget by `doc prune` below.

### The folders: design/, protocol/ and state/

**Version floor: the `protocol/` half of this system is
carried in GameRight 0.1.6 and later.** Adopters pinning an
older release (0.1.5 and earlier) get the `design/` half
only — those releases' docs contain no `protocol/`
prescription.

The system's core rule is a split. Three folders, strictly
separated, one kind of document each:

- **`design/`** holds the settled record — what the project
  is, how its parts are shaped, and why.
- **`protocol/`** holds agent procedures, step by step —
  operating procedures, machine protocols, working
  discipline.
- **`state/`** holds where the project stands now and where
  that differs from the design of record, plus benchmark
  results. It is not a history.

The human-readable manuals stay in **`docs/`**.

The folders are configurable. A tree declares them in the
`documentation:` block of its routes file: `container` is the
folder holding design, protocol and state, and each folder
can be renamed. The default container is `documentation/`,
which is where `gameright setup starter` lays a new tree's
folders down. A tree that declares nothing is detected: a
`documentation/` folder holding any of the three uses the
default container, and a top-level `design/` or `protocol/`
keeps the older top-level layout working unchanged. This
repo declares an empty container, so its folders stand at
the root. The paths in these manuals are written in that
top-level form.

The kinds never mix in one file: a design doc describes the
project; a protocol doc describes how agents work. Every
filing question is answered by that one test — *does this
doc describe the project, or how work on it is done?* A doc
that does both is two docs waiting to be split (see
"Moving, splitting, amending" below). The split is proven
in two projects: the WhatDwellsBelow game repo, where the
system originated — its changelog mechanics live at
`protocol/changelog-mechanics.md`, the document this repo's
own [changelog/README.md](../changelog/README.md) cites —
and DepthDriver, the first standalone adopter, whose setup
record this prescription is drawn from.

Each folder has a `README.md` index — the front door a
fresh session reads after the root file. The repo-root
`AGENTS.md` stays slim: it carries the working rules in
seed form and points at the folder indexes in one short
section — three sentences naming the folders, what each
holds, and the never-mix rule; nothing else about the
folders goes in the root file. Detail grows in the folders,
by decisions, not by drift.

`design/routes.yaml` routes the design docs; protocol docs
are reached through the protocol index, not through routes.
The indexes themselves are checked: `prove load-graph`
holds each folder index against the filesystem — every
row's Doc cell resolves to a real file, and every
non-exempt doc in the folder (the changelog, refs and tasks
buckets are exempt, as they are for routes) carries a row,
with a doc rowed twice in one table failing as a duplicate.
Stated plainly, because the prescription should not claim
more tooling than exists: beyond that agreement, the
checkers and packets today cover `design/` — `prove
load-graph` walks the design docs, and `look context`
assembles its packets from the design surfaces — so a
`protocol/` folder's contents are held true by its index
and its readers, not yet by a check. That is the
tools' current reach, named here so nobody mistakes it for
the rule: protocol docs are first-class project knowledge
either way.

### The shapes: indexes and documents

**The design index** (`design/README.md`): a plain-words
intro stating what the folder is for, a status key (below),
a short rules block that applies to every doc in the
folder, then tables — a foundation-documents table (Doc |
What it is) and per-area tables (Doc | Covers | Status). It
also carries an explicit **"What does not live here"**
section naming, by name, the neighbouring doc systems that
stay put — a legacy `docs/` tree, a decisions log, whatever
the project already has — and the promotion path a legacy
note takes into `design/` when it earns one. The index says
what does not belong as plainly as what does; a reader
should never have to guess which system a document belongs
to.

**The protocol index** (`protocol/README.md`): a short
intro naming the root `AGENTS.md` as the entry point and
this folder as where protocol detail grows, then one table
— Doc | Covers | Status — including a row for the root
`AGENTS.md` itself.

**Status runs on two axes, and they stay separate.** Every
doc has a *kind* — what the doc is: a spec, a guide, a
record, a procedure — and a *lifecycle status* — where it
stands. DepthDriver's lifecycle words are **settled**
(decided and in force), **in build** (decided, being
built), and **open** (questions still the owner's to
answer). Which folder a doc lives in is decided by what it
governs — the project, or the work — never by either axis,
and the two axes are never crammed into one word. The
lifecycle vocabulary is the adopter's to choose, matched to
its docs' lives (the game repo's design docs run on
different words than DepthDriver's), but it is a **closed
vocabulary, declared in one place**: the folder index's
status key. That discipline is learned the hard way from
the demo this system descends from, whose per-file
`Status:` headers were unvalidated free text: the
vocabulary drifted to eleven strings, synonyms and all, and
nothing checked them. Pick few words, write them in the
index, use only those. A doc's lifecycle status lives in
its folder index; a protocol doc also repeats it in its
Status line (below). `prove load-graph` enforces the words
wherever the indexes declare them: a routed design doc
whose Status header names an undeclared kind — or carries
no header — a routed protocol doc whose Status line names
an undeclared lifecycle, and an index row whose Status
cell falls outside the declared lifecycle are each a
check failure naming the file and the declared words. An
axis the indexes do not declare is not judged, and the
check says so in its output rather than passing silently.

**A protocol doc** has a fixed shape: a title, a **Status
line** under it ("settled — decided by <the owner>,
<date>"), plain-words sections, and a **Decided** record at
the end listing the dated decisions the doc rests on. Docs
state facts and rules; where a doc amends another, it says
so inside the doc and names which one governs.

**A design doc** follows its index's rules block; its
standing rule is that a design choice which is the owner's
and unmade stays an **open question in the doc** — never
filled in by assumption. The folder is the canonical home:
copies in agent workspaces are working detail, not the
record.

### Moving, splitting, amending

- **Split** when one file starts doing both jobs: a design
  doc that grows a procedure (how agents build, run, or
  check the thing) splits that part into `protocol/`; a
  protocol doc that starts settling what the project *is*
  splits that part into `design/`. Migrate the *rule*, link
  the *detail* — reference beats duplication, because
  copying everything creates two sources of truth on day
  one.
- **Move** a doc only when what it governs has genuinely
  changed sides. When anything still reads the old location,
  promote by **copy + pointer, never by move**: the new
  location becomes canonical and the old one gains a
  one-line pointer naming it so.
- **Amend** inside the docs: a doc that amends another says
  so in its own text, names which one governs where they
  disagree, and records the decision and its date (in the
  protocol doc's Decided record, where it has one).

What keeps them in sync is checks, not care: `doc changelog
check` in CI (every change carries an entry), `gameright
prove load-graph` (every design doc is routed, every route
exists, and the Status headers and index lifecycle values
use only the words the indexes declare), `gameright prove catalogs` (the docs name only real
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
                   tunables*.md, tasks/, roadmap.yaml,
                   README.md (the design index)
protocol/          the working rules: procedures, checklists,
                   standing discipline, README.md (the
                   protocol index)
changelog/         unreleased/ (one entry per change)
tools/data/        the data files the commands read
_logs/             run summaries, pruned to a budget
generated/         the catalog surfaces, generated, never
                   hand-edited
```

[game-setup.md](game-setup.md) walks through adopting the
layout from a game project's side; most of it is engine-free,
and [non-godot.md](non-godot.md) covers the portable path.
[adopting.md](adopting.md) covers adding the folders to
a project that already exists — its step 4 for the surfaces,
its full-setup tier for the split adopted wholesale — a tier
it defines for a non-Godot, Python-package project as well
as for a game (issue #132). The
system above is also a lay-down, not only a prescription:
`gameright setup starter` writes the minimal core (the two
indexes in these shapes, the routes skeleton, the first
doors, the core protocol docs) plus any opt-in modules,
generates the surfaces a generator owns through their
commands, wires the checks into CI, and proves the result
against its own checkers before reporting — and for a tree
that already has a corpus, its `--classify` worksheet is
the migration's first step ([core.md](core.md) carries the
command's reference).

## `gameright doc prune`: automatic log pruning

The demo's `session module clean`, reborn the way the audit's redesign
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

## `gameright doc drift`: the restated-fact drift guard

A fact stated in more than one place is a fact that can drift: one
document's truth becomes another's stale claim, and nothing notices
until a reader trips over the disagreement. DepthDriver guarded its
own copies with a hand-built local script, one bespoke check per
fact; the guard here is that census rebuilt as one mechanism, in
coupled form. The adopter declares the restatement classes in
`design/drift.toml`, and the check extracts every declared statement
and fails when the statements of one fact disagree — naming both
statements and their homes.

```
gameright doc drift --root ~/path/to/game-repo
gameright doc drift --root ~/path/to/game-repo --file design/drift.toml
```

Four kinds, one per shape the census found:

- **`value`** — a scalar (a version, a count, a name, a date)
  restated across documents. Each source is a file plus a regex
  whose first group is the statement, or a `count` glob whose
  statement is how many files it matches — the way a folder of
  templates owns a count the prose restates. Every statement must
  be identical; one source may be marked `owner`, and a
  disagreement names the owner's statement first.
- **`set`** — a membership restated across homes: each source
  extracts a set (a regex's first group over a file, or the files a
  glob matches, by path or by stem) and the sets must be equal. A
  member held by only some homes is named with the homes that hold
  it and the homes that do not.
- **`copy`** — two files that are one fact (a shipped file and the
  fixture the tests judge against): their bytes must be identical.
- **`links`** — relative Markdown links in the named files must
  resolve to tracked files, or folders holding tracked files — the
  set a reader on GitHub can actually land on.

A source may name a `section` (a heading line) to extract from only
that heading's section, and a class may declare
`normalize = "casefold"` when its statements are names whose case
is not part of the fact. Two rules keep the guard honest: a source
that extracts nothing **fails** rather than passing vacuously (a
home that silently stops stating the fact would otherwise unguard
it), and a class with fewer than two homes is refused at
declaration time — one statement cannot drift. A tree that declares
no classes has nothing guarded and degrades to a plain-words INFO
result with exit 0, like the rest of the group; a declaration file
that does not parse fails, never reads as a pass. The command only
reads.

## The doc write batch: `gameright doc patch`, `gameright doc task`, `gameright doc tunable`, `gameright doc new`

The rest of the doc group — the demo's `docs.py`, rebuilt. Where
`doc changelog` covers the release record, these cover the
day-to-day writing the demo routed through one entry: bounded doc
edits, shared task files, the tunables numbers layer, and the
one-command scaffold for a new design or protocol doc. All four
take `--root` like the rest of the CLI, speak the same RESULT
grammar, and preserve a file's BOM and line endings on every write.

```bash
gameright doc patch replace --file design/combat.md --old "x" --new "y" [--root <tree>] [--dry-run]
gameright doc task list [--owner <name>] [--root <tree>]
gameright doc tunable get --key CAM_PITCH [--root <tree>]
gameright doc new quests --read-when "quest structure, rewards" [--root <tree>]
```

**`doc patch`** is the sanctioned edit route: `replace` (first
occurrence, idempotent — an already-applied edit is a skip),
`ensure-line` (append, or after an `--after` anchor),
`set-read-when`, `write` (create/overwrite from `--text`,
`--text-file`, or `--b64`; `--append` to append), `replace-file`
(whole-file rewrite of an existing file, with added/removed line
counts), and `apply` (a JSON plan of those ops, validated up front
before anything is written), and `check` (the post-edit
routing check: it runs `gameright prove load-graph` and reports
its verdict). Safety is inherited from the demo's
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
one `## ` section), `done`, `compact`, `index`, `check`. The format is the
demo's — one `<id>.md` per open task, header fields (id, owner,
status, done-when, resume, needs), a generated README index between
markers — and so are the rules `check` enforces: kebab ids equal to
the file name, status in open/active/blocked,
filled done-when, needs naming open tasks only, blocked tasks naming
what they wait on. The surface is à la carte: on a tree with no
`design/tasks/` at all, `check` and the read actions (`list`,
`show`, `index`) degrade to a plain-words INFO — the surface is
not adopted there — and FAIL is reserved for a folder that exists
but breaks the format. The one demo rule not carried over is its closed
owner set (build/web/bot, that project's worker roles): an owner is
any lowercase kebab name, the project's own — or, when the tree
declares `task_owners` in `design/routes.yaml`, one of the declared
names, with `new` refusing and `check` flagging any other. The
declaration also orders the generated index: declared owners list
in declaration order, any other owner after them alphabetically —
and a tree that declares nothing gets a plain alphabetical index,
with no built-in owner order carried over from the demo (a tree
that wants build/web/bot first declares those names in that
order). `done` deletes the file (there is no archive),
unblocks its dependants, and refreshes the index; the demo's
automatic bullet into the game repo's legacy `design/changelog`
files is now an opt-in, `done --changelog <file>`. The demo's
resume/command lint (validated against that repo's routes and tool
table) is game-repo wiring and is not ported; `check` validates the
task format only. `compact` is the demo's compaction pass: it
collapses each done unit's section into one line under
`## Done units`, drops that unit's tried/failed/baseline lines,
and keeps Vira's words, decisions and open questions;
`--dry-run` prints the diff, and `slice start --unit-done` runs
the same pass.

**`doc tunable`** is the numbers layer in `design/tunables*.md`:
`get` (a row by key or alias — exact, then substring, then
token-set), `set` (one row's Live cell; exactly one match or it
refuses, naming the candidates), `add` (a row below an anchor key's
row, other cells `-`), `list` (every row, filterable by `--key`
fragment or `--system`), `range` (writes the row's range,
`--min MIN --max MAX [--step STEP]`, into the table's `Range`
column or its `Min`/`Max`/`Step` columns, and refuses when the
Live value is a number outside the range), and `diff` (the same key defined twice with
different Live values is drift and fails). Which files take part
is the tree's own declaration, by filename alone: `design/tunables.md`
is the `main` system, and every `design/tunables-<system>.md`
declares the system named by its suffix — `--system` accepts any
system the tree's files declare, and refuses one they do not,
naming the declared systems. A merged read takes `tunables.md`
first, then combat, world and economy in their shipped order,
then any other declared systems alphabetically. The demo's code side —
rewriting GDScript balance defaults, slider rows, and enemy stat
ranges, and diffing docs against code — is not ported: those formats
are the game repo's own balance system (the audit classifies them as
game-repo data formats), so they stay with the game repos, and this
command owns the doc layer every game repo shares.

Validated against the frozen demo (read paths, read-only) and a
scratch copy of its design tree (write paths).

**`doc new`** scaffolds one design or protocol doc in a single
command — the addition the surfaces above otherwise leave as a
manual three-file transaction (issue #180). Given a kebab name
and its folder (`--folder design|protocol`, default design), it
writes the doc file from the prescribed header template, adds
its entry to `design/routes.yaml` — a door with the caller's
`--read-when` trigger phrases for a design doc, a gate whose
`when` is those phrases slugified for a protocol doc — and
appends its row to the folder index (the design index's Topics
table, or the Doc | Covers | Status table in either index).
The kind in a design doc's Status header and the lifecycle in a
protocol doc's Status line and index row are judged against
the vocabularies the tree's own index status key declares —
never a shipped default set: an unknown word is refused in
plain words before anything is written, as are a name already
taken (as a file, a route, or an index row) and a folder that
is not adopted (no index: `gameright setup starter` is the way
in, and the refusal names it). An undeclared lifecycle defaults
to `open` when the tree declares it; an unsupplied `--read-when`
becomes a stated placeholder the owner replaces, in the
starter's own phrasing. The three legs are composed before any
is written, a write that fails mid-transaction reports exactly
which legs landed, and the run finishes by running
`gameright prove load-graph` over its own work.

## `gameright doc code-map <check|row|patch|sync|sweep>`

The demo's `docs.py code-map`, ported on Vira's ruling that code-map
and its load-graph tooling belong in the tools system. The target
tree's `design/code-map.md` is one table — one row per system, live
files as backtick-ticked paths, a bare basename inheriting the folder
of the last full-path tick before it, a tick ending in `/` covering
its folder's children.

A system is one part of the project with a job of its own —
the files that work together on one capability. A new file
joins the row of the system whose job it does, and earns a
new row only when it starts a job no existing row owns; a
file stands in exactly one row, which the check's DUPLICATE
finding enforces.

A game tree may instead carry its map as
`design/codemap.md` in the CM- grammar (issue #1473): one
table, `| ID | Area | Design doc | Code | Status |`, rows
keyed by a stable `CM-<area>-<name>` ID that design docs
cite in place of code paths, the Code column prose, Status
one of planned / active / retired. When that file stands
and `design/code-map.md` does not, `check` judges the CM
table in its own grammar — row shape, the ID form, the
status vocabulary, no ID twice — and a malformed row is a
named refusal, not silence; `gameright prove coverage`
reads the same table's IDs as its areas. The mutation
half (`patch`, `sync`, `sweep`) stays the carried
grammar's: a CM map is authored in its own tree.

```
gameright doc code-map check --root ~/path/to/game-repo
gameright doc code-map row --path scripts/foo/bar.gd --root ~/path/to/game-repo
gameright doc code-map patch --system Debug --add scripts/x.gd --root ~/path/to/game-repo
gameright doc code-map sync --root ~/path/to/game-repo
gameright doc code-map sweep --system Dungeon --root ~/path/to/game-repo
```

`check` diffs the tree's live code files — `.gd` and `.py` (the
tree's code roots — `scripts/`, `tools/data/` by default, or the
top-level `code_roots` list the tree declares in
`design/routes.yaml`) against the rows — a script counting as
covered only by its exact listed path or a folder tick above it —
UNMAPPED / MISSING / DUPLICATE. The rows are authored, but the
tick coverage is derived from the tree, so since issue #734 the
UNMAPPED findings in a folder a row claims, and the MISSING
findings, are regeneration notes, not failures: they are the
landing sync's input, named so the drift stays visible. The
check fails on what regeneration cannot take — a DUPLICATE
(which row owns a file is a decision); an UNMAPPED script in a
folder no row claims (since issue #1007: no sync can derive its
place, so a whole system the map does not name fails here
rather than passing as a note forever); a missing or unreadable
map; unreadable code roots. When the
roots hold no live code at all, `check` reports INFO saying so rather
than passing over an empty universe; `row` prints the one row for a script path or system name
instead of reading the whole ~21 KB map; `patch` mutates one row
that already exists (`--add` / `--remove` / `--rename old=new`,
comma-separated where the demo repeated flags; `--dry-run` writes
nothing) with the demo's tick-placement rules and its
BOM/EOL-preserving write discipline — it cannot create a row: a
system with no row yet, the first system or any new one, gets its
row written into the table by hand, and `patch` maintains it from
there; `sync` is the landing regeneration: it removes MISSING
ticks and joins each UNMAPPED file to the one row that lists
files in its folder (a rename lands as the remove and the add),
verifies its own reconciliation by re-diffing the rewritten
map, and leaves standing, named, what only a decision can
settle — a DUPLICATE's owner, a file whose folder no row claims
or two rows claim, a file whose name another row already lists
under a different path. It runs at landing — the auto-render on
push to the default branch and the watcher's reconcile act when
a merge conflicts on the map — so a PR no longer hand-carries
the map's derived diff; the authored remainder is the
`author-code-map-row` skill's province. `sweep` prints a per-system coverage checklist. Validated against the
frozen demo: check reproduces the demo tool's verdict exactly
(593 scripts, all mapped), a patch applied by both tools to scratch
copies of the demo's map is byte-identical, and sweep reproduces the
demo's results, with one deliberate divergence since issue #299:
the demo checks a folder tick with `is_file()`, so it reports the
folder missing and fails the sweep; GameRight's sweep tests a
folder tick as a folder (`is_dir()`), so a map that ticks folders
sweeps differently here — it passes when the folders exist.

The map's model is files. A row claims files for a system, and
everything the code-map commands judge is file membership: which
files exist, and which row lists them. What happens inside a file
is below the map's grain — moving a function from one listed file
to another, or changing a function's signature, changes no
membership, so the map has nothing to report on either and both
files stay mapped. Function-level change is verified by the lookup
commands instead: `gameright look func <name>` reads a function's
definition where it now lives, and `gameright look xref <name>`
finds its callers — after a move or a signature change, those two
are the verification; the map workflow alone verifies neither.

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

## `gameright doc roadmap <init|pillar|milestone|add|set|list|show|render|check|issues|sync|milestones>`

**New to roadmaps? Read [roadmaps.md](roadmaps.md) first** — the
worker guide: what a roadmap is here, which mode to choose, and
the everyday loop. This section is the flag-by-flag reference.

A project's roadmap as one file, `design/roadmap.yaml`, that is
easy to create and edit. It holds the plan — the items, their
prose, and the GitHub issues they cite — while each cited item's
state is derived live from the board at generation time. The
progress is rendered dynamically — into the README, into a full
`ROADMAP.md`, and into a live badge — instead of being maintained
by hand in prose. The shape is DepthDriver's proven bespoke
system (its spec items, its generated ROADMAP.md, its mechanical
milestone-state rule), rebuilt as a format any project can adopt.

```bash
gameright doc roadmap init [--mode pillars] [--root <tree>]
gameright doc roadmap milestone --id M1 --title "Core harness" [--root <tree>]   # milestone mode
gameright doc roadmap pillar --id P1 --title "Foundations" [--root <tree>]       # pillar mode
gameright doc roadmap add --id first-piece --title "First piece" --milestone M1 [--needs gpu] [--subgroup rendering] [--want "..."] [--issue 123] [--stretch true] [--root <tree>]
gameright doc roadmap add --id side-quest --title "Side quest" --pillar P1 [--root <tree>]   # pillar mode names the pillar
gameright doc roadmap add --id new-idea --title "New idea" [--root <tree>]   # no group flag: the holding pen
gameright doc roadmap set --id first-piece --issue 123,124 [--root <tree>]   # cite one issue or a comma-separated list
gameright doc roadmap set --id hand-kept --manual "kept by hand — no GitHub board" [--root <tree>]
gameright doc roadmap set --id hand-kept --status done [--root <tree>]   # a manual item's stored status is its state
gameright doc roadmap set --id programme --ahead "two of three batches landed; the issue closes with the last" [--root <tree>]   # state a cited item's ahead state
gameright doc roadmap render [--sync-stored] [--root <tree>]
gameright doc roadmap check [--root <tree>]
gameright doc roadmap issues [--repo owner/name] [--root <tree>]   # read-only drift read
gameright doc roadmap sync [--dry-run] [--repo owner/name] [--root <tree>]   # pull GitHub state into the source
gameright doc roadmap milestones [--dry-run] [--repo owner/name] [--root <tree>]   # adopt the groups as native GitHub milestones
```

**The first choice is the mode.** A roadmap is one shape or the
other, declared by its `mode:` line (absent means milestones):

- **`mode: milestones`** — the groups are milestones, worked
  primarily in sequence (M1, then M2, then M3) toward the final
  milestone by the end of the roadmap period. Items name theirs
  with `milestone:`. Choose it when the work is a path: each
  stage unlocking the next, a deadline at the end.
- **`mode: pillars`** — the groups are pillars, worked across
  simultaneously; completing all of them by the end of the
  period is the goal. Items name theirs with `pillar:`; there is
  no milestone layer. Choose it when the work is a front:
  parallel themes with no real sequence between them.

The shapes do not layer. The #118 shape — milestones carrying a
`pillar:` field, pillars as a layer over milestones — was
retired in model v3: such a source is refused in plain words
naming the conversion, never silently reinterpreted.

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
discipline — this repo is stdlib-only, so there is no YAML
library; anything outside the subset is a plain-words refusal
naming the line):

- **Top lines** — `mode:` as above, plus optional `start:` and
  `deadline:` dates (YYYY-MM-DD) giving the roadmap a period
  (see deadlines and pace, below).
- **The groups** — a `milestones:` or `pillars:` map of group id
  → what the group brings, as a plain `M1: title` line, or the
  nested shape (`M1:` with `title:` under it) when the group
  carries extras: `stretch: true` (the group is bonus work
  beyond the plan) and/or a display-only `by: YYYY-MM-DD` target
  date. Group extras are set through the group actions:
  `milestone --id M1 --stretch true --by 2026-02-01` (no
  `--title`, which is what makes it an update, not a create).
- **`items:`** — one item per piece of work with `id` (lowercase
  kebab), `title`, its group (`milestone:` or `pillar:`, by
  mode), `status`, and optional `needs`, `group`, `stretch`,
  `want` (long text as a folded `>-` block), `issue` (the GitHub
  issue number the item tracks — or a comma-separated list of
  numbers), `manual` (the reason an item citing no issue is
  kept by hand), and `ahead` (the stated evidence: the evidence a
  cited item's stored status rests on when it stands ahead of
  the state its issues derive). Statuses are `planned`,
  `in-progress`, `done`, `pending-verification`; an absent
  status means planned. For a cited item the stored status is
  only the offline fallback: at generation time the item
  derives `done` when every cited issue is closed,
  `in-progress` when some are closed, and `planned` when none
  is. For a `manual:` item the stored status is the declared
  state. `check` fails an item that cites no issue and is not
  marked `manual:` with a reason. A cited item carrying
  `ahead:` whose stored status stands ahead of its derived
  state — a programme mid-flight whose single issue closes
  only at the end — is the one exception to derivation: the
  stored status is honored as the item's state, the render
  and the check name the item with its stated evidence, and the
  diagnosis carries it as its own class (standing, named, not
  a defect), apart from the board-moved divergence the sync
  bridge remedies. `done` is the board's word alone: no
  stated evidence makes an item done over an open cited issue,
  and a stored status the board has caught up with derives
  as usual.
- **The holding pen** — an item with **no group** is in the
  holding pen: the landing spot for new issues and findings that
  come up along the way, before anyone decides which group they
  belong to. It renders as its own section in the README block
  and in `ROADMAP.md`, and its items count in **no** group's
  progress — the overall line counts them separately ("…and N
  in the holding pen"), and that count is the pen's *unfinished*
  items only: finished pen work is noted beside it ("…and 1 in
  the holding pen (4 done)"), never presented as outstanding.
  Assigning one is a `set --milestone` (or
  `set --pillar`) away; an empty group flag on `set` moves an
  item back.

**Group state is derived, never stored.** A group is `planned`
when it has no work items yet, `audited` when it has items and
none has started, `in-progress` when at least one piece is
started or done but not all are done, and `done` when every
piece is done — the state counts done pieces only, and
`pending-verification` (built, confirmation outstanding) never
counts as done. **Audited is the recommended — but optional —
step** between planning a group and working it: the pass that
splits the group into separate, planned, independently
tackleable work items. Nothing forces a group to pause there;
an item moving straight to `in-progress` moves its group with
it. Because the state is computed from the items at read time,
it cannot drift from them.

**Stretch work** is the bonus beyond the plan: a group or an
item marked `stretch: true` (an item is stretch when it or its
group is). While any non-stretch item is open, stretch work is
excluded from every total, percentage, summary line and the
badge; surfaces show it separately ("…and N stretch items
beyond the plan", a Stretch section in `ROADMAP.md`, a group
whose items are all stretch reading **Stretch**). When the last
non-stretch item completes, the roadmap enters its **stretch
phase**: stretch work joins the counts and the summaries say
so. In milestone mode this is the set-milestone-plus-bonus
shape — the plan is the non-stretch sequence, stretch
milestones sit beyond it; in pillar mode, stretch pillars track
side work that can be picked up opportunistically or after the
normal pillars clear.

**Deadlines and pace.** With `start:` and `deadline:` set,
`list`, `show` (with no `--id`, the roadmap summary) and
`ROADMAP.md` gain a pace read, always labelled an estimate:
expected progress by now (counted items × the elapsed fraction
of the period) against actual — **ahead / on pace / behind by
~N items** — and an estimated completion date projected from
the current burn rate. With only a `deadline:`, the read gives
days remaining, items remaining, and the rate needed to land on
time, with no verdict (there is no start to measure against);
with nothing completed yet it says "no pace yet" rather than
inventing a date. Pace counts the plan (non-stretch work)
until the stretch phase, then stretch work. It is a **fussy
estimation** by design — it counts pieces, not difficulty; an
item's weight flows through one function (default 1) so
difficulty ratings can land later without a rewrite. The pace
section of `ROADMAP.md` is a dated snapshot: it never counts
as the document being behind (everything else in the file is
read as before), and the landing regeneration refreshes it.

**Conditional subgroups.** Within a group, the open work in
`ROADMAP.md`'s what-remains list and in `list` output renders
grouped when — and only when — the group's items actually
split across more than one subgroup key. The key is an item's
`group:` when set, else its `needs:` (the CPU/GPU split is the
motivating case: `needs: none` work and `needs: gpu` work land
in different subgroups). Groups order no-hardware first, then
alphabetical. A group whose items share one key renders flat.
The README block stays at group granularity — it is a summary,
and stays one.

**Recording progress** goes through the tool, not through edits
to generated output. For a cited item, the recording act is on
GitHub — close the issue and the state follows at the next
generation. `pillar` / `milestone` and `add` append to the
source, `set` rewrites only the target item's field lines
(`--status`, `--milestone`, `--pillar`, `--issue`, `--manual`,
`--title`, `--needs`, `--subgroup`, `--stretch`, `--want`; an
empty `--needs`, `--subgroup`, `--issue`, `--manual`, or
`--want` clears the field, an empty group flag moves the item
to the holding pen, and `--stretch false` clears an item's
stretch mark). A stored `--status` matters as the offline
fallback for cited items and as the state itself for manual
items. Using the other mode's group flag refuses in plain
words. One spelling note: the item's subgroup field is written
with `--subgroup`, because `--group` is the CLI's own
phase-group selector. Edits are in place — comments and
unrelated lines survive, as do the file's BOM and line endings.

**Rendering** (`render`) regenerates every output from the
source plus the derived state: `list`, `show`, `render` and
`check` read the cited issues' live states through the `gh` CLI
(the repo is `--repo owner/name`, or inferred from the tree's
git origin) and compute each cited item's state on the spot.
Every such output names the derivation — which items' derived
states differ from the stored fallback, or that the board
agrees. When the board cannot be read whole (no `gh`, no
inferable repo, no network, or a cited issue that does not
answer), derivation degrades honestly: the surfaces fall back
to the stored statuses, the output labels itself source-state /
UNMEASURED against the board, and `check` returns INFO for the
derivation pass instead of failing an offline run or silently
passing it. The outputs themselves are: the progress block between
`<!-- roadmap:begin -->` / `<!-- roadmap:end -->` markers in the
tree's README.md — overall progress with a bar, the groups with
their derived states, the holding-pen count — a full
`ROADMAP.md` at the tree root (progress, the group table, the
pace read when the roadmap carries dates, the sequential
what-remains list with any subgroups, stretch and holding-pen
sections, and completed work grouped by group), and
`roadmap-badge.json`, a
[shields.io endpoint](https://shields.io/badges/endpoint-badge)
badge carrying the same derived counts (holding pen and
not-yet-counted stretch excluded). Embed the badge in any
README with one line:

```markdown
![roadmap](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/<owner>/<repo>/main/roadmap-badge.json)
```

The project places the markers where the progress belongs; when
they are absent, render refuses in plain words and writes
nothing. `check` validates the source (mode rules, unique kebab
ids, declared groups, known statuses, well-formed dates), fails
an item citing no issue and not marked `manual:` with a reason,
and fails when any rendered output — block, `ROADMAP.md`, or
badge — disagrees with the derived state, so a hand-edited
render — or a roadmap frozen while its issues closed — is
caught the way a stale catalog is. Every surface renders
through the one model and derivation in
`gameright.doc.roadmap` — the README block, `ROADMAP.md`, the
badge, `list`/`show`, and the MCP tool (which dispatches to the
same handler) — so they cannot disagree. A tree with no roadmap
degrades to a plain-words INFO, like the rest of the group.
This repo dogfoods it: GameRight's own `design/roadmap.yaml`,
README block, `ROADMAP.md`, and badge are maintained with these
commands.

**The GitHub tie-in.** A roadmap item and a GitHub issue can
name each other, from both sides. From the roadmap side, an
item's `issue:` field records the number of the issue it
tracks — or a comma-separated list of numbers (one item per
issue number; `add --issue` and `set --issue` write it, an
empty `set --issue ""` clears it). That citation is what makes
the item's state derivable: the board is the source of truth
and the roadmap a view of it, so generation computes the state
from the cited issues rather than trusting the stored status.
An item with no board to cite carries `manual:` with the
reason its state is kept by hand instead. From the GitHub
side, one label per group — **`milestone:<id>`** in milestone
mode, e.g. `milestone:M3`; **`pillar:<id>`** in pillar mode —
is applied to the group's issues. Creating those labels is a
human act: the tool never writes to GitHub. Reports show the
tie where a reader is working through items — the
what-remains entries in `ROADMAP.md` and `list` output carry
the linked issue as `#123` (a list as `#123, #124`) — while
the README block and the badge stay at summary granularity.

`gameright doc roadmap issues` reconciles the two sides. It is
a **read-only drift read**: through the `gh` CLI (the repo is
`--repo owner/name`, or inferred from the tree's git origin)
it reads the issues carrying group labels and the issues items
name, and reports, in plain words, every disagreement — an
issue carrying a group label no roadmap item claims, an item
naming an issue that does not carry its group's label, and the
two board-vs-fallback state disagreements: a closed issue
means its item derives done whatever the stored fallback says,
and an item stored done whose cited issue is still open
derives not-done. No drift is a PASS; nothing readable to
reconcile (no labels, no `issue:` fields) is an INFO, never a
vacuous PASS; and a missing `gh`, a failed read, or an
uninferable repo degrades to a plain-words INFO rather than a
crash.

`gameright doc roadmap sync` is the deliberate bridge back:
the one roadmap action that writes based on GitHub state on
its own initiative. It
reads the same universe as the drift read (same `gh`
discipline, same INFO degradations — a degraded sync writes
nothing) and writes only the local source, through the same
in-place edit machinery as `add`/`set`:

- **Status pull** — a linked issue that has closed moves its
  item's stored status to `done`, and each change is reported
  (for an item citing several issues, only when **all** of them
  have closed — the derivation rule). This keeps the offline
  fallback fresh; generation derives live either way. The
  reverse never happens silently: an open issue under a done
  item is reported as a conflict for a human, not flipped back.
- **Holding-pen import** — a labelled issue no item claims
  becomes a new holding-pen item (title from the issue,
  `issue:` set, status from the issue's state — a closed
  issue imports as done). Its group label is recorded in the
  report as the *suggested* assignment; sync never assigns a
  group itself — assignment stays a `set` decision.

`--dry-run` prints exactly what would change and writes
nothing; the write run prints what it changed. Sync is
idempotent: unchanged GitHub state means no changes, and it
says so. The automated loop is **tag → render**: label new
work and close finished work on GitHub, then `render` — the
state derives from the board as the surfaces refresh. `sync`
remains for the two jobs derivation does not do: importing
labelled issues into the holding pen, and pulling stored
statuses forward so offline reads start from a fresh fallback.

**The render names the divergence it creates.** The two
judges of a rendered tree read different states: a live
`check` derives from the board, while a judge that cannot
read the board — CI, where `gh` is not signed in — compares
the surfaces against the source's **stored** statuses. A
render that publishes a derived state over a disagreeing
stored status therefore used to pass locally and fail in CI
as "stale", with the cause nowhere on the render's own
output. The render lists every such item with both
states — stored and derived — and names the consequence and
the remedy, at the moment the divergence is created.
`render --sync-stored` is the remedy in the same command:
the derived statuses are written into
`design/roadmap.yaml` through the same in-place edit
machinery as `set`/`sync`, each change named on the output,
so the source both judges read stores the states the
surfaces carry. Since the regeneration-at-landing rework
(#733) the check itself no longer fails a surface for being
behind on either basis — freshness is a regeneration note,
stated on the sitting judge's own basis — and the
divergence is the one disagreement that still fails, under
`diagnose`: it is authored source data, and no regeneration
settles it. Without the flag, a render never writes a stored
status — the naming is the whole intervention, and the
divergence stays a decision for the operator. A
`--sync-stored` render whose board cannot be read brings
nothing along and says so; the source stands as stored.
