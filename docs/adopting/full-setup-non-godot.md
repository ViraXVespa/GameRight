## Full setup for a non-Godot (Python-package) project

**The same tier, the other shape.** Everything above is the
full tier written for a Godot game. A project with no engine
— a Python package, the shape this section is written for —
adopts the same tier with the same meaning: complete
incorporation, no partial configuration. What changes is
which pieces exist. The design system, the roadmap, the
tasks, the changelog discipline, and the CI wiring are
engine-free and are adopted wholesale exactly as above. The
pieces that presume a game engine are not silently unmet —
they are **not applicable**, named as such below — and the
one structural move the Godot tier demands, the scripts
move, has a declared stand-in.

This section exists because DepthDriver — a Python package
(the `depthdriver/` package, 164 modules, plus `tools/`,
17 modules) adopting GameRight fully — had no prescribed
shape to adopt to: the full tier as written presumed
`scripts/` and `.gd` files (issue #132). What follows is
the shape it adopts to. attrs, the worked example of
[non-godot.md](../non-godot.md), satisfies it today; the
completion checks at the end were run against both trees
when this section was written.

What full setup adds, concretely, for a Python-package
repo:

- **The docs move; the code does not.** All design docs
  move under `design/` and are routed, and the folder
  split is adopted wholesale — `protocol/` for the working
  rules, `state/` for where the project stands now, the indexes in [doc.md](../doc/design-documentation-system.md#the-design-documentation-system)'s
  shapes, the slim root `AGENTS.md` pointer — exactly as in
  the Godot tier above. The code stays in its packaged
  layout: a Python package's layout is load-bearing (the
  packaging declares the packages; imports resolve by it),
  so no file of code moves to suit the checkers.
- **`code_roots` stands in for the scripts/ move.** The
  tree declares where its code lives — a top-level
  `code_roots` list in `design/routes.yaml` naming the
  package directories (DepthDriver declares its package
  directory and its tools tree) — and the checkers read the
  code there: `doc code-map check`, `prove file-cap`, the
  lint group, and the lookup commands. The declaration is
  this tier's structural commitment, the way the `scripts/`
  move is the Godot tier's: made once, in the open, and the
  tools verify against the real tree from then on.
- **A code map covering every live module** is built from
  the tree and held complete by `doc code-map check` over
  the declared roots' `.py` universe — the full diff: a
  module no row covers is UNMAPPED, a listed file that is
  not there is MISSING, a file in two rows is DUPLICATE.
  Confirm the universe is the project's real one, don't
  assume it: the check's own line reports the live count
  (attrs: 19 of 19 modules under `src/`), and the map's
  rows name paths under the declared roots throughout. A
  PASS over a universe containing none of the project's
  modules is vacuous, and a setup that produces one is
  partial, however green it looks.
- **The roadmap is the project's plan of record.**
  `design/roadmap.yaml` holds the plan — laid down by
  `doc roadmap init`, rendered to `ROADMAP.md`, the README
  block, and the badge — and `doc roadmap check` holds the
  source true while the pre-commit hook keeps the renders
  fresh at commit time and the verify read checks them in
  CI. A project adopting fully plans in it; the
  surface is engine-free and is adopted exactly as a game
  adopts it.
- **The remaining doc surfaces are adopted wholesale**:
  the task files become the project's task record
  (`design/tasks/`, held by `doc task check`), and the
  numbers that live in prose move into the tunables tables
  (`design/tunables*.md`) where the project has numbers
  living in prose — a package with none has nothing to
  move, and that is met, not missing.
- **The changelog discipline is adopted wholesale**, and
  the checks are wired into CI with `gameright setup ci`:
  the workflow it generates carries one job per surface the
  tree actually has — on a Python tree, the changelog,
  roadmap, code-map, contracts, load-graph, tasks, and
  file-cap jobs — and `setup ci --check` holds the
  generated file true against the tree and the GameRight
  that generates it. Releases are cut with `assemble` from then on,
  as in the Godot tier. A tree that wants the whole system
  in one run gets it from `gameright setup starter
  --code-root <dir>` (one flag per code root): the starter
  writes the `code_roots` declaration into its routes
  skeleton itself, generates the roadmap, task, and CI
  surfaces through their owning commands, and finishes by
  running the laid-down tree's own checks — on a tree that
  already has code, its code-map check names the unmapped
  files for the adopter to map, which is the first piece of
  real adoption work, not a starter failure.
- **`prove file-cap` is the size-and-duplication
  discipline**, with the per-type scopes as the package
  tree's honest answer. Declare the tree's types in the
  `file_types` section of `design/routes.yaml` — the
  extensions, and a limit the tree means: the 10,000-byte
  default is a game-script number, and a library's honest
  cap is its own (attrs declares 120,000). The
  duplicate-basename rule counts in the scope the type
  declares; undeclared, a Python type counts duplicates
  per package directory (`dupes: package`), because Python
  resolves modules by dotted path — one `__init__.py` per
  package and a `cli.py` per package are idiomatic, not
  collisions (issue #165). What the rule still catches on a
  package tree is a same-directory collision, which is the
  case that is a real hazard. At the full tier, compliance
  is part of the setup, in the same terms as the Godot
  shape: an over-cap file is split to threshold during the
  setup rather than recorded as a finding and left standing,
  and the code map covers every live module — complete
  mapping, not a subset.

**Not applicable to a non-Godot project** — named, so no
reader counts them as unmet:

- **The `scripts/` move** — replaced by the `code_roots`
  declaration above.
- **`prove script-cap`** — the Godot toolset's cap over
  GDScript; `prove file-cap` is its generic counterpart.
- **The shot protocol** — `shot capture` / `shot flow` /
  `shot gaps`, the `tools/data/` shot set (flow files,
  `states.json`, movies, tutorial shots, the text-size
  contract), and the game-side shot driver. There is no
  engine to pose. A package project's runtime evidence is
  its own test suite, which `prove selftests` runs (the
  `tests/` suite plus any standalone `--selftest` scripts).
- **The runtime gates and the godot-qa checkers**
  (`prove gd-load`, `prove dupes`, `prove unused`) — they
  load and run a Godot project; there is none.
- **The ship group's Godot targets** (the web/Pages export
  and the itch target) — they export Godot builds. A package
  releases through its own packaging, with the changelog
  discipline above as its release record.

**Full setup is done when these results hold** — the
tier's completion checks for a non-Godot project, stated
so the set cannot pass over an empty tree:

- `gameright doc code-map check --root .` PASSes
  non-vacuously: its live-file universe — the `.py` files
  under the declared `code_roots` — contains the project's
  modules (the check's line reports the count; the map's
  rows name paths under those roots), and the diff is
  exact: UNMAPPED, MISSING, and DUPLICATE all zero.
- `gameright prove load-graph --root .` PASSes over the
  whole routed doc set.
- `gameright prove file-cap --root .` PASSes with the
  tree's declared types: no file over its type's cap, and
  no duplicate basename in the scope its type declares.
- `gameright look func <a function name> --root .` finds
  its definition in the declared roots with **default
  paths** — no `--path` override pointing the tool at
  where the code lives. Its sibling `look xref <the same
  name> --root .` finds its hit on the same terms: xref's
  default search paths lead with the declared `code_roots`
  (the content folders `design/` and `data/` stay in the
  set — the declaration governs where the code lives, not
  where the docs live), so the step-2 xref check holds on
  a package tree exactly as it does on a Godot tree.
- The standing surfaces report green together:
  `gameright doc roadmap check --root .` PASSes,
  `gameright doc task check --root .` PASSes,
  `gameright setup ci --check --root .` PASSes against the
  tree and the generating GameRight, and
  `gameright doc changelog next --root .` reads the
  tree's base version and its suggestion — the changelog discipline is live,
  not just filed.

**Payoff:** the full savings, on the layout the project
ships by — context, proof, docs, and evidence all reading
one declared shape, with the checks holding it that way.
**Cost:** the docs restructure and the declarations, done
once, on purpose. No code moves.
