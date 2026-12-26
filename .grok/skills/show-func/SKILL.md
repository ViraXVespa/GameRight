---
name: show-func
description: Inspect function outlines and individual function bodies in GameRight with gameright look funcs / func / stat instead of reading whole files.
---

# Show function outline or body (`gameright look func`)

Use `gameright look` to inspect Python modules in `packages/` and `tests/` without loading entire files into context.

## Commands

- `gameright look funcs <path>` — list every function and method in the file with line ranges.
- `gameright look func <path> <name>` — print only the named function or method body.
- `gameright look stat <path>` — check line count, byte count, and top-level structure.

## Workflow

1. Call `gameright look funcs <path>` first to locate the exact symbol name.
2. Call `gameright look func <path> <name>` to read only the function you need.
3. Read the full file only when you are about to edit it directly.
