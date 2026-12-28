## Full setup for a non-Godot project: what full setup adds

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
