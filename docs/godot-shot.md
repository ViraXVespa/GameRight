# gameright-godot-shot — screenshots as evidence

Part of [GameRight](../README.md). The shot group —
`gameright-godot-shot` (PyPI) — is the evidence surface for
Godot projects: it drives a game through the shot protocol
(the game implements the `--gameright-shot-*` user args; the
full flag family and the protocol contract are in the
[package README](../packages/gameright-godot-shot/README.md))
and does post-capture image work with its own stdlib PNG
codec, never on imglib, by design.

## Two subject shapes: what a shot subject must provide

Every capture in this group drives one of two subject shapes —
stated here, up front, so a tree can tell which one it is.

**A handler-driven subject** (capture, flow, movie, fullmap,
tutorial) is a game that implements the shot protocol: a driver
inside the game takes the tool's `--gameright-shot-*` args,
poses the game, runs flow steps, writes the PNGs, and prints
`SHOT:` mark lines. What it must provide is that driver, plus
its declarations where a command reads them (scenes, flows,
the movie catalog). A game without the driver cannot be posed,
and these commands have no other grip on it.

**A timeline subject** (`timeline`) is a deterministic
timeline stage: a frame-driven director with no game logic and
no handler — a Godot main scene compositing frame-keyed
material (sprite keys over a playing clip is the reference
case), whose whole state is a function of the frame number and
which quits at its authored end. What it must provide is its
declaration in `tools/data/timelines.json`: its user args, its
fps, the size it renders at, the exact frame count it writes. `shot timeline` records
it with Godot's movie maker at that fixed fps — no protocol
args are passed; there is no driver to receive them — and
checks the recording against the declaration: exactly the
declared frames, numbered without gaps, at the declared size,
no error lines. Every frame's sha256 lands in a manifest
beside the frames, and `--verify` runs the stage a second time
and fails unless every frame is byte-identical. Timeline
stages are a supported subject (Vira's ruling, 2026-12-10).

**Shapes that fit neither:** a subject whose frames are not a
function of a handler's steps or of a frame counter — a live
session needing input mid-capture, a stage driven by wall
clock or unseeded randomness. Shot has no grip to check such a
run against, so it will not fake a verdict over one; the
current route is to drive Godot yourself (its own
`--write-movie` under `xvfb-run` is how the reference stage
was captured before this mode existed) and treat the frames
as footage, not evidence. A *nearly* deterministic stage can
still be declared as a timeline: its frame count must hold,
and `--verify` shows any drift frame by frame.

## The shot group: `gameright shot <capture|flow|flows|diff|crop|zoom|inspect|gaps|bake-check|ocr|textsize|movie|campaign|timeline|fullmap|review|show|tutorial|about>`

The demo's shots.py and bake.py check, rebuilt as the evidence
surface. `capture` and `flow` drive a game through the demo's shot
protocol — the tool launches Godot with `--gameright-shot-*` user args and
the game's own shot driver poses the camera, runs flow steps, and
writes the PNGs — so any Godot project implementing the protocol can
be shot. Which scenes `capture` can pose is the project's own
declaration: `tools/data/scenes.json` names them, each a `name`
plus an optional `flag` for the protocol flag the project's driver
knows the scene by, and an undeclared `--scene` refuses in plain
words listing the declared ones; with no scenes file, any name is
accepted. Either way, the name GameRight was given is the name
the game's driver receives: `--gameright-shot-scene=` carries it
verbatim — GameRight keeps no scene-name mapping of its own, and
the tree's driver resolves names to scenes. A scenes.json
entry's `flag` is the declared exception, for a driver that
knows a scene by another name. Whether the game is presented
while it is shot is the run's own ask, carried the same way:
`--gameright-shot-show=` takes 0 (hidden, the default) or 1
(presented in its window), set by `capture --show`, a flow
header's `show`, a movie catalog entry's `show`, or
`movie --show` (which overrides the catalog's). Presentation
matters when a shot host mounts the game in an uncontained
viewport inside a small window: Godot's movie maker records
the root viewport, which never receives the game, so every
recorded frame comes out black — a host shaped like that
needs `--show 1` for movie runs. Stills are unaffected.
Runs land in a demo-layout run log (`_logs/shots/` by
default), readable with `gameright look summary shots`; a fresh tree gets a
Godot import pass first, and a pixel run with no display is wrapped
in xvfb-run when one is available. Before a run, the tool reads
`project.godot`'s declarations: an autoload — or an enabled editor
plugin — whose file is not in the tree gets a plain-words preflight
line naming the missing path, since its engine ERROR lines would
otherwise fail the verdict with no hint at the cause (the
fresh-clone shape: an addon like godot_ai is fetched by the
project's own setup, not committed). The note is information, not
a refusal; the run proceeds, and providing the file or dropping
the declaration is the tree's call. `flows` surveys a tree's flows
without taking pictures. `diff`, `crop`, and `inspect` are pure
stdlib image work (the codec is the toolset's own stdlib PNG codec,
`gameright.godot_shot.pngimg` — no Pillow): before/after
pixel diffs with masks and a ratio limit, region crops enlarged, and
named facts (describe / blank / contrast; a blank image fails).
`gaps` reports UI states with no shot flow and flow problems from a
tree's `tools/data/shot-flows/states.json`; it also checks each
flow's publish manifest (frames present, sha256 current, never under
assets/) and, with `--changed <ref>`, lists states that are new
since that git ref. `bake-check` verifies a
game repo's committed bake PNGs against the stamps in its light
sources — the check the game crashes without, done in words first.
The pairs it checks are the tree's declaration in
`tools/data/bakes.json`, one object per pair naming the PNG, its
source, and the stamp const in that source; a tree with no bakes
file gets an INFO naming the declaration, and a declared pair
whose files are both gone fails as a stale declaration rather
than passing silently.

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
it between its marks with ffmpeg (`gameright.media.clip`'s
`encode_seq`). The encode is the shot group's one cross-toolset
reach: a standalone `gameright-godot-shot` install needs
gameright-media for it, declared as the package's optional
`movie` extra — `pip install --upgrade "gameright-godot-shot[movie]"`
pulls it in. Without it the rest of the group works and only
a movie encode refuses, in plain words naming that command.
The cut is gated on the run's verdict and its marks, and a
refusal says which one stopped it and why: a failed verdict is
reported with its real reasons (the error lines counted, the
first quoted; a missing closing still; the exit code) and the
marks' true state is stated — a recording that reached its end
mark is never reported as missing it. A refused cut keeps its
raw frames and names the folder, so the footage can be
re-encoded by hand. `--lenient` cuts anyway over a failed
verdict when the end mark was reached — the mode for archival
trees whose own errors cannot be fixed — and the result stays
FAIL, labelled with the failures the clip was cut over; with
no end mark there is no complete recording to save, and
`--lenient` refuses like the default. A movie run also carries
`--gameright-shot-movie=1`, and that flag is a contract with
the game's driver: record with the scenario scene left as the
scene tree's current scene, a direct child of the root
viewport. The movie maker records the root viewport, so the
frames are the game's — but a driver that mounts the scene
into a capture SubViewport for a movie (the stills shape)
clears `current_scene`, because the engine accepts only a
direct child of the root in that slot, and any game system
keyed on `current_scene` — a playtest gate reading the current
scene's data is the field case (#389) — can never engage while
GameRight reports PASS over the frozen session. Stills keep
the mount; movies must not use it. A movie run's log also
keeps the engine's whole output: the run log's lines are the
SHOT extract, and the full stdout and stderr land beside it
as `<stamp>-shots-engine.log`, named in the run log's body.
`campaign` runs `movie` over many builds as one resumable
campaign (the Video B timelapse production's hand-rolled driver,
generalised): a campaign JSON file names the builds, each with
its capture recipe in `movie`'s own vocabulary (`movie`, `root`,
`out`, and optionally `game`, `godot`, `show`, `keep_raw`,
`lenient`, `timeout`, `log_dir`) and its verify expectations
(`verify`: `min_sec`, `max_sec`, `width`, `height`, and the
freeze limits `max_freeze_worst` / `max_freeze_total`, in
seconds). Paths
resolve against the campaign file's folder. Each capture
dispatches through the CLI itself, the clip is probed back
with `gameright.media.clip`'s info, and a build naming a
freeze limit is also scanned with `gameright.media`'s freeze
scan (freezedetect at −55 dB, runs of 0.4 s or longer): the
measured freeze stats stand in the record's probe, and a clip
over either limit is recorded as failed with the measured
numbers. Builds naming no freeze limit verify on the probe
alone, exactly as before. The progress record
(`<campaign>.progress.json`, or `--state`) checkpoints after
every build, atomically. Resume reads the record, never the
filesystem: a build whose record says verified is skipped —
a clip standing on disk proves nothing, and a verified build
whose clip was later deleted is still skipped on the record
(`--force` re-captures; `--only` selects builds; `--dry-run`
prints the queue and writes nothing). A failed capture or an
unmet expectation is recorded as failed with its reason and
the campaign continues; the result is FAIL while any build in
scope stands failed.
`timeline` is the second subject shape (see the contract
above): it captures a declared timeline stage through the
movie maker and encodes the whole recording — no marks, no
cut — keeping the numbered frames and their sha256 manifest
(`timeline.json`) beside the MP4; `--frames-only` keeps the
frames as the product and skips the encode, and `--verify`
adds the second, determinism-proving run. A stage that misses
its declaration refuses before any encode, with its frames
kept and the miss stated (the count it wrote against the count
it declared, the first error line, a size it rendered at other
than its declared one).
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
gameright shot capture --scene camp --root ~/path/to/game-repo
gameright shot flow camp-inventory --no-pixels --root ~/path/to/game-repo
gameright shot diff before.png after.png --max-ratio 0.02
gameright shot bake-check --root ~/path/to/game-repo
gameright shot ocr frame.png --box 748,220,1224,94 --expect "WHAT DWELLS BELOW"
gameright shot textsize --from-dir _logs/textsize/run --gate --root ~/path/to/game-repo
gameright shot timeline --name canary-a --verify --root ~/path/to/stage-repo
```

The two declarations above, as the demo itself would write them.
`tools/data/bakes.json` — the demo's two bake pairs:

```json
{"pairs": [
  {"png": "assets/baked/hub_light.png",
   "source": "scripts/graphics/light_rt/hub_bake.gd",
   "stamp": "HUB_BAKE_STAMP"},
  {"png": "assets/baked/ground_wear.png",
   "source": "scripts/graphics/ground_shader.gd",
   "stamp": "GROUND_WEAR_STAMP"}
]}
```

`tools/data/scenes.json` — the demo's six scenes; `hub` carries a
`flag` because the demo's driver poses it under its camp flag,
and `capture` with no `--scene` shoots the first declared scene:

```json
{"scenes": [
  {"name": "dungeon"},
  {"name": "camp"},
  {"name": "hub", "flag": "camp"},
  {"name": "title"},
  {"name": "splash"},
  {"name": "fs_gate"}
]}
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
