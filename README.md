# WhatDwellsBelow-tools

The rebuilt tooling for What Dwells Below.

The demo's tools grew up inside the game repo (now
[WhatDwellsBelow-demo](https://github.com/ViraXVespa/WhatDwellsBelow-demo)).
This repo is their rebuild: the same jobs — looking things up, proving
changes, taking shots, shipping builds, generating docs — reorganized into
one token-efficient command surface that the game repos share.

## Status

Foundation (0.1.0) plus the first real tools: `wdb look context`, the
look group's find batch, and session summary (the look group is
complete), and in the doc group the changelog mechanics and log
pruning. Each tool
is rebuilt here and validated against the demo repo as the reference
before the game repos depend on it; the rest of the demo's tooling
still lives in the demo until its turn comes.

Run it from a checkout without installing:

```
PYTHONPATH=src python3 -m wdbtools          # list the phase groups
PYTHONPATH=src python3 -m wdbtools look about
```

or install it (`pip install -e .`) and use the `wdb` command. Tests:
`python3 -m unittest discover -s tests`.

## Commands

### `wdb look context <target> [--root <tree>]`

Assemble a bounded context packet for an area, system, or keyword — the
rebuild of the demo's slice.py packet idea as one call instead of a
multi-step ritual. It replaces assembling ~152 KB of routing docs by
hand with a packet of a few KB.

```
PYTHONPATH=src python3 -m wdbtools look context registry
PYTHONPATH=src python3 -m wdbtools look context combat --root ~/path/to/game-repo
```

`--root` is the tree to read from; it defaults to this package's own
checkout. Point it at a game repo to assemble context from that repo's
routes, codemap, and design docs. The declared sources are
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

### The look find batch: `wdb look <xref|func|route|scenes|facade|stat|scripts|changed>`

The demo's `find.py` — the read-only lookup set — rebuilt as registry
commands, each taking `--root <tree>` the way `look context` does
(default: this package's checkout). Point them at a game repo:

```
PYTHONPATH=src python3 -m wdbtools look xref crystal --path design --root ~/path/to/game-repo
PYTHONPATH=src python3 -m wdbtools look func toggle --path scripts/ui/pause_menu.gd --root ~/path/to/game-repo
PYTHONPATH=src python3 -m wdbtools look route --job ui.pause --root ~/path/to/game-repo
```

- `xref <pattern>` — text search. A few hits print directly; many hits
  print a per-file index (most hits first) and `--expand FILE` lists one
  file's hits. `--path`, `--include GLOB`, and `--regex` narrow it.
- `func <name>` — one GDScript or Python declaration and nothing around
  it; without `--path` the tree is searched and multiple declarations
  are listed for a pick. `--full` prints past the 20-line preview.
- `route` — one `design/routes.yaml` door or job card (`--door`,
  `--job door.job`, `--digest`, `--gates`); with neither, the door list.
- `scenes` — `.tscn` nodes and attached scripts from scene headers,
  never a scene-body dump. `--path`, `--max-nodes`.
- `facade <path>` — a facade script and its cluster-folder helpers
  (`<stem>/` plus loose `<stem>_*.gd`), by size.
- `stat <path>` — bytes, lines, BOM, EOL, and indent counts; a folder
  needs `--glob`.
- `scripts` — function inventory per `.gd` file (largest first);
  `--names` / `--all-names` for names only.
- `changed` — git-changed paths with sizes; `--since REV` for a commit
  range, `--history PATHS` for per-path history and which changed last,
  `--head` for the HEAD sha and log. (The demo's `--prior-week` mode is
  not carried over: the week system stays with the game repos.)

Every missing or unknown target — a name with no declaration, a door
with no card, a root that does not exist — returns a plain-words INFO
result with exit 0, never a stack trace or a hard failure.

### `wdb look summary <job>`: a job's last run, in brief

The demo's `session.py summary` — the sanctioned brief read of a job's
run log, and the last piece of the look group. Run logs keep the demo's
layout (`_logs/<job>/index.txt` plus one stamped summary file per run);
the command extracts the brief — job, when, the run index, the verdict
(the log's final RESULT line), the RESULT tally, the failure lines,
and the tail — under a hard 8 KB cap, however large the raw log is.
The full log stays on disk and is only ever read in slices.

```
PYTHONPATH=src python3 -m wdbtools look summary prove --root ~/path/to/game-repo
PYTHONPATH=src python3 -m wdbtools look summary prove --run 2 --root ~/path/to/game-repo
PYTHONPATH=src python3 -m wdbtools look summary prove --index --root ~/path/to/game-repo
```

`--run N` picks an older run (1 = newest), `--index` prints only the
run index. A job or tree with no runs degrades to a plain-words INFO
result, like the rest of the group. The rest of the demo's session.py
is not ported: `dump`/`share` are superseded Grok-session archaeology
and `py`/`scratch-server` are dropped; `clean` returns as
`wdb doc prune` (in the doc group, below). The demo summary's slice/query modes
are not carried over either — the brief read is the command.
Validated against the frozen demo: the newest prove run's summary is
~2.3 KB against its 27.7 KB log, and the 240 KB prove log from the
day before summarizes to ~3 KB.

### `wdb doc changelog <check|next|assemble>`

The repo's changelog mechanics — the same scheme as the game repos,
on this repo's own semver. Every change carries one entry file in
`changelog/unreleased/` declaring its bump (major / minor / patch)
and whether it ships; the version is derived from the latest tag plus
the pending bumps, never stamped between releases.

```
PYTHONPATH=src python3 -m wdbtools doc changelog next
PYTHONPATH=src python3 -m wdbtools doc changelog check --diff change.diff --base-ref origin/main
PYTHONPATH=src python3 -m wdbtools doc changelog assemble
```

`check` validates a change set's entry (CI runs it on PRs and as an
audit on pushes to main), `next` prints the derived next version and
whether it ships, and `assemble` builds a release: entries into
`CHANGELOG.md`, the version into the package version files, entry
files deleted. When a release PR merges, CI places the tag. The full
format and rules live in `changelog/README.md`.

### `wdb doc prune`: automatic log pruning

The demo's `session.py clean`, reborn the way the audit's redesign
asked for it: instead of a weekly `--new-week` wipe ritual, pruning is
by **total size**. The command measures a tree's whole `_logs/`, and
when it exceeds the budget (default 100 MB, `--max-mb N` to change)
it deletes the **oldest runs first** — a run is a stamped summary
plus its same-stamp companions — until the tree fits.

```
PYTHONPATH=src python3 -m wdbtools doc prune --root ~/path/to/game-repo
PYTHONPATH=src python3 -m wdbtools doc prune --root ~/path/to/game-repo --max-mb 50 --apply
```

Safety is the design centre, because this command deletes:

- **Dry-run by default.** Without `--apply` it only reports what it
  would delete (each file with its size and age). Deletion never
  happens on a plain run.
- **Nothing outside `<root>/_logs/` is ever touched.** A symlinked
  `_logs/` is refused in plain words, symlinked files are never
  candidates, and every file is re-checked against its job folder
  before it is unlinked.
- **Each job's newest run is always kept**, so `wdb look summary`
  always has something to read; legacy `summary.txt` files are kept
  too. `index.txt` is never deleted — after a prune it is rewritten
  keeping only the rows whose summary file still exists.
- A tree with no `_logs/`, or one already under budget, degrades to a
  plain-words INFO result with exit 0, like the rest of the group.

It lives in the doc group — the repo's writing group, home of the
doc-patch library — because it deletes; the look group stays purely
read-only (Vira's ruling, 2026-12-07). It still pairs with
`wdb look summary`: prune keeps each job's newest run, and summary
is how you read what remains. The write is explicit in its help
and the `--apply` flag. Validated on a copy of the
demo's real logs (prove, build-gate, gd-load-check, dupes;
1,553,945 bytes): a 1 MB budget freed 546,606 bytes across 17 old
runs, every job's newest run survived, and `wdb look summary` read
the pruned jobs back correctly.

Every other command so far is the per-group `about`
(`wdb look about`, `wdb prove about`, …), which describes its phase
group and lists the group's commands from the registry. The full,
generated list lives in `generated/catalog.md`.

## Adding a command

A command is defined **once**; every surface is generated from that
definition. To add one:

1. **Define it** in the registry. Built-ins live in
   `src/wdbtools/commands.py`; give the command a name, a phase group, a
   one-line help, its arguments (`Arg`), and a handler path
   (`"module:function"`).
2. **Write the handler.** It receives a context (`ctx.args` parsed
   arguments, `ctx.out` the contract reporter, `ctx.registry`) and
   returns `(status, result_fields)`. Write body lines through
   `ctx.out.line(...)` — the contract kit (`src/wdbtools/contract.py`)
   enforces the stdout budget, sends overflow to a log file, prints the
   `RESULT` line last, and maps the status to the exit code.
3. **Regenerate** the derived surfaces and commit them with your change:

   ```
   PYTHONPATH=src python3 -m wdbtools.generate
   ```

   This rewrites `generated/mcp_tools.json` (the MCP tool list) and
   `generated/catalog.md` (the command catalog).
   `python3 -m wdbtools.generate --check` fails if they are stale, and
   the test suite checks the same thing — a definition can never land
   without its surfaces.
4. **Test it**: handler behavior in `tests/`, in the style of the
   existing suites.

## Shape (settled)

- **One `wdb` CLI** with phase groups, instead of the demo's many separate
  entry points.
- **The MCP surface is generated** from the same command definitions as
  the CLI — one definition, two surfaces, nothing documented twice.
- **Catalogs are generated**, not hand-maintained.
- This repo **versions independently** on plain semver with its own
  changelog. The Grok Build week system stays with the game repos.
- DepthDriver is a dependency the way it would be for any Godot project;
  the DepthDriver submodule pin belongs to each game repo, not here.
- The bug-report relay is production infrastructure for shipped builds
  and stays with the game repos, not here.
- Tools that prove universal to Godot games may be extracted later as
  standalone packages (first candidates: the image library and the
  tool-contract kit). Game-specific tools stay here.

See `CONVENTIONS.md` for the working conventions.
