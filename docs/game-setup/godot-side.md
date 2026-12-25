## 4. The Godot side

- **The shot protocol is the game's to implement.**
  `gameright shot capture` and `gameright shot flow` launch
  Godot with `--gameright-shot-*` user args; the game's own
  shot driver parses them, poses the camera, runs flow steps,
  writes the PNG to the `--gameright-shot-out=` path, and
  prints `SHOT:` mark lines — the run passes only on no
  timeout, no error lines, a sane PNG size band, and exit code
  0. The full flag family (including `--gameright-shot-dpr=`,
  which the game's UI text layer reads during shot runs) is
  listed in the [godot-shot page](../godot-shot.md) and the
  toolset's package README. There is no compatibility
  spelling: a new game implements `--gameright-shot-*` from
  the start. One clause of that protocol binds movie runs in
  particular: when `--gameright-shot-movie=1` arrives, the
  driver leaves the booted scenario scene sitting in the
  root viewport as the tree's current scene for the entire
  recording, instead of lifting it into a capture viewport
  the way stills are framed — a lifted scene stops being
  `current_scene`, and gameplay logic gated on that scene
  (an automated playtest waiting for the dungeon, in the
  field report behind #389) then never wakes up.
- **The gates run against the real project.** The runtime
  gates (`gameright prove gd-load`, `import`, `smoke`,
  `warnscan`, `build`) need a Godot binary and a tree with a
  `project.godot`; without either they degrade to INFO.
  `gameright prove script-cap` expects the project's live
  GDScript under `scripts/` (`tools/` and `addons/` excepted),
  and the godot-qa checkers default to the same layout
  (`scripts/`, `tools/data/`) — a different layout is
  configuration for the kit, not code. See [godot.md](../godot.md).
- **The lint writers work on the tree in place**, with
  refusal-before-write safety and rollback; `gameright lint
  move` additionally expects git, and leaves its run report
  under `_logs/move-cluster/`.
