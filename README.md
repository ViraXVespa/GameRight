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
complete), the changelog mechanics, and the ship group (below). Each tool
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

### The ship group: `wdb ship <graphs|hash|mips|export|postexport|notes>`

The demo's `release.py` — web export, Pages, and graphs — rebuilt as
registry commands, minus the week ritual (week-start / week-pin /
ci-archive stay with the game repos) and minus archives (they stay
with the demo repo). Everything is stdlib-only; in particular the
graphs no longer download gdhealth, py-code-visualizer, or jscpd —
the group/route data is computed from the tree itself. Commands take
`--root <tree>` and point at a game repo:

```
PYTHONPATH=src python3 -m wdbtools ship graphs --root ~/path/to/game-repo
PYTHONPATH=src python3 -m wdbtools ship hash --root ~/path/to/game-repo --out /tmp/hash
PYTHONPATH=src python3 -m wdbtools ship export --root ~/path/to/game-repo
```

- `graphs` — the published code graphs: `game.html` (the group map:
  one node per gdhealth.toml group, arrows weighted by cross-group
  dependency edges), `tools.html` (the route map from
  `design/tools-code-map.md`), and the machine-readable bundles
  behind them (`game/graph.json`, `tools.json`, `index.html`).
  Dependency edges are preload / load / extends / class_name /
  autoload references resolved stdlib-only. Output defaults to
  `<root>/_out/graphs`. A tree missing a source skips that map with
  a plain-words note; a tree with neither degrades to INFO.
- `hash` — the Pages skip hash: the same input set and digest as the
  demo's pages-hash (verified bit-identical on the demo tree), so a
  Pages cache keyed on it means the same thing it always did.
- `mips` — enable `mipmaps/generate` on texture imports under
  `assets/sprites|tiles|props|fx` (UI imports untouched); `--check`
  reports only and FAILs while any import is waiting on the flip.
- `export` — the Web export pipeline: mips flip, Godot import,
  `--export-release` (or the Web Debug preset with `--debug --out`),
  then the postexport stamp. The `.import` files the flip changed
  and the stripped godot_ai autoload line are restored afterwards,
  exactly as the demo's export-web restores them. No Godot binary,
  no presets, or no project degrades to a plain-words INFO.
- `postexport <dir>` — stamp an export: build id from the binary
  (sha256 of index.pck/.wasm/.js), cache-busted shell URLs, the
  service-worker cache renamed to the build id, the notes script
  ensured, and the streamed music copied in. Missing streamed music
  is a FAIL, not a silent ship. `--notes-only` only ensures the
  notes script (the Pages cache-reuse path).
- `notes` — copy `scripts/data/version.json` and `changelog.json`
  onto a site as loose `data/` files plus a `data/notes.js` payload.

Not ported: the graphs' file-level pages (`game-full.html`,
`tools-full.html`) and the tools health bundle, which the demo
builds with the downloaded external tools; the maps and JSON
bundles above carry the same underlying data. There is no itch.io
pipeline here — that arrives when the new game produces builds.

Validated against the frozen demo: the group assignment reproduces
the published bundle's exactly (592 of 592 files in the same group),
the hash is bit-identical, and notes publishes the demo's real
label (1.0.0, 8 entries). The published bundle's edge weights also
count gdhealth's folder/scene heuristic references, which the
stdlib scan does not compute, so cross-group totals run lower
(1,055 vs 1,384 on the local clone).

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
