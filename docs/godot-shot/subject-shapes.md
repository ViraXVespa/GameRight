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
