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
