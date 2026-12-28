# gameright-godot-shot

The shot toolset of [GameRight](../../README.md): screenshots and
image evidence for Godot projects, extracted from the root
distribution's 3,000-line `wdbtools.shot` monolith in step 5 of
the GameRight reorganization and decomposed along the monolith's
own seams. It stands on [gameright-core](../gameright-core) alone
and registers the `shot` group through core's federated
`gameright.commands` entry point, exactly as a third-party toolset
would; installing only gameright-core yields a working CLI without
this group.

- `gameright.godot_shot.protocolgen` — renders that protocol's
  consumer surface (flags and value shapes, flow keys, `SHOT:`
  mark formats, error needles) into `generated/shot_protocol.json`.
  The artifact is derived content, so no change hand-carries its
  re-emission: the watcher's reconcile act re-emits it at landing
  from the merged tree's own generator, verified idempotent. The
  module's `--check` fails only authored defects — a file that is
  not the generator's JSON, carries no producer stamp, or was
  hand-edited apart from its stamp — while a genuine emission
  standing behind the generator, byte drift under a matching
  stamp, and a missing file are regeneration notes, never
  failures. `gameright shot protocol-emit` writes the same
  artifact at a path the consumer declares.
- `gameright.godot_shot.protocol` — the shot protocol itself:
  `ShotConfig`, `capture_argv` (the `--gameright-shot-*` user args
  a capture launches Godot with — the scene name among them goes
  verbatim: the tree's own driver resolves names to scenes, and a
  `tools/data/scenes.json` entry's `flag` is the one declared
  override), the return-contract verdict
  (`scan_output` / `assess_run`: the game writes the PNG to the
  `--gameright-shot-out=` path and prints `SHOT:` mark lines;
  PASS only on no timeout, no error lines, a sane PNG size band,
  and exit code 0), and Godot binary resolution — which is core's
  one deps-driven finder (`gameright.core.deps.find_program`, over
  the deps declaration's `[godot]` entry), not a shot-local copy.
- `gameright.godot_shot.driver` — launching Godot: preflight, the
  import-on-demand pass for fresh trees, the run and its run log,
  and the `shot capture` / `shot flow` handlers on top. Capture's
  scene vocabulary is the tree's own declaration
  (`tools/data/scenes.json`, read through the flows module): a
  declaring tree's undeclared `--scene` refuses in plain words
  before any launch.
- `gameright.godot_shot.flows` — flow files (a project's
  `tools/data/shot-flows/*.json`), the `shot flows` survey, `shot
  gaps` (UI states with no shot flow, from the tree's
  `states.json`), the tree-declared data readers (bake pairs from
  `tools/data/bakes.json`, capture's scenes from
  `tools/data/scenes.json`), and `shot bake-check` (committed
  bake PNGs against the stamps in their light sources, for the
  pairs the tree declares). This module reads projects; it never
  launches Godot.
- `gameright.godot_shot.record` — the record and sweep modes:
  `shot textsize` (on-screen text sizes per screen and viewport,
  from measurement runs), `shot movie` (a catalog movie: scenario
  setup plus an input timeline, recorded with Godot's movie maker
  and cut between its `SHOT:` marks into an MP4 — the encode
  reaches gameright-media's clip module lazily, so that package is
  declared as the optional `movie` extra, not a hard dependency),
  `shot fullmap` (the whole dungeon
  floor in one stitched PNG, seams scored), and `shot tutorial`
  (How-to-Play screenshots from the tutorial manifest). The
  record modes' command registrations — and `shot timeline`'s —
  live in `gameright.godot_shot.definitions_record`, called from
  `definitions`: definitions.py stands at its recorded file-cap
  size, so the group grows along that seam instead.
- `gameright.godot_shot.campaign_data` + `gameright.godot_shot.campaign`
  — `shot campaign`: a capture campaign over many builds (issue
  #383, from the Video B timelapse driver). The data module loads
  and validates the campaign file (build list, per-build capture
  recipes in `shot movie`'s vocabulary, verify expectations) and
  the progress record; the driver dispatches each capture through
  the CLI itself, probes the clip back through gameright-media's
  clip module (the same lazy reach as movie), checkpoints the
  record after every build, and resumes on the record — verified
  builds are skipped on what the record says, never on file
  existence alone.
- `gameright.godot_shot.timeline_data` + `gameright.godot_shot.timeline`
  — `shot timeline`, the second subject shape: a deterministic
  timeline stage (a frame-driven director with no shot-protocol
  handler; Vira's ruling, 2026-12-10, issue #354). The data
  module holds the declaration side — the `tools/data/timelines.json`
  catalog and its validation, the run's command line (the
  engine's movie maker at a fixed fps, the stage's args after
  `--`, no protocol flags), frame facts, the per-frame sha256
  manifest, and the verdict reasons; the handler runs the stage,
  checks the recording against its declaration (exact frame
  count, no gaps, declared size, no error lines), optionally
  re-runs it under `--verify` as the determinism proof, and
  encodes the MP4 through the same lazy gameright-media reach
  as movie.
- `gameright.godot_shot.images` — post-capture PNG work: `shot
  diff`, `crop`, `inspect`, `zoom`, `ocr` (local Tesseract, rated
  ok/weak/fail), `review` (stage PNGs with a job file and run an
  external reviewer over them), and `show` (stage picture sheets
  and open the first). Nothing here launches Godot.
- `gameright.godot_shot.imgops` + `gameright.godot_shot.pngimg` —
  the shared image operations (resize, paste, the 3x5 text font,
  labeled montages) and the stdlib PNG codec they stand on.
  **The codec is a deliberate duplication**: the img toolset has
  the full imglib library, and the shot group does not import it —
  shot stays dependency-light (stdlib + core) by design, and the
  step-4 img split left this duplication in place on purpose.
- `gameright.godot_shot.parse` — the small text-parsing helpers
  (`_float`, `_box`, `_masks`, `_floats`) every half shares.

## The protocol flag rename — a recorded trade, and the retest it owed

Until this step, the capture side launched Godot with
`--wdb-shot-*` user args. Vira's ruling for the reorganization
(2026-12-07): the flags are **`gameright-shot` only** — the full
family is now `--gameright-shot`, `--gameright-shot-seed=`,
`--gameright-shot-show=`, `--gameright-shot-floor=`,
`--gameright-shot-out=`, `--gameright-shot-scale=`,
`--gameright-shot-settle-ms=`, `--gameright-shot-scene=`,
`--gameright-shot-zoom=`, and conditionally
`--gameright-shot-hud=`, `--gameright-shot-width=`,
`--gameright-shot-height=`, `--gameright-shot-px=`,
`--gameright-shot-pz=`, `--gameright-shot-steps=`,
`--gameright-shot-frames=`, `--gameright-shot-movie=1`,
`--gameright-shot-nopix=1`,
`--gameright-shot-texts=1`, `--gameright-shot-aim=0`. The family's
one outlier came with it: the display-scale override the game's
UI text layer reads during shot runs, spelled `--wdb-dpr=` outside
the family, is now `--gameright-shot-dpr=`. There is **no
compatibility spelling**: nothing in GameRight emits or accepts
the old flags.

**The cost, recorded deliberately (Vira, 2026-12-07): this ends
GameRight's ability to drive the frozen WhatDwellsBelow demo.**
The demo's game-side shot tool (`scripts/debug/shot_tool.gd` and
its helpers) parses only `--wdb-shot-*`, and the demo is frozen —
its parser will never learn the new spelling. No automation
breaks: the demo never invoked GameRight's CLI (it has its own
`tools/shots.py` runner, which still shoots the demo exactly as
before). What is lost is the option of driving the demo *through
GameRight* — e.g. shooting the demo as a comparison baseline with
this toolset. Vira's call, made with that consequence on the
table: "We're good with driving the original demo at this point."

**The retest obligation that replaced it — discharged
2026-12-08:** the shot flows were to be **retested against the
new WhatDwellsBelow game repo once it implemented the protocol**.
The new game implemented `--gameright-shot-*` from the start
(its `game/debug/` shot driver, over the game's CliArgs and Dbg
doors), and the retest ran in the implementing change —
WhatDwellsBelow PR #74, merged 2026-12-08, with GameRight
installed from this tree (the nine dists at 0.1.0) into a fresh
venv and run against the game on Godot 4.7.2. Capture passed on
the hub (1920×1080, band good), the title, and the placeholder
dungeon floor, and on a posed, zoomed, HUD-off hub capture with
the player centred at the posed world point; `splash` and
`fs_gate` were refused plainly by name — scenes this game
ditched by design, so the refusal is the protocol working, not
coverage missing. The flows passed (`title`, `title-to-hub`,
`hub`, and a `--no-pixels` run; the title-to-hub final frame
byte-identical to the direct hub capture), `shot gaps` reported
its survey (10 states, 2 covered, 8 gaps, 0 problems), and
`shot textsize` passed (3 screens measured, nothing under the
12px floor). The retest earned its keep: it caught two real
game-side defects, both fixed in that PR — the runner's
last-frame copy silently failing on a bare file name (flows
printed ok yet produced no `last.png`), and the pose placing
the player in the practice yard's local coordinate space
instead of the world space the flags name. `shot bake-check`
reported found=0 on that tree, correctly: its pairs are the
demo's bake layout, not portable, as the provenance notes below
record of the bake machinery. What this package's own suite
covers without a live game (the capture plumbing, argv
construction, flow machinery, and verdict logic) stands as
before; the live end-to-end validation the obligation promised
has now happened, against the new game — not against the demo.

## Install and dependencies

```
pip install packages/gameright-godot-shot        # from the GameRight repo
pip install -e packages/gameright-godot-shot     # editable, for development
```

The only hard Python dependency is gameright-core
(`pyproject.toml`). Running captures also needs a Godot 4 binary,
Tesseract for `shot ocr`, and a viewer for `shot show` — external
deps, declared in this toolset's own deps fragments (`gameright prove deps`
reports them), never Python dependencies. The movie mode's encode
additionally reaches gameright-media's clip module lazily (and
ffmpeg under it, also declared in this manifest); gameright-media
is declared as this package's optional `movie` extra, so
`pip install "gameright-godot-shot[movie]"` completes a
standalone install for movie work — without it the rest of the
group works and only a movie encode cannot run, refusing in
plain words that name the extra.

## Tests

```
pip install -e packages/gameright-godot-shot     # or PYTHONPATH=packages/gameright-godot-shot/src (plus the core src for the suite)
python3 -m unittest discover -s packages/gameright-godot-shot/tests
```

- `test_shot_*.py` — the PNG codec, the pure builders (diff, crop,
  inspect, flows, gaps, bake check), and the capture plumbing —
  including the tests that pin the `--gameright-shot-*` spellings
  `capture_argv` emits.
- `test_shot2_*.py` — the second half of the monolith's suite: zoom
  and OCR analysis, the review staging, show sheets, the movie
  composition and marks, the fullmap stitch, textsize tables, and
  the tutorial manifest checks.
- `test_shot3.py` + `test_timeline_cli.py` + `test_timeline_stage.py`
  — the timeline mode: the catalog validation, entry resolution,
  argv shape, verdict reasons and manifest (pure); the CLI
  verdict shapes over a fake Godot; and the real-Godot end-to-end
  over a built stage fixture (a frame-keyed director), skipped
  where no Godot binary resolves.

## Provenance and licence

The shot group was ported into the root distribution from the
frozen WhatDwellsBelow demo's `tools/shots.py` (and its bake
check from the demo's bake tooling), then extracted here in step
5 of the reorganization — same author and owner (Vira X. Vespa),
Apache-2.0 licence, same as this repo. The demo keeps its copies,
untouched; these are the copies that move.

What the extraction changed, deliberately:

- The monolith became the modules above; no behaviour changed —
  the command surface (ids, help, args) is identical, and the only
  functional delta in the whole step is the protocol flag rename
  recorded above.
- Named as not portable in the original port, and still not here:
  the bake inputs-staleness record and the leak / roof / soles
  analyses (they read a specific game's own hub bake data), the
  perf visuals, and movie's `--refs` two-ref comparison (it stands
  on an unported media compose layer and injects a target game's
  own debug shot tooling into ref worktrees by path).
