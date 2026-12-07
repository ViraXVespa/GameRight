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

### `wdb prove build`

The one batch gate: import + script-cap + load-graph + gd-load over a Godot project, one verdict.

Arguments:

- `--root` (option, str) — Tree to check (default: this package's checkout).
- `--timeout` (option, int, default 180) — Seconds allowed per Godot run (default 180).
- `--baseline` (option, str) — Also run warnscan against this baseline JSON.
- `--godot` (option, str) — Godot binary to run (default: $GODOT_BIN, a godot on PATH, or the pinned install).

### `wdb prove catalogs`

Check a tree's generated surfaces against the registry and its docs' wdb references against the command list.

Arguments:

- `--root` (option, str) — Tree to check (default: this package's checkout).

### `wdb prove contracts`

Check the command contract: every registered handler resolves and the CLI parser carries every command.

Arguments: none.

### `wdb prove docs-size`

Sweep a tree's docs by size: root, design/, docs/ and skill docs at or over the limit, largest first.

Arguments:

- `--root` (option, str) — Tree to check (default: this package's checkout).
- `--limit` (option, int, default 8000) — Size limit in bytes (default 8000).
- `--all` (flag) — List every doc, not only those at or over the limit.

### `wdb prove gd-load`

Load scripts inside the real Godot project (autoloads present): a parse or compile error fails.

Arguments:

- `--root` (option, str) — Tree to check (default: this package's checkout).
- `--files` (option, str) — Comma/space list of .gd paths to load (default: changed + untracked vs --base).
- `--all` (flag) — Load every live .gd in the project (addons/ excluded).
- `--base` (option, str) — Git ref for the default changed set (default: HEAD).
- `--timeout` (option, int, default 180) — Seconds allowed per Godot run (default 180).
- `--godot` (option, str) — Godot binary to run (default: $GODOT_BIN, a godot on PATH, or the pinned install).

### `wdb prove import`

Headless editor import of a Godot project, then a static load of every live script.

Arguments:

- `--root` (option, str) — Tree to check (default: this package's checkout).
- `--timeout` (option, int, default 180) — Seconds allowed per Godot run (default 180).
- `--no-static` (flag) — Skip the static load of every live script after the import.
- `--godot` (option, str) — Godot binary to run (default: $GODOT_BIN, a godot on PATH, or the pinned install).

### `wdb prove load-graph`

Check design/routes.yaml against the design docs: routed docs exist, design docs are routed.

Arguments:

- `--root` (option, str) — Tree to check (default: this package's checkout).

### `wdb prove prove`

Diff-driven verification: pick the checks a change set needs, run them, one verdict.

Arguments:

- `--root` (option, str) — Tree to check (default: this package's checkout).
- `--range` (option, str) — Git range to prove (e.g. origin/main...HEAD); default: the working tree.
- `--timeout` (option, int, default 120) — Seconds allowed per selftest when selftests are selected (default 120).
- `--gates` (flag) — Also run the Godot-runtime gate gd-load over the changed scripts.

### `wdb prove script-cap`

Check a Godot tree's scripts: duplicate .gd basenames, strays outside scripts/, and the size cap.

Arguments:

- `--root` (option, str) — Tree to check (default: this package's checkout).
- `--limit` (option, int, default 10000) — Size cap in bytes; a script at or over it fails (default 10000).

### `wdb prove selftests`

Run a target repo's own selftests: its unittest suite and its --selftest scripts.

Arguments:

- `--root` (option, str) — Tree to check (default: this package's checkout).
- `--timeout` (option, int, default 120) — Seconds allowed per selftest (default 120).

### `wdb prove smoke`

Run a Godot project's smoke phases: one surface, --mode headless (bot/CI) or display (PC).

Arguments:

- `--root` (option, str) — Tree to check (default: this package's checkout).
- `--phases` (option, str) — Phase numbers, comma list e.g. 1,2,6 (default: the routes.yaml smokes default).
- `--door` (option, str) — Select phases from this routes.yaml door's smokes mapping.
- `--job` (option, str) — Select phases from this routes.yaml door.job's smokes mapping.
- `--mode` (option, str, default headless) — headless: no display (bot/CI). display: real renderer (PC; xvfb-run when no display is live).
- `--timeout` (option, int, default 120) — Seconds allowed per phase (default 120).
- `--godot` (option, str) — Godot binary to run (default: $GODOT_BIN, a godot on PATH, or the pinned install).

### `wdb prove warnscan`

Warning sweep: run a Godot project headless, parse warnings/errors into findings, diff against a baseline.

Arguments:

- `--root` (option, str) — Tree to check (default: this package's checkout).
- `--baseline` (option, str) — Baseline JSON to diff against: any NEW finding fails.
- `--save-baseline` (option, str) — Write the current findings as a baseline JSON here.
- `--timeout` (option, int, default 120) — Seconds allowed per Godot run (default 120).
- `--godot` (option, str) — Godot binary to run (default: $GODOT_BIN, a godot on PATH, or the pinned install).

## shot — Produce evidence: screenshots, bake checks, perf visuals.

### `wdb shot about`

Describe the shot phase group and list its commands.

Arguments: none.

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
