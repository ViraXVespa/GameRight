# Refactor recipe

Status: current plan
Read when: splitting a Python module or test file; extracting a shared helper; relocating a module or moving code between packages

Grok Bot uses this recipe on maintenance and refactor work; other sessions open it when splitting or extracting code. Feature work inside a single system is not a refactor.

## Core rules

- **Behavior-neutral.** A refactor changes structure, ownership, or placement — never runtime behavior, CLI flags, exit codes, JSON schemas, or public entry points.
- **One cause per commit.** Separate renames/moves from splits, and separate refactors from behavioral fixes.
- **Keep public imports intact.** Re-export moved symbols from the original facade module when external callers or tests import from it.
- **Single-concern modules.** Split along natural responsibility seams (parsing, validation, rendering, I/O, CLI wiring), never by arbitrary line counts or numbered chunks unless a mechanical split is already established for that package.
- **Update the map in the same change.** When files move or split, update `design/code-map.md`, affected test imports, and any `design/routes.yaml` references in the same commit.

## Splitting a Python module

1. Inspect callers first with `gameright look xref <symbol>` and `gameright look func <path> <name>`.
2. Turn a growing module `foo.py` into a thin facade `foo.py` (or package `foo/__init__.py`) plus cohesive submodules under `foo/`.
3. Move pure helpers and data models first; keep CLI/MCP wiring thin at the facade boundary.
4. Run the package's unit tests and `gameright doc code-map check` once the whole cluster is in place.

## Relocating or extracting shared code

- Extract a helper only when two or more live callers share the same shape; do not invent speculative abstractions.
- Cross-package helpers belong in `gameright-core` only when genuinely shared across toolsets; otherwise keep them inside the owning package.
- Run `gameright prove load-graph`, `gameright doc code-map check`, and targeted `pytest` suites before committing.
