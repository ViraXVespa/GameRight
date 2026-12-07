# Command catalog

Generated from the command registry by `python -m wdbtools.generate`.
Do not edit by hand; change the definition and regenerate.

## look — Find things: lookups, summaries, route cards (read-only).

### `wdb look about`

Describe the look phase group and list its commands.

Arguments:

- `--verbose` (flag) — Also show each command's handler path.

### `wdb look context`

Assemble a bounded context packet for an area, system, or keyword.

Arguments:

- `target` (positional, str) — Area, system, or keyword to assemble context for.
- `--root` (option, str) — Tree to read routes, codemap, and docs from (default: this package's checkout).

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
