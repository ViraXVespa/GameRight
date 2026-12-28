## Affected-test selection: `gameright prove affected-tests`

Given a change set, select the tests the change actually touches
(issue #844) — the coupled form of the placeholder every coupled
tree carries as its local `tools/affected_tests.py`, whose
answers (one tree's test tree, always-run set and guard registry,
hard-coded) every adopter copies and drifts.

```
gameright prove affected-tests [--root <tree>] [--base <ref> | --files <a,b,...>]
    [--pr] [--all] [--run] [--guard <name> | --guards] [--e2e-needed]
    [--emit-ci <path>] [--suites-out <path>]
    [--misses --failed-suites <a,b,...> [--misses-out <path>]]
```

- **The declaration** is the tree's `design/affected.yaml`, in
  the routes subset shape: `test_roots`, `full_triggers` (paths
  whose change selects the whole suite), `always_run` (tests
  whose verdict depends on the tree as a whole), `no_tests`
  (words and generated surfaces), `e2e` patterns, `guards`
  (each guard's name mapped to the inputs that can stale it),
  and the door keying (issue #1563): `suites` (a test root's
  stated door/job addresses), `paths` (path patterns keyed to
  addresses) and `always_suites` (suites the PR selection
  unions whole). No declaration: the test roots are discovered
  on disk and the standing defaults stand. A declaration that
  cannot be read is refused in plain words, never silently
  defaulted past, and a keying address the routes map does
  not carry is refused the same way.
- **The scope** is the tree's own tests: discovery does not
  claim a `tests` directory inside a nested tree — a subtree
  carrying its own project marks (its own `pyproject.toml` or
  its own `design/` directory) that is not one of the tree's
  packages or the tree root itself. A staged copy of another
  project (a benchmark subject's `tree/`) has its own suite,
  run in its own context; the selection names every nested
  tree it passed over, so the scope stands on its face
  (issue #914).
- **The derivation** is the tree's own import graph: a changed
  module selects the tests that reach it through the graph,
  transitively, and every selected test is named with its
  derivation — the changed file and the import chain reaching
  it — so the selection can be judged, not trusted.
- **The door keying** (issue #1563) answers where the graph
  is silent. Suites are keyed by door/job from the routes
  map: a suite's key is the door(s) `design/routes.yaml`
  joins to its system (its package), derived from the map,
  or the declaration's stated `suites:` addresses where the
  tree states them — each address checked against the map at
  the read, a `door.job` the map does not carry refused. A
  changed file no test imports keys to its doors — by the
  declaration's `paths:` patterns, by its package, by its
  suite — and selects those doors' suites whole: a baseline,
  a rules file or an unimported module earns its door's
  suite instead of the corpus. The root suite keys to no
  door: the map declares it doorless, a verdict on the whole
  tree, and a tree carries it as an `always_suites` entry
  when it wants that verdict on every PR. A file standing
  in a doorless suite keys to that suite itself (issue
  #2007): the root suite's own files — a test the change
  removes, a fixture the suite reads — earn the root suite,
  not the corpus.
- **The removal leg** (issue #2123): a changed path that
  does not stand in the tree is a removal (or a rename
  away), and a deletion's blast radius is its readers —
  who stand on paths the change never touches, so no
  derivation above can see them. The consumer graph
  (`affected/readers`) derives the tests that reach the
  removed surface through the tree's path references (a
  read position: a `read_text` receiver, a read-mode
  `open`, a module loader's argument) and its imports,
  each test named with its chain, and they join the
  selection before the no-tests classes are consulted: a
  removed surface's class is no answer to its readers. A
  removed path no standing file reads derives nothing and
  keeps its standing treatment. Readers standing in
  non-Python text are not derived, and a path merely
  named as data (a declaration's tuple, a surface list)
  is not a read — the boundary stands stated in the
  module.
- **The safe default:** a full trigger, an unmapped path, or
  a code change no test imports and no key of any kind
  reaches selects the whole suite; a new module with no
  test must not pass by running nothing. Words-only changes
  select nothing of their own.
- **The modes** mirror the placeholder's: `--pr` unions the
  always-run set, `--run` runs the selection in the suites'
  own shape — grouped by test root, one fresh unittest child
  per suite directory with that directory on the child's
  path, so a selected test imports exactly as it does in its
  own suite (issue #914) — `--guard`/`--guards` answer the guard gates, `--e2e-needed`
  the e2e gate, and `--emit-ci` writes the generated GitHub
  Actions workflow (the affected job plus one gated job per
  declared guard) an adopter's CI runs instead of a copied
  selector.
- **The run plan** (issue #1563) is the spec the selection
  serves: a pull request runs its partial selection only;
  the full corpus runs on the default branch. The `--pr`
  output states the plan at suite grain — the suites that
  run, the always-run suites named apart — and its
  **precision figure**: the selected suites that touch the
  change (by the pure import reach, kept as the yardstick)
  against the touched suites the plan covers, printed as
  counts in the same bounded lines, so the plan's aim is
  measured on its face. `--suites-out <path>` writes the
  plan's suite directories for a board run to execute —
  this repo's own CI runs exactly that list through its
  aggregated suite runner, so the subset is the ordinary
  path. On the branch, the full run is a **completion
  loop**: a merge landing while a full run runs neither
  interrupts it nor queues its own run — when the run
  completes, it runs once more against the latest head if
  merges landed under it, and not otherwise; at most one
  in flight, at most one owed. And when a full run fails a
  suite the merged range's selection never ran, the miss
  is named a **selection defect** against the keying:
  `--misses --base <last full head> --failed-suites <dirs>`
  reads the range's selection and names the misses, and
  the board files them against the map, not against the
  change that landed — the loop that keeps the keying
  honest.
- **The declared durations** (issues #2050, #2090): the
  aggregated runner orders the suites shortest-first by the
  duration each suite declares in its own pyproject
  (`[tool.gameright] suite_seconds`). The figures were
  re-measured on 2026-12-26 from the board's own logs —
  PR #2089's full run, read whole in GR #2090's per-class
  selection read: 912.2s of suites against 100s declared,
  core alone 623.1s against 7s declared — and each pyproject
  now states its measured figure with that source and date
  beside it, so the next staleness is checkable against the
  record. The same act closed this tree's two widening
  paths in `design/affected.yaml`: `.github/workflows/`
  left `full_triggers` for a `paths:` keying to the prove
  door (a CI-only change runs prove's suites and the
  always-run root suite, its own area, instead of the whole
  corpus), and `.gitattributes` joined `no_tests` beside
  `.gitignore` (merge-time configuration no suite executes
  against; unmapped, one attribute line had widened
  PR #2089's selection to 903 of 903).
- **The sharded suite** (issue #2090): a suite whose
  package declares `[tool.gameright] suite_shards` (with a
  `shard-weights.json` beside the pyproject) runs as that
  many concurrent weighted shards of its own files —
  `gameright.core.suiteshard` deals the files by their
  measured weights (deterministic, union-exact: every file
  in exactly one shard) and runs the shards through the
  same per-suite runner, so the suite's wall is its slowest
  shard's, not its serial mass. The board re-earn
  (`suiteshard --emit-weights-from-board`, issue #2130)
  reprices the tables from the board's own per-shard lines,
  and since issue #2414 (GR #2207's census, stage 6) that
  re-earn runs at the board point: a step before the
  aggregated step re-earns each sharded suite's table in
  the workspace from the newest landed runs' tests-job
  logs through `gameright.core.suiteshardboard`, so every
  deal the board makes is priced by the landed tree's
  record and no branch re-earns a table against a base
  that is about to move; the committed tables stand as the
  seed and the fallback, and a suite no landed log serves
  deals from its standing table, named in the step's
  report. The board's aggregated step
  launches every suite as a concurrent lane — a sharded
  suite through its shards, the rest whole — and replays
  each lane's output in derived order through the same
  dedupe and summary machinery (issue #2173; the serial
  loop the unsharded suites once paid one at a time is
  dealt); the local `--run` deals a
  sharded group through the same partition. The weights
  table is re-earned from a timing run
  (`suiteshard --emit-weights`, shares of the suite's
  measured whole scaled to its declared `suite_seconds`,
  which stays the serial measure). Core declares four
  shards: its 623.1s serial mass becomes a ~163s longest
  pole, inside the card's ≤300s budget for a core-keyed
  change. The root suite declares four the same way
  (issue #2202), its weights in `shard-weights.json` at
  the tree root beside its own pyproject — the last
  serial suite's wall is its slowest shard's too, and
  no suite stands as a lane of one.
- **Standing verdicts** (issue #1652): the tests context
  consumes the selection as its verdict source, and a
  verdict already standing is not re-earned. On a pull
  request this repo's CI reads the composed head before
  the install chain: a commit's verdict stands when a
  settled green `tests` run names the commit itself, when
  its tree is byte-identical to a commit whose verdict
  stands (the byte-identical re-push runs nothing again),
  or when it is a clean composition — a merge introducing
  no content of its own, every path standing exactly as
  one of its two parents held it — of two parents whose
  verdicts stand, read to a bounded depth. A merge-up of
  two settled-green parents is the standing specimen: the
  head carries no content a parent's round did not judge,
  so the context reports in the trivial form (issue
  #1416), the standing sentence on its face, and no suite
  re-runs. Any read that cannot settle the question — a
  parent unjudged, a merge carrying content of its own
  (a spliced resolution is new content, and a side taken
  whole is a composition the parents' verdicts do not
  document), a history past the bounded read — closes the
  road and the selection runs exactly as before: the
  failure mode is a duplicate run, never a missed
  verdict. The full corpus on the default branch is
  untouched — a landing's verdict is earned on main,
  under the completion loop.
- **Standing full verdicts** (issue #2090, act 4): the
  repetition machinery's other direction — a full verdict
  already standing is not re-earned either. On a push or
  a dispatch, the tests job asks before its install chain
  whether a full verdict stands settled for the exact
  tree in front of it: a settled green `tests` verdict
  produced by a push or dispatch run on this very commit,
  or an earlier completed run on the same ref whose
  aggregated step actually ran and passed over a
  byte-identical tree (a run that itself stood down never
  counts, so the chain ends at a run that paid the
  corpus). On a push whose head is a merge, a second road
  is judged after the install chain with the shipped
  derivation: the verdict stands when the merge's second
  parent carries a settled green `tests` verdict, the
  merge's tree is byte-identical to that parent's, and
  the parent's PR selection — re-derived over the
  merge-base — was the whole corpus. A partial selection
  leaves suites no PR ran, and the corpus runs: the
  priced backstop, exactly as designed. The local `--run`
  reads the same standing verdicts for its head on the
  default derivation — a clean tree, one canonical
  check-runs read, never a poll: a full-form verdict
  naming the head stands the run down outright, and a
  PR's verdict stands it down where the PR's merge tree
  is byte-identical to the head's tree and the local
  selection stands inside the PR selection the board
  judged. Every road fails closed — an unreadable board,
  a dirty tree, a moved tree — the run proceeds exactly
  as before and names the read's standing-down in its
  account: a duplicate run, never a missed verdict.
- **The generated workflow carries its provenance:** every
  job it emits installs the latest published gameright at
  run time, names the build it resolved on its face, and
  asks that build whether it carries the selection command
  before running it. A build predating the command stands
  the job down named and green — the installed build, the
  missing command, and the reason on the job's face — and
  the job activates itself on the first run whose installed
  release carries the command (issue #901).
