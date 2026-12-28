## What a project adopts

The generic commands work on a tree through `--root <tree>`,
and what they read is documents, not engine files:

- **`design/`** — `design/routes.yaml` (the doors `look
  route` reads and `prove load-graph` checks), the Markdown
  under `design/` (the sources `look context` assembles
  packets from, alongside the tree's README/CONVENTIONS and
  catalog), `design/code-map.md`, `design/tunables*.md`, and
  `design/tasks/`. [game-setup.md](../game-setup.md) §2 describes
  the same surfaces from a game project's side; they are
  engine-free.
- **A changelog of the project's own** — one entry file per
  change in `changelog/unreleased/`, the version derived from
  the latest release plus pending bumps, CI running
  `gameright doc changelog check` per PR. The scheme is
  specified in [changelog/README.md](../../changelog/README.md)
  and [game-setup.md](../game-setup.md) §3 walks through adopting
  it.
- **`protocol/`** — the project's working rules (procedures,
  checklists, standing discipline), one folder of the
  prescribed layout in
  [doc.md](../doc/design-documentation-system.md#the-design-documentation-system) (carried
  in GameRight 0.1.6 and later; older releases prescribe
  `design/` only). No generic
  command reads it; it is part of the layout a project adopts,
  not a surface the tools consume.
- **`_logs/`** — run logs in the layout `look summary` reads
  back and `doc prune` keeps under a size budget.

A tree that lacks a piece degrades in plain words — INFO with
exit 0, never a stack trace — so a project can adopt the
surfaces one at a time. For an existing project adopting them
incrementally, [adopting.md](../adopting.md) is the step-by-step
path.

Adopting *fully* — every surface, held by the checks — has a
prescribed shape on this path too:
[adopting.md](../adopting/full-setup-non-godot.md#full-setup-for-a-non-godot-python-package-project)
defines the full tier for a Python-package project — the
`code_roots` declaration standing in for any layout move
(a packaged layout is never moved to suit the checkers),
code-map completion over the declared roots' `.py` universe,
file-cap with per-type scopes, the remaining surfaces
restated per surface, and the engine-only pieces (the shot
protocol, `script-cap`, the runtime gates) named not
applicable rather than silently unmet. DepthDriver is the
project whose adoption asked the question (issue #132);
attrs, below, is the worked example that satisfies the tier.

These pages describe the current release; where a page
names a version below, it records when a behaviour arrived,
and the behaviour stands in that version and every later
one.
