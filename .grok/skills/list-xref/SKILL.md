---
name: list-xref
description: Cross-reference symbols, imports, or strings across GameRight with gameright look xref instead of rg, grep, or git grep.
---

# List cross-references (`gameright look xref`)

Use `gameright look xref` (or its `gameright__*` MCP equivalent) whenever you need every occurrence of a symbol, helper, route key, or string across the repository.

## Commands

- `gameright look xref <symbol>` — search across live code roots (`packages/`).
- `gameright look xref <symbol> --path <dir>` — scope to a specific package, `design/`, `protocol/`, or `tests/`.
- `gameright look func <path> <name>` — inspect one declaration body once located.

## Why

Directory-wide `rg` / `grep` / `git grep` dumps noisy context lines into the session and is blocked by `.grok/hooks/bin/gameright-pretool.py`. `gameright look xref` returns compact, structured file-and-line hits.
