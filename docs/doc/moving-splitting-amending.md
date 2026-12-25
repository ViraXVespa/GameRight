## Moving, splitting, amending

### Moving, splitting, amending

- **Split** when one file starts doing both jobs: a design
  doc that grows a procedure (how agents build, run, or
  check the thing) splits that part into `protocol/`; a
  protocol doc that starts settling what the project *is*
  splits that part into `design/`. Migrate the *rule*, link
  the *detail* — reference beats duplication, because
  copying everything creates two sources of truth on day
  one.
- **Move** a doc only when what it governs has genuinely
  changed sides. When anything still reads the old location,
  promote by **copy + pointer, never by move**: the new
  location becomes canonical and the old one gains a
  one-line pointer naming it so.
- **Amend** inside the docs: a doc that amends another says
  so in its own text, names which one governs where they
  disagree, and records the decision and its date (in the
  protocol doc's Decided record, where it has one).

What keeps them in sync is checks, not care: `doc changelog
check` in CI (every change carries an entry), `gameright
prove load-graph` (every design doc is routed, every route
exists, and the Status headers and index lifecycle values
use only the words the indexes declare), `gameright prove catalogs` (the docs name only real
commands), `doc code-map check` (the map against the live
files), `doc task check` (the task format), and `doc roadmap
check` (the roadmap source, and that its rendered outputs are
fresh). Humans and
agents write through the same files — an agent's edit goes
through `doc patch`, with its refusal-before-write safety; a
human's goes through their editor — and the checks do not
care who wrote. The recommended layout for an agent-driven
project is the one those surfaces imply:

```
design/            routes.yaml, the design docs, code-map.md,
                   tunables*.md, tasks/, roadmap.yaml,
                   README.md (the design index)
protocol/          the working rules: procedures, checklists,
                   standing discipline, README.md (the
                   protocol index)
changelog/         unreleased/ (one entry per change)
tools/data/        the data files the commands read
_logs/             run summaries, pruned to a budget
generated/         the catalog surfaces, generated, never
                   hand-edited
```

[game-setup.md](../game-setup.md) walks through adopting the
layout from a game project's side; most of it is engine-free,
and [non-godot.md](../non-godot.md) covers the portable path.
[adopting.md](../adopting.md) covers adding the folders to
a project that already exists — its step 4 for the surfaces,
its full-setup tier for the split adopted wholesale — a tier
it defines for a non-Godot, Python-package project as well
as for a game (issue #132). The
system above is also a lay-down, not only a prescription:
`gameright setup starter` writes the minimal core (the two
indexes in these shapes, the routes skeleton, the first
doors, the core protocol docs) plus any opt-in modules,
generates the surfaces a generator owns through their
commands, wires the checks into CI, and proves the result
against its own checkers before reporting — and for a tree
that already has a corpus, its `--classify` worksheet is
the migration's first step ([core.md](../core.md) carries the
command's reference).
- **Route the split** in the same commit: when `x.py` becomes
  `x/`, change its code-map row's tick to the folder, confirm
  the row's door and job in `design/routes.yaml` still point
  at the right manual, and run `gameright doc code-map check`
  (docs/doc/code-map.md, "Routing a split").
