## Affected-test selection: the modes, the run plan, and the declared durations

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
