## The look group's Godot third: `gameright look <scenes|facade|scripts>`

The .tscn/.gd-shaped members of the look find batch (the batch
is introduced in [look.md](../look.md)); they take `--root <tree>`
the same way:

- `scenes` — `.tscn` nodes and attached scripts from scene headers,
  never a scene-body dump. `--path`, `--max-nodes`.
- `facade <path>` — a facade script and its cluster-folder helpers
  (`<stem>/` plus loose `<stem>_*.gd`), by size.
- `scripts` — function inventory per `.gd` file (largest first);
  `--path` names one `.gd` file or a folder of them (default: the
  `scripts/` and `tools/data/` trees), `--top-funcs N` sets the
  largest functions listed per file (default 6), and
  `--names` / `--all-names` are for names only.
