---
name: show-func
description: Inspect individual function bodies and file stats in GameRight with gameright look func / scripts / stat instead of reading whole files.
---

# Show function outline or body (`gameright look func`)

Use `gameright look` to inspect Python modules in `packages/` and `tests/` without loading entire files into context.

## Commands

- `gameright look scripts` — inventory functions across scripts without dumping whole files.
- `gameright look func <path> <name>` — print only the named function or method body.
- `gameright look stat <path>` — check line count, byte count, and top-level structure.

## Workflow

1. Use `gameright look xref <name>` or `gameright look stat <path>` first to locate the file and symbol.
2. Call `gameright look func <path> <name>` to read only the function you need.
3. Read the full file only when you are about to edit it directly.
