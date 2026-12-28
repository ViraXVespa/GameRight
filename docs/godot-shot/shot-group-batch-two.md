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
