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

The carried grammar's rows stand in the tree's authored source:
`design/code-map-rows.md` where the tree carries the
source/render split, else the map file itself. The rows file
may itself stand split (GR #2493): its prose and the table's
header in the file, and each system's row line in its own
fragment under `design/code-map-rows.d/`, named by the
system's slug (the name before any ` — ` gloss, lowercased,
non-alphanumeric runs collapsed to one hyphen). Every reader
composes head and fragments into the one table; a row standing
in both the head and a fragment, a fragment carrying no row or
another system's, and a system declared twice are refused in
plain words. `patch` in a fragment tree writes the changed
row's fragment alone.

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
row written by hand (into the table, or as its own fragment file
in a fragment tree), and `patch` maintains it from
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

## Routing a split

When you split `x.py` into a facade `x.py` and its pieces in
`x/`, or into the package `x/`, change that system's row in
`design/code-map.md` in the same commit: tick the folder
(`x/`) where the row ticked `x.py`. Then confirm the row's
door in `design/routes.yaml` still lists the row under
`systems:`, and that the door's job still points at the
manual page that covers it. Finish with
`gameright doc code-map check`. The `status claims` row is
the worked example: its claim modules that are still single
files are ticked as `.py`, and `statusclaims/` and
`statusclaimact/` as folders, under the status door's
`claims` job.
