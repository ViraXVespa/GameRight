# Shot capture, flows, and record modes

Status: current plan
Read when: how the shot group drives a game, surveys a project's shot coverage, and records the modes beyond the still capture

## The driver

The driver launches Godot: preflight, the import-on-demand pass for fresh trees (a tree whose import cache is stale is imported before it is judged), the run, and its run log. `shot capture` and `shot flow` are its handlers. Godot binary resolution is core's one deps-driven finder — the driver keeps no resolver of its own. A capture's scene vocabulary is the tree's declaration (`tools/data/scenes.json`, read through the flows module), so an undeclared scene refuses before any process starts.

## Flows and the survey

A flow file (`tools/data/shot-flows/*.json`) is a project's declared sequence of posed states. `shot flows` surveys them; `shot gaps` reads the tree's `states.json` and reports the UI states with no shot flow — coverage stated as a survey (states, covered, gaps, problems), so a missing flow is a named gap, not a silent absence. `shot bake-check` judges committed bake PNGs against the stamps in their light sources, for the pairs the tree declares in `tools/data/bakes.json`. This whole half reads projects and launches nothing.

## Declared bake steps

`shot bake` generalizes the demo's game-specific bake commands into a runner that knows nothing about what a step bakes: a JSON config declares steps (a command or a Python script, its inputs, its outputs), and a step fails when it exits non-zero, an input is missing, a declared output was not produced, or any file outside its declared outputs changed. The demo's four bakes survive as step names in an example config, not as code.

## The playtest curve

`shot curve` reads run records from a SQLite playtest database — opened read-only, its table and body column named by config, the demo's field names as defaults — and prints its slices (floor/cycle, weapon/skill, weapon/floor, combat affix, the level-gap and death-delta histograms). A config or database that cannot be read fails plainly and says nothing was read.

## Record modes

The still capture's siblings record over time, each standing on the protocol or on a declaration:

- **`shot movie`** — a catalog movie: scenario setup plus an input timeline, recorded with the engine's movie maker and cut between its `SHOT:` marks into an MP4. The encode reaches gameright-media's clip module lazily; media is this package's optional `movie` extra, not a hard dependency, and without it only a movie encode cannot run — refusing in plain words that name the extra.
- **`shot textsize`** — on-screen text sizes per screen and viewport, from measurement runs, judged against the legibility floor.
- **`shot fullmap`** — a whole floor in one stitched PNG, its seams scored.
- **`shot tutorial`** — How-to-Play screenshots from the tutorial manifest.
- **`shot campaign`** — a capture campaign over many builds: the campaign file declares the build list, per-build capture recipes in `shot movie`'s vocabulary, and verify expectations. The driver dispatches each capture through the CLI itself, probes the clip back through media's clip module (the same lazy reach), checkpoints the progress record after every build, and resumes on the record — verified builds are skipped on what the record says, never on file existence alone.
