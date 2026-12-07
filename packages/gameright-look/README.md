# gameright-look

The generic half of the look toolset of [GameRight](../../README.md):
the engine-free find/context commands, extracted from the original
`wdbtools` package (GameRight reorganization, step 4). It stands on
[gameright-core](../gameright-core) and registers its commands through
core's federated `gameright.commands` entry point, exactly as a
third-party toolset would; installing only gameright-core yields a
working CLI without this group.

- `gameright.look.look` — the find batch: `gameright look xref`
  (text search, index-first), `look func` (one GDScript or Python
  declaration), `look route` (routes.yaml door/job cards),
  `look stat` (file shape without a body dump), and `look changed`
  (git-changed paths with sizes). The builders are pure; the shared
  helpers live in `gameright.core.found`.
- `gameright.look.context` — `gameright look context`: assemble a
  bounded context packet for an area, system, or keyword from a
  tree's declared sources.
- `gameright look summary` is defined here too; its handler is
  gameright-core's session module (the run-log machinery moved to
  core in step 4.0, since `doc prune` needs it as well).

The look group is split until step 5: its Godot third — `look
scenes`, `look facade`, `look scripts`, the .tscn/.gd-shaped
lookups — stays in the root distribution's `wdbtools.look` and
moves to the Godot toolset from there. Neither half imports the
other; both stand on gameright-core alone.
