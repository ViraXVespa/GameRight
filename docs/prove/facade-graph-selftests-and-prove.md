## The facade-graph and selftests checks, and diff-driven prove

- `facade-graph` — the dependency graph of a tree's Python,
  judged in the units the tree's facade discipline actually
  ships (issue #1406). A per-module reachability read misjudges
  a split surface both ways: a piece imported only by its
  facade looks like a leaf, and — the failure that commissioned
  this check, from an early size sweep — connectivity alone
  certifies a wired-but-bloated whole as clean, because in a
  facade/registry tree everything is connected by construction.
  So the graph forms *units* first: a module whose every
  non-test importer is one front door (or another member of
  that door's unit, transitively) is a piece of that door, and
  the unit — facade plus pieces — is what gets a verdict. A
  module imported by two unrelated modules is a shared library
  and stands as its own unit; a package's `__init__` fronts its
  submodules by the same rule. Edges are imports plus *string
  edges*: a string literal naming a tree module, or a
  `module:attr` handler string, wires its target the way the
  registry wires command modules — a module can be fully live
  with no import edge pointing at it. Roots are the declared
  entry points (every `pyproject.toml`'s scripts and entry
  points), `__main__` modules and modules carrying a `__main__`
  guard, and the tree's test modules as test roots. Verdicts
  are per unit: `live` (a non-test root reaches it by imports),
  `string-reached` (only string edges reach it — reported,
  never dead), `test-only`, and `dead`; the check FAILs only on
  a dead unit. The read is served in three forms (issue #2717):
  the default is the summary — the verdict counts, the shape
  totals, and the dead set named in one line when any stand;
  naming one unit (its door, or any member module) serves that
  unit's whole read with its adjoining units' verdicts; and
  `--all` serves the whole graph, every unit's lines and shape
  reads — the population read. Beside the verdicts, each facade unit
  gets the shape reads a honing pass acts on — reported, not
  failed: `layered` (a piece that itself fronts further pieces
  inside the unit, the chain named), `hollow` (a piece defining
  no top-level names — a pure re-export layer), `duplicated`
  (normalized code blocks repeated inside the unit, scored at
  the repeated-block floor the Godot dupes judge uses), and
  `parallel` (function families sharing a name suffix across
  differing prefixes — one protocol implemented several times
  side by side — with the lines beyond the largest
  implementation stated beside the verbatim figure, the two
  never merged). The universe is the tree's declared
  `code_roots`, the same one file-cap judges; a tree with no
  Python under them is INFO. The check is a sweep instrument,
  invoked directly like the Godot dupes/unused judges; it is
  not part of the diff-driven umbrella's selection.
- `selftests` — run a target repo's own selftests: its `tests/`
  unittest suite plus any standalone `--selftest` scripts. A script
  declares itself with a `# gameright: selftest` comment line, which
  discovery reads directly; undeclared scripts are still found by
  the older flag-and-guard inference, so an undeclared tree's
  selftests keep running. A selftest declares its verdict with a
  `RESULT PASS` / `RESULT FAIL` / `RESULT SKIP` line, and the
  classifier reads declarations, not output shapes: a declared
  verdict rules (a `RESULT FAIL` at exit 0 is a failure), a suite
  that cannot start for a missing module is a SKIP, and output with
  no declaration the classifier can read fails in plain words as
  unclassifiable instead of being guessed at. Whether a missing
  executable is optional only the suite knows, so a suite that may
  skip for one declares `RESULT SKIP` itself. A sweep that
  changes the working tree fails. The dirty-tree guard reads git
  status, so it can only run in a git working tree — outside one the
  sweep says so in its result (`tree_guard=none`) instead of passing
  as if the guard had run.
- `prove` — diff-driven verification (the demo's `prove`): read the
  change set from git (the working tree, or `--range`), select the
  checks it needs — `.gd` → script-cap, a configured file type's
  extensions → file-cap (the `.gd` overlap stays script-cap's
  when the Godot toolset is installed; file-cap covers the rest),
  design/docs → load-graph + docs-size, `.py` → selftests (plus
  contracts/catalogs in a tools-shaped tree) — run them, and
  report one verdict. `--gates`
  adds the runtime gate below (gd-load) when scripts change.

  Among the selected checks are the diff-semantic detectors
  (issue #546) — the demo's prove judged the diff itself, and
  these are those judgements as checks, each reading its
  evidence from the diff and the tree, never from the change's
  prose about itself. They are umbrella-only (no standalone
  command), selected on the change set's own shape: any change
  selects `diff-drift`, a code change selects `diff-claim`, a
  `.py` change selects `diff-stale`.

  - `diff-drift` — what the diff removed that a surviving file
    still names: a deleted or renamed-away path, a function
    defined nowhere in the new tree, an argparse flag, a JSON
    data key — each finding cites the naming site and its line.
    Files under a `changelog` or `archives` directory are not
    scanned for surviving names (the historical record naming
    a removed thing is the record doing its job), and a naming
    the tree knows is deliberate is confessed in the ruleset
    (the diff-drift entry's `allow` list, below).
  - `diff-claim` — a comment or docstring line the change adds,
    in a code file, naming a module (a snake_case stem of a
    `.py` file in the tree) the diff did not touch: the comment
    claims a relationship the change does not have.
  - `diff-stale` — a module whose docstring or help text
    changed, and an untouched dependent that describes it
    repeating a distinctive token of the new prose in a
    paragraph naming the module: the dependent's description
    may now be stale, and the diff did not update it. The
    baselines' machinery record stands outside the judged
    text (issue #1873): files under a `baseline-records`
    directory are the ratchet's own record — their raise
    reasons quote the tokens of the growth they bank, by
    design — judged by the baselines judge's own currency,
    never prose standing for a reader, so a token they
    quote is not a dependent repeating it.
