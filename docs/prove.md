# gameright-prove — the static checks, generic half

Part of [GameRight](../README.md). The prove group is the
verification surface: checks that say, in the shared RESULT
grammar, whether a tree is as it claims to be. This page covers
the generic half — `gameright-prove` (PyPI), the engine-free
static checks plus the diff-driven umbrella. The group's Godot
half (`gameright prove script-cap`, the runtime gates, and the
godot-qa bridges) ships in the Godot toolset and is covered in
[godot.md](godot.md); `gameright prove deps` is core's and is
covered in [core.md](core.md) and [setup.md](setup.md).

## The prove static checks: `gameright prove <contracts|catalogs|load-graph|docs-size|selftests|prove>`

The first batch of the prove group: the demo's `check.py` static checks
rebuilt as one verification surface. Each takes `--root <tree>` the
same way (default: this package's checkout) and speaks the same RESULT
grammar; a tree that legitimately lacks the thing being checked
degrades to a plain-words INFO result with exit 0, and a real violation
is FAIL with exit 1.

```
gameright prove prove --range origin/main...HEAD --root ~/path/to/game-repo
```

- `contracts` — the CLI contract (the demo's `tool-cli`): every
  registered command's handler resolves, the CLI parser carries every
  command, MCP tool names are unique. Checks this repo's own registry,
  so it takes no `--root`.
- `catalogs` — catalog vs definitions (the demo's `tool-docs`): a
  tree's `generated/` surfaces match the registry, and every
  `gameright <group> <name>` reference in its docs names a real command.
- `load-graph` — `design/routes.yaml` vs the design docs: every doc
  routes names exists, and every design doc is routed (changelog, refs,
  and tasks folders exempt).
- `docs-size` — the doc size sweep: root, `design/`, `docs/`, and
  skill docs at or over `--limit` bytes (default 8000), largest first;
  `--all` lists everything. A listing, so its result is INFO.
- `selftests` — run a target repo's own selftests: its `tests/`
  unittest suite plus any standalone `--selftest` scripts. A missing
  optional executable or module is a SKIP, never a FAIL; a sweep that
  changes the working tree fails. The dirty-tree guard reads git
  status, so it can only run in a git working tree — outside one the
  sweep says so in its result (`tree_guard=none`) instead of passing
  as if the guard had run.
- `prove` — diff-driven verification (the demo's `prove`): read the
  change set from git (the working tree, or `--range`), select the
  checks it needs — `.gd` → script-cap, design/docs → load-graph +
  docs-size, `.py` → selftests (plus contracts/catalogs in a
  tools-shaped tree) — run them, and report one verdict. `--gates`
  adds the runtime gate below (gd-load) when scripts change.
