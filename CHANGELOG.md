# Changelog

Plain semver, this repo's own cadence (see CONVENTIONS.md).

Pending changes are not written here. Each change carries one entry
file in `changelog/unreleased/`, and a release assembles the pending
entries into this file under the new version's heading. The format
and mechanics are documented in `changelog/README.md`; the tooling is
`wdb doc changelog`.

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
