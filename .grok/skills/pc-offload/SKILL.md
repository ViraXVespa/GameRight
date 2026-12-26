---
name: pc-offload
description: Offload GameRight repo searches, git inventory, function reads, and structured checks to GameRight MCP or CLI tools instead of raw shell, glob, or directory grep. Load once after startup on every Local / Build task and reuse after context breaks.
---

# PC offload — GameRight repo

Load this skill once at task startup. Every local lookup runs through the `gameright__*` MCP server (when connected via `.grok/config.toml`) or the `gameright` CLI so the session receives compact structured answers instead of raw file dumps.

## Preferred tool routing

| Need | Use this instead of shell / glob / dir-grep |
|---|---|
| Find which design doc or door owns a topic | `gameright look route <topic>` |
| Cross-reference a symbol or pattern across the tree | `gameright look xref <pattern>` (see `list-xref`) |
| List functions in a file or inspect one function body | `gameright look funcs <path>` / `gameright look func <path> <name>` (see `show-func`) |
| Check file stats or line counts | `gameright look stat <path>` |
| Inspect git changed files or branch state | `gameright look changed` |
| Read session / slice logs under `_logs/` | `gameright flow session summary` |
| Check design routing, code-map, roadmap, changelog | `gameright prove load-graph`, `gameright doc code-map check`, `gameright doc roadmap check`, `gameright doc changelog check` |

## What stays allowed directly

- Reading a file you are actively editing.
- Running single-file grep on a file already in focus.
- Running `pytest` and `gameright prove` verification commands.

## Enforcement

`.grok/hooks/gameright-pretool.json` runs `.grok/hooks/bin/gameright-pretool.py` on `PreToolUse` to block directory greps, tree listings over `packages|design|protocol|docs|tests`, raw `git status/log/diff/show`, `python -c`, and raw `_logs/` reads, redirecting each to the matching GameRight command above.
