# Changelog

Plain semver, this repo's own cadence (see CONVENTIONS.md).

## Unreleased

- `wdb look context <target> [--root <tree>]`: assemble a bounded
  context packet for an area, system, or keyword from a tree's routes,
  codemap, generated catalog, root docs, design docs, and file names.
  The slice.py packet idea as a single command: priority-ordered
  sections, per-section caps, and a ~12 KB packet cap under the
  contract's stdout budget, replacing ~152 KB of manual context
  assembly. Missing sources and unknown targets degrade to a
  plain-words INFO packet, never an error.

## 0.1.0 — 2026-12-07

Foundation scaffold:

- `wdb` CLI skeleton with the five phase groups (look / prove / shot /
  ship / doc) and a built-in `about` command in each, proving dispatch.
- The command registry: every command is defined once (name, group, help,
  args, handler path); the CLI parser is built from it.
- Generators that render the MCP tool list (`generated/mcp_tools.json`)
  and the command catalog (`generated/catalog.md`) from the registry,
  plus a `--check` mode that fails if either is stale.
- The tool-contract kit (`wdbtools.contract`): RESULT-line emission,
  hard stdout budgets (lines and bytes) with overflow to a log file,
  and the exit-code conventions (0 ok / 1 findings / 2 usage).
