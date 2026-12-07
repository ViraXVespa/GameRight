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
