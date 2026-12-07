# Command catalog

Generated from the command registry by `python -m wdbtools.generate`.
Do not edit by hand; change the definition and regenerate.

## look — Find things: lookups, summaries, route cards (read-only).

### `wdb look about`

Describe the look phase group and list its commands.

Arguments:

- `--verbose` (flag) — Also show each command's handler path.

### `wdb look changed`

Git-changed paths with sizes; --since a commit, or --history to compare paths.

Arguments:

- `--root` (option, str) — Tree to look in (default: this package's checkout).
- `--scope` (option, str) — Comma- or space-separated path prefixes to keep (default: everything).
- `--since` (option, str) — List committed paths that differ from this commit to HEAD instead of the worktree.
- `--history` (option, str) — Comma- or space-separated paths: latest commits for each, and which changed last.
- `--per-path` (option, int, default 5) — With --history: commits listed per path (default 5).
- `--head` (flag) — Also print the HEAD sha and the recent log.

### `wdb look context`

Assemble a bounded context packet for an area, system, or keyword.

Arguments:

- `target` (positional, str) — Area, system, or keyword to assemble context for.
- `--root` (option, str) — Tree to read routes, codemap, and docs from (default: this package's checkout).

### `wdb look facade`

List a facade script and its cluster-folder helpers, by size.

Arguments:

- `target` (positional, str) — Facade .gd path, or a cluster folder.
- `--root` (option, str) — Tree to look in (default: this package's checkout).

### `wdb look func`

Show one GDScript or Python declaration, and nothing around it.

Arguments:

- `name` (positional, str) — Declaration name to find.
- `--root` (option, str) — Tree to look in (default: this package's checkout).
- `--path` (option, str) — File to read the declaration from (default: search the tree for it).
- `--full` (flag) — Print the whole declaration (default: first 20 lines).

### `wdb look route`

Print one routes.yaml door or job card; with neither, list the doors.

Arguments:

- `--root` (option, str) — Tree to look in (default: this package's checkout).
- `--door` (option, str) — Door name (print its card).
- `--job` (option, str) — Job id, door.job (print its card).
- `--digest` (flag) — With --door: one line per doc; with --job: that doc's headings with line numbers.
- `--gates` (flag) — Print the full gate triggers (default: gate names only).

### `wdb look scenes`

List .tscn nodes and attached scripts without dumping scene files.

Arguments:

- `--root` (option, str) — Tree to look in (default: this package's checkout).
- `--path` (option, str) — Scene file or folder (default: scenes).
- `--max-nodes` (option, int, default 200) — Max nodes listed across all scenes (default 200).

### `wdb look scripts`

Function inventory per .gd file: counts and the largest functions.

Arguments:

- `--root` (option, str) — Tree to look in (default: this package's checkout).
- `--path` (option, str) — One .gd file or folder (default: the live scripts/ and tools/data/ trees).
- `--top-funcs` (option, int, default 6) — Largest functions to list per file (default 6).
- `--names` (flag) — Print function names only, no line ranges or sizes.
- `--all-names` (flag) — Every function name in source order (implies --names).

### `wdb look stat`

Bytes, lines, BOM, EOL and indent for a path — no file-body dump.

Arguments:

- `target` (positional, str) — File to stat, or a folder with --glob.
- `--root` (option, str) — Tree to look in (default: this package's checkout).
- `--glob` (option, str) — With a folder target: glob of files inside it to stat, e.g. *.gd.
- `--max` (option, int, default 40) — Max files listed for a folder or glob (default 40).

### `wdb look summary`

A job's last run in brief: verdict, failures, and tail from its run log.

Arguments:

- `job` (positional, str) — Job name: the folder under _logs/ to summarize.
- `--root` (option, str) — Tree to look in (default: this package's checkout).
- `--run` (option, int, default 1) — Which run to summarize: 1 = newest (default), 2 = the one before.
- `--index` (flag) — Print only the job's run index, not a run summary.

### `wdb look xref`

Text search in a tree: a per-file index, or every hit when there are few.

Arguments:

- `pattern` (positional, str) — Text to find (case-insensitive).
- `--root` (option, str) — Tree to look in (default: this package's checkout).
- `--path` (option, str) — One file or folder to search instead of the default source folders.
- `--include` (option, str) — Filename glob to limit the search, e.g. *.gd (default: all files).
- `--regex` (flag) — Treat the pattern as a regular expression.
- `--expand` (option, str) — List every hit in this one file instead of the index.

## prove — Verify changes: gates, checks, lint, smokes.

### `wdb prove about`

Describe the prove phase group and list its commands.

Arguments: none.

## shot — Produce evidence: screenshots, bake checks, perf visuals.

### `wdb shot about`

Describe the shot phase group and list its commands.

Arguments: none.

### `wdb shot bake-check`

Committed bake PNGs vs the stamps in their light sources (the game crashes on a mismatch).

Arguments:

- `--root` (option, str) — Game repo tree to work on (default: this package's checkout).

### `wdb shot capture`

Capture a posed-camera postcard of one scene through the game's shot protocol.

Arguments:

- `--root` (option, str) — Game repo tree to work on (default: this package's checkout).
- `--scene` (option, str, default dungeon) — Scene to shoot (default dungeon).
- `--seed` (option, int, default 42) — Dungeon seed (default 42).
- `--floor` (option, int, default 1) — Dungeon floor (default 1).
- `--zoom` (option, str) — Camera zoom (default 1.0).
- `--px` (option, str) — Player world X (default: spawn).
- `--pz` (option, str) — Player world Z (default: spawn).
- `--scale` (option, int, default 100) — PNG scale percent (default 100).
- `--width` (option, int, default 0) — Window width px (0 keeps the project size).
- `--height` (option, int, default 0) — Window height px (0 keeps the project size).
- `--settle-ms` (option, int, default 1000) — Milliseconds to settle before the capture (default 1000).
- `--hud` (option, int, default -1) — 1 = HUD on, 0 = off, -1 = the game's default.
- `--fixed-fps` (option, int, default 0) — Fixed engine frame delta, e.g. 60 (0 = real time).
- `--aim-line` (flag) — Draw the player's aim line (default off in shots).
- `--no-pixels` (flag) — Headless run: steps and asserts only, no PNGs.
- `--steps` (option, str) — Shot flow JSON to run instead of a single postcard.
- `--frames-dir` (option, str) — With --steps: where numbered frames go (default: the PNG's folder).
- `--out` (option, str) — PNG path (default: <log-dir>/<scene>-s<seed>-f<floor>.png).
- `--timeout` (option, int, default 180) — Godot timeout in seconds (default 180).
- `--godot` (option, str) — Godot binary (default: $GODOT_BIN, then PATH).
- `--log-dir` (option, str) — Run-log folder (default: <root>/_logs/shots).

### `wdb shot crop`

Crop one region of a PNG and enlarge it (nearest-neighbour).

Arguments:

- `png` (positional, str) — PNG to crop.
- `--box` (option, str, required) — Region to crop: X,Y,W,H in pixels.
- `--zoom` (option, int, default 2) — Whole-number enlargement (default 2, max 16).
- `--out` (option, str) — Output PNG (default: <name>.crop.png beside the source).

### `wdb shot diff`

Before/after pixel diff of two PNGs, or two folders paired by file name.

Arguments:

- `before` (positional, str) — Before PNG, or a folder of PNGs.
- `after` (positional, str) — After PNG, or a folder of PNGs.
- `--tol` (option, int, default 0) — Per-channel delta that still counts as unchanged (default 0).
- `--max-ratio` (option, str) — Fail when a frame changes more than this fraction of pixels (e.g. 0.02).
- `--mask` (option, str) — Ignore rectangles in 1920x1080 reference pixels: X,Y,W,H separated by ';'.
- `--out` (option, str) — Folder for diff PNGs (dimmed before, changed pixels red); none are written without it.

### `wdb shot flow`

Run one scripted shot flow: scripted input, shots, and asserts in one Godot boot.

Arguments:

- `flow` (positional, str) — Flow name under tools/data/shot-flows/, or a flow JSON path.
- `--root` (option, str) — Game repo tree to work on (default: this package's checkout).
- `--no-pixels` (flag) — Headless run: asserts only, no PNGs.
- `--timeout` (option, int, default 300) — Godot timeout in seconds (default 300).
- `--godot` (option, str) — Godot binary (default: $GODOT_BIN, then PATH).
- `--log-dir` (option, str) — Run-log folder (default: <root>/_logs/shots).

### `wdb shot flows`

Survey the shot flows in a tree: one line per flow, no pictures taken.

Arguments:

- `--root` (option, str) — Game repo tree to work on (default: this package's checkout).

### `wdb shot gaps`

UI states with no shot flow, and flow problems, from a tree's states.json.

Arguments:

- `--root` (option, str) — Game repo tree to work on (default: this package's checkout).
- `--strict` (flag) — Fail on uncovered states too (default: gaps are INFO).

### `wdb shot inspect`

Named image facts about one PNG: describe, blank, contrast.

Arguments:

- `png` (positional, str) — PNG to inspect.
- `--check` (option, str, default all) — Which facts to report (default all); a blank image fails.

## ship — Release: exports and publishing.

### `wdb ship about`

Describe the ship phase group and list its commands.

Arguments: none.

## doc — Docs and numbers: documentation, tunables, catalogs.

### `wdb doc about`

Describe the doc phase group and list its commands.

Arguments: none.

### `wdb doc changelog`

Changelog mechanics: check entries, derive the next version, assemble a release.

Arguments:

- `action` (positional, str) — What to do: check a change set, derive the next version, or assemble a release.
- `--root` (option, str) — Repo tree to work on (default: this package's checkout).
- `--diff` (option, str) — File holding `git diff --name-status` output for the change set (check only).
- `--range` (option, str) — Git range to diff for the change set, e.g. origin/main...HEAD (check only).
- `--base-ref` (option, str) — Git ref the change set is measured against; base entries and changelog are read from it (check only).
- `--date` (option, str) — Release date for the assembled heading, YYYY-MM-DD (assemble only; default: today).
- `--dry-run` (flag) — Preview the assembled release without writing anything (assemble only).
