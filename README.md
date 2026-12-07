# GameRight

An organic, need-driven collection of tools for agentic game
development.

Every tool here exists because a real need arose while building a
game with AI agents doing much of the work: looking things up without
flooding a session's context, proving a change did what it claims,
taking screenshots as evidence, shipping a build, keeping docs and
changelogs honest. Nothing was designed up front as a suite — the
collection grew tool by tool as the needs appeared, and it is
expected to keep expanding the same way. A new tool earns its place
by being needed, not by completing a taxonomy.

The collection is organized so people can pick and choose which
toolsets they take: the direction (see "Direction" below) is a set of
subpackages split into **generic** tooling — useful to any project —
and **Godot-specific** tooling, installable one toolset at a time or
all together.

## Where it came from

This repo began as WhatDwellsBelow-tools, the rebuilt tooling for the
game What Dwells Below. The game's demo grew its tools inside its own
repo (now
[WhatDwellsBelow-demo](https://github.com/ViraXVespa/WhatDwellsBelow-demo));
this repo rebuilt them — the same jobs: looking things up, proving
changes, taking shots, shipping builds, generating docs — as one
token-efficient command surface, each tool validated against the
frozen demo as the reference implementation. On 2026-12-07 the repo
was renamed to GameRight (the old name redirects here) and its
version line restarted at 0.1.0 — one unified line for the repo and
its packages alike — as the first step of the reorganization
described under "Direction".

## Status

The rebuild is complete: all eight command groups have landed —
look, prove, shot, ship, doc, media, lint, and img — behind the one
`wdb` CLI, alongside two standalone packages under `packages/`:
`imglib`, the shared image library (importable on its own, with its
own tests including the golden keying regression), and `godot-qa`,
the GDScript hygiene checkers. The current release is **0.1.0**, the
GameRight restart (see `CHANGELOG.md`); the sections below the new
0.1.0 in the changelog are the former lineage's record, kept as
history.

## Direction — pick-and-choose subpackages

The reorganization now underway splits this repo into subpackages
under `packages/`, so a user takes only the toolsets they need:

- **`gameright-core`** — the shared machinery every toolset stands
  on: the define-once registry, the contract kit, the CLI/MCP/catalog
  generation, and the changelog mechanics. The CLI aggregates
  whichever toolsets are installed, so the surface is exactly what
  you took.
- **Generic toolsets** — `gameright-look` (the generic find/context
  commands), `gameright-doc`, `gameright-prove` (the generic checks),
  `gameright-media`, and `gameright-img` (the image surface over
  `imglib`, which stays associated with the img utilities).
- **Godot-specific toolsets** — `gameright-godot` (the Godot gates,
  the lint writers, the Godot half of look), `gameright-godot-shot`
  (the shot protocol), and `gameright-godot-ship`, alongside the
  existing `godot-qa` package.
- A **`gameright` metapackage** installs everything at once.

That is the target, not the current layout. The first extraction
has landed: `packages/gameright-core` now holds the registry, the
contract kit, generation, the CLI framework, the deps machinery,
and the changelog mechanics, and `src/wdbtools` (still exposing the
`wdb` CLI) builds on it — alongside `packages/imglib` and
`packages/godot-qa`, all versioned together on the unified 0.1.0
line. The remaining toolset splits and the CLI's rename to
`gameright` (with a `gr` alias) land in the reorganization's later
steps; nothing about the current commands changes in this step.

Run it from a checkout without installing:

```
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools          # list the phase groups
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools look about
```

or install it (`pip install ./packages/gameright-core`, then
`pip install -e .`) and use the `wdb` command. Tests:
`python3 -m unittest discover -s tests` plus each package's own
suite under `packages/*/tests`.

## Setup — external deps are required, not optional

The tools shell out to external programs, and those programs are part
of the setup, on the same footing as checking out the repo: without
them you get silent test skips and confusing failures instead of
working tools. They are declared once, in [`deps.toml`](deps.toml) —
what each one is, which commands need it, how it is found, and how to
get it. The required ones today:

- **Python 3.11+** and **git** — the CLI itself, `look changed`, and
  the changelog checks.
- **ffmpeg** and **ffprobe** — `wdb media clip`; the media tests skip
  without them.
- **Godot 4** — the prove gates, `shot capture`/`flow`, and
  `ship export`. Found via `--godot`, `$GODOT_BIN`, PATH, or a pinned
  install under `~/.local/share/godot/`.
- **Tesseract OCR** — `wdb shot ocr` reads shot text with it and
  rates the read; a missing Tesseract fails the command in plain
  words, never a silent skip.

Optional deps (only the named commands degrade): **xvfb-run** for
display-mode runs on headless Linux, **fc-match** (fontconfig) for
caption font lookup, **Pillow** for `media clip mark`, and a desktop
**viewer** (xdg-open / open) for `shot show`.

Setup is finished when the check says so:

```
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools prove deps
```

It prints one line per declared dep — found (with version and where)
or MISSING with how to get it — and **fails** while any required dep
is absent. Run it after installing, and run it first when a tool
misbehaves on a new machine. CI installs the declared deps it can
(ffmpeg, xvfb, fontconfig, tesseract-ocr, Pillow) before running the test suite, so
dep-backed tests actually run there instead of skipping. CI also
installs the imglib package from `packages/imglib` — its deps
(numpy, OpenCV, Pillow) stay declared in the package's own
pyproject, per the deps.toml boundary — and runs the package's own
suite, so the OpenCV-backed tests run in CI too.

## Commands

### `wdb look context <target> [--root <tree>]`

Assemble a bounded context packet for an area, system, or keyword — the
rebuild of the demo's slice.py packet idea as one call instead of a
multi-step ritual. It replaces assembling ~152 KB of routing docs by
hand with a packet of a few KB.

```
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools look context registry
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools look context combat --root ~/path/to/game-repo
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
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools look xref crystal --path design --root ~/path/to/game-repo
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools look func toggle --path scripts/ui/pause_menu.gd --root ~/path/to/game-repo
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools look route --job ui.pause --root ~/path/to/game-repo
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
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools look summary prove --root ~/path/to/game-repo
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools look summary prove --run 2 --root ~/path/to/game-repo
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools look summary prove --index --root ~/path/to/game-repo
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

### The ship group: `wdb ship <hash|mips|export|postexport|notes>`

The demo's `release.py` — web export and Pages — rebuilt as
registry commands, minus the week ritual (week-start / week-pin /
ci-archive stay with the game repos) and minus archives (they stay
with the demo repo). Everything is stdlib-only. Commands take
`--root <tree>` and point at a game repo:

```
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools ship hash --root ~/path/to/game-repo --out /tmp/hash
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools ship export --root ~/path/to/game-repo
```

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

Not ported: the published code graphs (`game.html` / `tools.html`
and their data bundles). Code graphs are game-specific, not
portable tooling (Vira's ruling, 2026-12-07): each game repo owns
its own graph generation — the frozen demo keeps its existing
pipeline, and the new game will build its own when it needs one.
That ruling also settles the graphs' file-level pages
(`game-full.html`, `tools-full.html`) and the tools health bundle:
game-side concerns, not a future batch of this repo. There is no
itch.io pipeline here — that arrives when the new game produces
builds.

Validated against the frozen demo: the hash is bit-identical, and
notes publishes the demo's real label (1.0.0, 8 entries).

### The shot group: `wdb shot <capture|flow|flows|diff|crop|zoom|inspect|gaps|bake-check|ocr|textsize|movie|fullmap|review|show|tutorial>`

The demo's shots.py and bake.py check, rebuilt as the evidence
surface. `capture` and `flow` drive a game through the demo's shot
protocol — the tool launches Godot with `--wdb-shot-*` user args and
the game's own shot driver poses the camera, runs flow steps, and
writes the PNGs — so any Godot project implementing the protocol can
be shot. Runs land in a demo-layout run log (`_logs/shots/` by
default), readable with `wdb look summary shots`; a fresh tree gets a
Godot import pass first, and a pixel run with no display is wrapped
in xvfb-run when one is available. `flows` surveys a tree's flows
without taking pictures. `diff`, `crop`, and `inspect` are pure
stdlib image work (the codec is `pngimg.py` — no Pillow): before/after
pixel diffs with masks and a ratio limit, region crops enlarged, and
named facts (describe / blank / contrast; a blank image fails).
`gaps` reports UI states with no shot flow and flow problems from a
tree's `tools/data/shot-flows/states.json`; it also checks each
flow's publish manifest (frames present, sha256 current, never under
assets/) and, with `--changed <ref>`, lists states that are new
since that git ref. `bake-check` verifies a
game repo's committed bake PNGs against the stamps in its light
sources — the check the game crashes without, done in words first.

Batch 2 completes the group. `zoom` enlarges regions of a shot from
its kept full-size original (`full/<name>`), several regions as one
labeled montage. `ocr` reads a PNG or one box in it with the local
Tesseract and rates the read ok/weak/fail from confidence, x-height
(in a 1080 frame), WCAG contrast, and an optional expected-text
match — all measured in pure Python on the stdlib codec. `textsize`
reports on-screen text sizes per screen and viewport in CSS px from
`tools/data/text-size.json`, with a `--gate` mode for CI. `movie`
records a catalog movie (`tools/data/movies.json`: a scenario's
setup plus an input timeline) through Godot's movie maker and cuts
it between its marks with ffmpeg (`media_clip.encode_seq`).
`fullmap` runs the game's sweep op and stitches the tiles into one
map PNG, scoring the seams. `review` stages PNGs with a job file in
a scratch folder and runs an external reviewer program over them —
its report's VERDICT line is the result, and with no reviewer
configured it fails in plain words rather than inventing one.
`show` composes picture sheets into `_logs/prove-view/<ask>/` and
opens the first. `tutorial` checks the How-to-Play manifest
(`tools/data/tutorial_shots.json`) and, with `--run`, captures and
stages every topic's frame.

```
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools shot capture --scene camp --root ~/path/to/game-repo
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools shot flow camp-inventory --no-pixels --root ~/path/to/game-repo
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools shot diff before.png after.png --max-ratio 0.02
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools shot bake-check --root ~/path/to/game-repo
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools shot ocr frame.png --box 748,220,1224,94 --expect "WHAT DWELLS BELOW"
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools shot textsize --from-dir _logs/textsize/run --gate --root ~/path/to/game-repo
```

Not ported, by name and by the game-specific rulings: the bake
inputs/leak/roof/soles analyses (they read the demo game's own hub
bake data — its footprints file, layout spec, and actor scenes; the
stamp check above is the reusable pattern), the perf visuals (the
perf group's own batch: a real renderer and the game's own walks),
and movie's `--refs` two-ref comparison (it stands on the media
compose layer, a separate unported batch, and injects the target
game's own debug shot tooling into ref worktrees by path).
Validated against the frozen demo: a camp capture at 1920x1080
(2.07 MB, band good), a smoke flow's asserts passing headless, the
hub bake stamp matching, gaps clean over 32 states and 49 flows —
and one true positive: the demo's ground_wear bake does not match
its stamp (the reference implementation under Pillow computes the
same hash), so bake-check correctly reports it stale. Batch 2 adds:
gaps still clean with the publish checks on, the tutorial manifest
checking clean (10 topics), the movie catalog listing and composing
(10 movies), textsize re-reading the demo's own run (66 screens,
nothing under floor, gate green), and a two-region zoom montage
from a kept 1920x1080 original.

### The prove static checks: `wdb prove <contracts|catalogs|script-cap|load-graph|docs-size|selftests|prove>`

The first batch of the prove group: the demo's `check.py` static checks
rebuilt as one verification surface. Each takes `--root <tree>` the
same way (default: this package's checkout) and speaks the same RESULT
grammar; a tree that legitimately lacks the thing being checked
degrades to a plain-words INFO result with exit 0, and a real violation
is FAIL with exit 1.

```
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools prove script-cap --root ~/path/to/game-repo
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools prove prove --range origin/main...HEAD --root ~/path/to/game-repo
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
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools prove gd-load --all --root ~/path/to/game-repo
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools prove smoke --door hub --root ~/path/to/game-repo
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools prove build --root ~/path/to/game-repo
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
game content, not a generic gate. Still to come: the dupes/unused
hygiene checks, which the audit slates for a later standalone
godot-qa kit. (The lint writers have landed — the next section.)

### The lint group: `wdb lint <split|move|requal|blanks>`

The demo's `lint.py` writer commands — the code-hygiene tools that
restructure GDScript — rebuilt as registry commands. They fit no
phase group (prove verifies and never mutates; doc writes documents,
not code), so, following the media precedent, they have a group of
their own. The demo's read-only lint reports (dupes, unused,
hostify) are not here: they are slated for the later godot-qa kit.

```
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools lint split scripts/graphics/light_stamp.gd --plan plan.json --root ~/path/to/game-repo
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools lint move --stem gear_board --from-dir scripts/ui --to-dir scripts/ui/gear_board --root ~/path/to/game-repo
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools lint requal scripts/x.gd --check --root ~/path/to/game-repo
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools lint blanks --root ~/path/to/game-repo
```

`--root` is the tree to work in; for `split` and `requal` it defaults
to the target file's project (found by walking up to project.godot).

- `split <file> [--plan plan.json]` — split a script into a facade
  plus helpers in its cluster folder (`<stem>/`, trimmed names): the
  plan maps helper key -> the funcs/consts/vars to move. Instance
  funcs move too, rewritten host-first (`host.` for facade members
  and Node builtins); the facade keeps one-line delegates for public
  and externally-called funcs. Without `--plan`, the file's items
  are listed with sizes and outside callers.
- `move` — move or rename a facade cluster (`--stem/--from-dir/
  --to-dir`, `--files`, `--plan`, or `--map` for exact renames) with
  `git mv` and rewrite every reference in one pass (exact `res://`
  and bare paths, plus bare old basenames for renames). `.uid`
  sidecars follow; `--wrapper` leaves a one-line wrapper at each old
  path; the run report lands in the tree's `_logs/move-cluster/`,
  readable by `wdb look summary move-cluster`.
- `requal <file>` — qualify names that moved to helper modules:
  bare uses become `Mod.name` (code only; comment/string matches are
  listed, `--all` rewrites them too; `--sym NAME=Mod` skips the auto
  lookup). `--check` also reports BAD-CALLER rows — callers of names
  the file defined at git HEAD and no longer defines.
- `blanks [--path P ...] [--ext md,py,gd]` — collapse consecutive
  blank lines to one. BOM and line endings are kept; blank runs
  inside triple-quoted strings and markdown fences are content and
  kept; changelogs and history files are skipped.

Safety, at the doc-patch bar and above: every refusal happens
before a byte is written (a bad plan, a destination that exists, a
move whose references would dangle — the residual scan runs on the
in-memory post-move tree, where the demo could only report after
moving). Writes are staged with rollback: if a write fails midway,
or a split's result fails the post-write `gd-load` compile check,
the originals are restored. `--dry-run` runs the full check
pipeline and writes nothing; no-op runs report `changed=0`.

### The media group: `wdb media clip` and `wdb media sfx`

The two halves of the demo's `media.py` that stay in the tools repo
(audit decision 13; the generative half is DepthDriver's). They fit
none of the five phase groups — clip edits are not evidence
production, sfx is not docs or shipping — so they form a small
`media` group of their own, registered the same way as everything
else.

`wdb media clip OP IN...` is the demo's ffmpeg wrapper: `info`,
`trim`, `join` (any xfade transition), `caption` (one caption or
timed `--cue`s), `sbs`, `export` (X / GIF / portrait, with the X
limits checked), `crop`, `zoom`, `fit`, `wipe`, `pip`, and `mark`.
Inputs are paths as given; `--root` places the default output folder
(`<root>/_logs/clip/`) and the `tools/data/movies.json` that named
`--box` regions read.

The compose layer sits on top of those primitives, in three modules
mirroring the demo's own layering (`media_promo` for the promo
styling, `media_track` for subject tracking and segment joins,
`media_compose` for the recipes): `punch` (ease into a `--box`, hold,
ease back out), `callout` (a box or `--shape ring` outline plus a
promo chip label, optional `--leader` line, over `--start`/`--end`),
`montage` (clips joined with `--fade`, chip titles from `--labels`,
an optional `--end-card "TITLE|SUBLINE"`), `ba` (the before/after
recipe: it finds what changed, zooms in and slider-wipes a small or
subtle change, and goes side by side for a big one; `--layout`
forces a choice), and `spec` (a JSON edit list — punch / callout /
caption / hold / lower-third / ba / export steps, or a montage with
per-segment titles, trims, joins and callouts — run in order, paths
relative to the spec file). `wipe --style promo` (and `ba --style
promo`) is the promo comparison: chip labels with `--subs`, an eased
grip divider, one sweep, and a `.comparison.json` recipe sidecar
next to the output. The portrait fills `--fill track|focus|box` on
`fit`, `export`, `montage` and spec exports crop to the tracked or
callout region per segment before any chips are drawn. The demo's
`encode_seq` is not here — it belongs to the shot group's movie
port.

```
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools media clip info clip.mp4
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools media clip trim clip.mp4 --start 1.5 --end 6 --out short.mp4
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools media clip sbs before.mp4 after.mp4 --out compare.mp4
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools media clip ba before.mp4 after.mp4 --out ba.mp4
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools media clip spec edit.json --out promo.mp4
```

`wdb media sfx` renders placeholder SFX wavs from a cue spec
(`tools/data/sfx-cues.json` in the target tree: sine/noise/mix/cat
synth graphs), byte-identical to the demo's output — the rendering
formulas are pinned by sha256 goldens in the tests, and `--check`
against the frozen demo passes all 21 of its cues. `--list`,
`--only`, `--prefix`, and `--dry-run` work the way the demo's did.

```
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools media sfx --root ~/path/to/game-repo
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools media sfx --check --root ~/path/to/game-repo
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools media sfx --list --prefix p9_ --root ~/path/to/game-repo
```

### The img group: `wdb img <key|remap|matte|compare|info>`

The thin command surface over the extracted `packages/imglib`
package — the piece PR #8 deliberately left as a separate decision,
taken when the remaining tools work was completed (2026-12-07). Like
`media`, it fits no phase group (keying a sprite plate is neither
evidence production nor docs nor shipping), so it is a small group of
its own. The library does the work; the commands parse, call, and
report:

- `key SRC [--out PNG] [--band N]` — key one chroma plate to alpha
  with the staged keyer (`imglib.matte`), the one the demo's sprite
  pipeline keyed with. A picture with no plate on its border is
  written unchanged, as INFO.
- `remap SRC [--out PNG] [--wand N] [--tol N] [--edge N] [--mask PNG]`
  — repaint a generated plate to exact #FF00FF
  (`imglib.key.remap_plate`, the demo's `media.py plate-remap`).
- `matte PNG` — inspect a keyed picture: describe facts plus the
  plate-bleed halo check; leftover bleed is a FAIL.
- `compare BEFORE AFTER [--tol N] [--max-ratio R] [--heatmap PNG]` —
  pixel diff with the library's metrics (score, changed share,
  regions). `--max-ratio` is the fail gate. (The shot group's `diff`
  is a different tool: stdlib-PNG game-shot evidence.)
- `info PNG [--colors N]` — describe one image: size, alpha,
  content box, palette (`imglib.look.describe`).

Paths are arguments (no `--root`), the way the demo's plate-remap
took them. The dependency boundary holds: wdbtools stays stdlib-only
and these commands import imglib lazily — an installed package wins,
otherwise this checkout's `packages/imglib/src` is used. When the
package or one of its deps (Pillow, numpy, OpenCV — the package's
own, per deps.toml) is missing, the command FAILs in plain words
naming what is missing and the install command
(`python3 -m pip install ./packages/imglib`) — never a traceback,
never a silent skip.

```
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools img key plate.png
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools img remap generated.png --out plate.png
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools img matte sprite.keyed.png
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools img compare before.png after.png --max-ratio 0.02
```

### `wdb doc changelog <check|next|assemble>`

The repo's changelog mechanics — the same scheme as the game repos,
on this repo's own semver. Every change carries one entry file in
`changelog/unreleased/` declaring its bump (major / minor / patch)
and whether it ships; the version is derived from the latest tag plus
the pending bumps, never stamped between releases.

```
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools doc changelog next
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools doc changelog check --diff change.diff --base-ref origin/main
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools doc changelog assemble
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
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools doc prune --root ~/path/to/game-repo
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools doc prune --root ~/path/to/game-repo --max-mb 50 --apply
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

### The doc write batch: `wdb doc patch`, `wdb doc task`, `wdb doc tunable`

The rest of the doc group — the demo's `docs.py`, rebuilt. Where
`doc changelog` covers the release record, these three cover the
day-to-day writing the demo routed through one entry: bounded doc
edits, shared task files, and the tunables numbers layer. All three
take `--root` like the rest of the CLI, speak the same RESULT
grammar, and preserve a file's BOM and line endings on every write.

```bash
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools doc patch replace --file design/combat.md --old "x" --new "y" [--root <tree>] [--dry-run]
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools doc task list [--owner build|web|bot] [--root <tree>]
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools doc tunable get --key CAM_PITCH [--root <tree>]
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
label system they served is superseded by `wdb doc changelog` — and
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
scratch copy of its design tree (write paths): see the PR for the
measurements.
### `wdb doc code-map <check|row|patch|sweep>`

The demo's `docs.py code-map`, ported on Vira's ruling that code-map
and its load-graph tooling belong in the tools system. The target
tree's `design/code-map.md` is one table — one row per system, live
files as backtick-ticked paths, a bare basename inheriting the folder
of the last full-path tick before it, a tick ending in `/` covering
its folder's children.

```
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools doc code-map check --root ~/path/to/game-repo
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools doc code-map row --path scripts/foo/bar.gd --root ~/path/to/game-repo
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools doc code-map patch --system Debug --add scripts/x.gd --root ~/path/to/game-repo
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools doc code-map sweep --system Dungeon --root ~/path/to/game-repo
```

`check` diffs the tree's live .gd files (`scripts/`, `tools/data/`)
against the rows — UNMAPPED / MISSING / DUPLICATE, with the fix named
for each; `row` prints the one row for a script path or system name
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

### `wdb prove deps`: is this machine set up for the tools?

The setup gate (see "Setup" above), in the prove group beside the
static checks. It reads `deps.toml`, resolves every declared external dep
against this machine — env var, then PATH, then a pinned home install
for programs; the running interpreter for Python; an import for
Python modules — and prints one plain-words line per dep: found, with
version and where, or MISSING with what needs it and how to get it.
Missing *optional* deps are reported but pass; a missing *required*
dep is a FAIL (exit 1). No silent skips: if a dep-backed tool would
degrade on this machine, this command says which dep and why first.

```
PYTHONPATH=src:packages/gameright-core/src python3 -m wdbtools prove deps
```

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
   `ctx.out.line(...)` — the contract kit
   (`packages/gameright-core/src/gameright/core/contract.py`)
   enforces the stdout budget, sends overflow to a log file, prints the
   `RESULT` line last, and maps the status to the exit code.
3. **Regenerate** the derived surfaces and commit them with your change:

   ```
   PYTHONPATH=src:packages/gameright-core/src python3 -m gameright.core.generate
   ```

   This rewrites `generated/mcp_tools.json` (the MCP tool list) and
   `generated/catalog.md` (the command catalog).
   `python3 -m gameright.core.generate --check` fails if they are stale, and
   the test suite checks the same thing — a definition can never land
   without its surfaces.
4. **Test it**: handler behavior in `tests/`, in the style of the
   existing suites.
5. **Declare its external deps.** If the handler shells out to a
   program or imports a non-stdlib module, declare it in `deps.toml`
   in the same change. A guard test scans the tools' sources for
   subprocess call sites and fails the suite while an invoked program
   is undeclared — deps are a requirement (see "Setup"), never a
   surprise on someone else's machine.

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
  tool-contract kit). Game-specific tools stay here. *(Superseded in
  part by the GameRight reorganization — see "Direction" above: the
  whole collection is becoming pick-and-choose subpackages split
  generic / Godot-specific, not only the universal extractions.)*

See `CONVENTIONS.md` for the working conventions.
