# WhatDwellsBelow-tools

The rebuilt tooling for What Dwells Below.

The demo's tools grew up inside the game repo (now
[WhatDwellsBelow-demo](https://github.com/ViraXVespa/WhatDwellsBelow-demo)).
This repo is their rebuild: the same jobs — looking things up, proving
changes, taking shots, shipping builds, generating docs — reorganized into
one token-efficient command surface that the game repos share.

## Status

Foundation (0.1.0) plus the first real tools: `wdb look context`, the
look group's find batch and session summary (below — the look group is
complete), the prove group's static checks and Godot-runtime gates
(below), and the changelog
mechanics. Each tool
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
is not ported: `dump`/`share` are superseded Grok-session archaeology,
and `clean`, `py`, and `scratch-server` need their own call; the demo
summary's slice/query modes are not carried over either — the brief
read is the command. Validated against the frozen demo: the newest
prove run's summary is ~2.3 KB against its 27.7 KB log, and the
240 KB prove log from the day before summarizes to ~3 KB.

### The prove static checks: `wdb prove <contracts|catalogs|script-cap|load-graph|docs-size|selftests|prove>`

The first batch of the prove group: the demo's `check.py` static checks
rebuilt as one verification surface. Each takes `--root <tree>` the
same way (default: this package's checkout) and speaks the same RESULT
grammar; a tree that legitimately lacks the thing being checked
degrades to a plain-words INFO result with exit 0, and a real violation
is FAIL with exit 1.

```
PYTHONPATH=src python3 -m wdbtools prove script-cap --root ~/path/to/game-repo
PYTHONPATH=src python3 -m wdbtools prove prove --range origin/main...HEAD --root ~/path/to/game-repo
```

- `contracts` — the CLI contract (the demo's `tool-cli`): every
  registered command's handler resolves, the CLI parser carries every
  command, MCP tool names are unique. Checks this repo's own registry,
  so it takes no `--root`.
- `catalogs` — catalog vs definitions (the demo's `tool-docs`): a
  tree's `generated/` surfaces match the registry, and every
  `wdb <group> <name>` reference in its docs names a real command.
- `script-cap` — duplicate `.gd` basenames (any casing), stray `.gd`
  files outside `scripts/` (`tools/` and `addons/` excepted), and the
  size cap (`--limit` bytes, default 10000). Vendored `addons/` code is
  a legitimate home but is not capped or dupe-scanned — it is not the
  project's code to rename.
- `load-graph` — `design/routes.yaml` vs the design docs: every doc
  routes names exists, and every design doc is routed (changelog, refs,
  and tasks folders exempt).
- `docs-size` — the doc size sweep: root, `design/`, `docs/`, and
  skill docs at or over `--limit` bytes (default 8000), largest first;
  `--all` lists everything. A listing, so its result is INFO.
- `selftests` — run a target repo's own selftests: its `tests/`
  unittest suite plus any standalone `--selftest` scripts. A missing
  optional executable or module is a SKIP, never a FAIL; a sweep that
  changes the working tree fails.
- `prove` — diff-driven verification (the demo's `prove`): read the
  change set from git (the working tree, or `--range`), select the
  checks it needs — `.gd` → script-cap, design/docs → load-graph +
  docs-size, `.py` → selftests (plus contracts/catalogs in a
  tools-shaped tree) — run them, and report one verdict. `--gates`
  adds the runtime gate below (gd-load) when scripts change.

### The prove runtime gates: `wdb prove <gd-load|import|smoke|warnscan|build>`

The prove group's second batch: the demo's `gate.py` Godot-runtime
gates on the same surface. They need a Godot binary (`--godot`,
`$GODOT_BIN`, a `godot` on PATH, or the pinned install) and a target
tree with a `project.godot`; without either they degrade to INFO,
like everything else here. Godot runs write the target's `.godot/`
import cache — that is what a gate is.

```
PYTHONPATH=src python3 -m wdbtools prove gd-load --all --root ~/path/to/game-repo
PYTHONPATH=src python3 -m wdbtools prove smoke --door hub --root ~/path/to/game-repo
PYTHONPATH=src python3 -m wdbtools prove build --root ~/path/to/game-repo
```

- `gd-load` — load scripts inside the real project, autoloads present
  (the demo's `gate.py gd-load`): changed + untracked `.gd` vs
  `--base`, or `--files`, or `--all`. A parse or compile error fails.
- `import` — headless editor import (the demo's `gate.py import`),
  then a static load of every live script; `--import` alone parses
  nothing, so the static pass is the point. `--no-static` skips it.
- `smoke` — the phase smokes as ONE command (the demo's `gate.py
  smokes` + `bot-smokes`, whose near-identical names the audit flags):
  `--mode headless` is the bot/CI behaviour, `--mode display` the PC
  one (real renderer, xvfb-run when no display is live). Phases come
  from `--phases`, or from the target's own `routes.yaml` `smokes:`
  mapping via `--door` / `--job`.
- `warnscan` — warning sweep (the demo's `gate.py warnscan`): run the
  project headless (import, plus a brief boot when it has a main
  scene), parse warnings/errors/leaks into findings, and with
  `--baseline` fail on any NEW finding; `--save-baseline` writes the
  current set. Environment artifacts never enter a baseline.
- `build` — the one batch gate (the demo's `gate.py build --batch`,
  its generic core): import + script-cap + load-graph + gd-load, one
  verdict; `--baseline` adds warnscan.

Not ported: `gate.py release` — its release drive is the demo's own
game content, not a generic gate. Still to come in the prove group:
the lint writers — and the dupes/unused hygiene checks, which the
audit slates for a later standalone godot-qa kit.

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
