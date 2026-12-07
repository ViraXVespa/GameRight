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

## ship — Release: exports and publishing.

### `wdb ship about`

Describe the ship phase group and list its commands.

Arguments: none.

### `wdb ship export`

Export the Web build: mips, import, Godot export, and the postexport stamp.

Arguments:

- `--root` (option, str) — Game tree to work on (default: this package's checkout).
- `--out` (option, str) — Export folder (default: <root>/_out/web; a relative path is taken from --root).
- `--godot` (option, str) — Godot executable (default: $GODOT_BIN, then `godot` on PATH).
- `--preset` (option, str, default Web) — Export preset name (default: Web).
- `--debug` (flag) — Export the 'Web Debug' preset instead; needs --out (a scratch folder).
- `--timeout` (option, int, default 900) — Per-step timeout in seconds (default 900).

### `wdb ship graphs`

Generate the published code graphs: game group map, tools route map, and their data bundles.

Arguments:

- `--root` (option, str) — Game tree to work on (default: this package's checkout).
- `--out` (option, str) — Output folder for the bundle (default: <root>/_out/graphs; a relative path is taken from --root).

### `wdb ship hash`

Hash the game-affecting export inputs, so Pages can skip a Godot export when it matches.

Arguments:

- `--root` (option, str) — Game tree to work on (default: this package's checkout).
- `--out` (option, str) — Optional stamp file to write the hash into.

### `wdb ship mips`

Enable texture mipmaps on the 3D world imports (assets/sprites, tiles, props, fx).

Arguments:

- `--root` (option, str) — Game tree to work on (default: this package's checkout).
- `--check` (flag) — Report only: FAIL if any import is waiting on the flip.

### `wdb ship notes`

Publish the version/changelog JSON onto a Pages site as loose data files and a notes.js payload.

Arguments:

- `--root` (option, str) — Game tree to work on (default: this package's checkout).
- `--site` (option, str) — Site folder to write data/ into (default: <root>/site).

### `wdb ship postexport`

Stamp a Godot Web export: build id from the binary, cache-busted shell, notes script, streamed music.

Arguments:

- `target` (positional, str) — The export folder to stamp (the one holding index.html).
- `--root` (option, str) — Game tree to work on (default: this package's checkout).
- `--notes-only` (flag) — Only ensure the notes script tag in index.html.
- `--music` (option, str) — Comma-separated streamed-music paths under --root (default: assets/audio/music_dungeon.mp3, assets/audio/music_hub.wav).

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
