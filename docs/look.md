# gameright-look — find and context, generic half

Part of [GameRight](../README.md). The look group is the
read-only lookup surface: find things in a tree without dumping
files into the session. This page covers the generic half —
`gameright-look` (PyPI), the engine-free commands that work on
any tree. The group's Godot third (`gameright look scenes`,
`gameright look facade`, `gameright look scripts`) ships in the
Godot toolset and is covered in [godot.md](godot.md).

## `gameright look context <target> [--root <tree>]`

Assemble a bounded context packet for an area, system, or keyword — the
rebuild of the demo's slice.py packet idea as one call instead of a
multi-step ritual. It replaces assembling ~152 KB of routing docs by
hand with a packet of a few KB.

```
gameright look context registry
gameright look context combat --root ~/path/to/game-repo
```

`--root` is the tree to read from; it defaults to the project tree
the working directory is in — the nearest ancestor carrying a
project marker (a `.git` entry, a `design/` folder, a
`project.godot` file, or a `CHANGELOG.md` beside a `changelog/`
folder) — and refuses in plain words when no tree stands over the
working directory. Point it at a game repo to assemble context from
that repo's routes, codemap, and design docs. The declared sources are
`design/routes.yaml`, `design/codemap.md` (or `design/code-map.md`),
`generated/catalog.md`, `README.md`, `CONVENTIONS.md`, and every other
Markdown file under `design/`; a source that is absent is named in the
packet header, never an error.

The packet lists, in priority order: matching commands from the live
registry, matching route entries (with their parent keys), matching
codemap rows, matching doc sections, and file names containing the
target. Per-section caps and a ~12 KB overall cap keep the packet small;
the contract budget then shows the best of it on stdout and writes the
full packet to the `_logs/look-context/` detail file named in the
truncation note. A target with no matches — or a root that does not
exist — still returns a plain-words packet explaining what was searched
and what was missing, with status INFO and exit 0.

This packet is the keyword packet. The structured packet for the
adopted door/row triage — one code-map row's door card, code-map row
and buildable queue, assembled from the declared row→door join — is
`gameright doc roadmap batch --row <system>`; see `docs/roadmaps.md`.

## The look find batch: `gameright look <xref|func|route|stat|changed>`

The demo's `find.py` — the read-only lookup set — rebuilt as registry
commands, each taking `--root <tree>` the way `look context` does
(default: the project tree the working directory is in). Point them at a game repo:

```
gameright look xref crystal --path design --root ~/path/to/game-repo
gameright look func toggle --path scripts/ui/pause_menu.gd --root ~/path/to/game-repo
gameright look route --job ui.pause --root ~/path/to/game-repo
```

- `xref <pattern>` — text search. A few hits print directly; many hits
  print a per-file index (most hits first) and `--expand FILE` lists one
  file's hits. `--path`, `--include GLOB`, and `--regex` narrow it.
  The default search folders follow the tree: a tree that declares
  `code_roots` in `design/routes.yaml` is searched under those roots,
  leading in declaration order, plus `design/` and `data/` — the
  content folders the declaration does not govern (it says where the
  code lives, not where the docs or data live). A tree that declares
  nothing gets the Godot layout's folders (`scripts/`, `scenes/`,
  `tools/`, `design/`, `data/`), exactly as before. A declaration
  that cannot be read is reported in plain words with nothing
  searched, never silently defaulted past; an explicit `--path`
  names the whole search universe on any tree.
- `func <name>` — one GDScript or Python declaration and nothing around
  it; without `--path` the tree is searched and multiple declarations
  are listed for a pick. `--full` prints past the 20-line preview.
- `route` — one `design/routes.yaml` door or job card (`--door`,
  `--job door.job`, `--digest`, `--gates`); with neither, the door list.
- `stat <path>` — bytes, lines, BOM, EOL, and indent counts; a folder
  needs `--glob`, and `--max N` caps the files listed for a folder or
  glob (default 40; any files past the cap are reported as a count).
- `changed` — git-changed paths with sizes; `--scope PREFIXES` keeps
  only the paths equal to or under the given comma- or space-separated
  prefixes (it filters a `--since` range too, and the kept scope is
  named in the output), `--since REV` for a commit range,
  `--history PATHS` for per-path history and which changed last
  (`--per-path N` sets the commits listed per path, default 5),
  `--head` for the HEAD sha and log. (The demo's `--prior-week` mode is
  not carried over: the week system stays with the game repos.)

Every missing or unknown target — a name with no declaration, a door
with no card, a root that does not exist — returns a plain-words INFO
result with exit 0, never a stack trace or a hard failure.

## `gameright look summary <job>`: a job's last run, in brief

The demo's `session module summary` — the sanctioned brief read of a job's
run log, and the last piece of the look group. Run logs keep the demo's
layout (`_logs/<job>/index.txt` plus one stamped summary file per run);
the command extracts the brief — job, when, the run index, the verdict
(the log's final RESULT line), the RESULT tally, the failure lines,
and the tail — under a hard 8 KB cap, however large the raw log is.
The full log stays on disk and is only ever read in slices.

```
gameright look summary prove --root ~/path/to/game-repo
gameright look summary prove --run 2 --root ~/path/to/game-repo
gameright look summary prove --index --root ~/path/to/game-repo
```

`--run N` picks an older run (1 = newest), `--index` prints only the
run index. A job or tree with no runs degrades to a plain-words INFO
result, like the rest of the group. The rest of the demo's session module
is not ported: `dump`/`share` are superseded Grok-session archaeology
and `py`/`scratch-server` are dropped; `clean` returns as
`gameright doc prune` (in the doc group — see [doc.md](doc.md)).
The demo summary's slice/query modes are not carried over either —
the brief read is the command.
Validated against the frozen demo: the newest prove run's summary is
~2.3 KB against its 27.7 KB log, and the 240 KB prove log from the
day before summarizes to ~3 KB.

## `gameright look output [handle]`: a stored command body, paged

Every command's stdout is bounded by the contract; what does not
fit is no longer lost. A body that exceeds the budget is stored
whole in the output store (`_logs/output-store`), and the caller
is served the body's head, its stated verdict lines — the
lines carrying the producing command's own verdict vocabulary,
the contract's PASS / FAIL / INFO statuses, never an error-word
regex — and its tail. The omission note names the handle:
`output=q17`. This command is the handle's reader:

```
gameright look output                 # the store's entries, newest first
gameright look output q17             # the first 50 lines
gameright look output q17 --start 51  # the next page
gameright look output q17 --match FAIL
```

`--start` / `--count` page the body; `--match` serves only the
lines containing the text, with their line numbers. The store is
a cache, explicitly: it lives under `_logs/`, retention prunes it
by count and by total size (oldest first), it may be deleted whole
at any time, and it is never the source of a fact — a handle whose
entry is gone degrades to a plain-words INFO, and the remedy is
re-running the command. The shape is Atlas ADE's q store, improved
on (see [credits.md](credits.md)): ADE's error-line selection is a
regex over English error words and its pruning is by wall-clock
age; this store selects on the command's own verdict vocabulary
and prunes by count and size.
