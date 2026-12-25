## The install topology — the with-arm install belongs to the run

"Installed from PyPI" names where the bytes come from. It does not
say where the install **lives**, whose it is, or what may sit next
to it — and leaving that unsaid is what invalidated the 2026-12-13
run-3 campaign (the operator's diagnosis, recorded on issue #188):
the operator implemented "installed from PyPI" as a virtual
environment placed on the user profile, next to the benchmark
materials and the previous campaigns' environments, and pointed
the job cells at it. In the operator's words: "'Installed from
PyPI' was implemented as a virtual environment I placed on the
profile, next to the benchmark materials, instead of an install
that belongs to the run and nothing else." The package bytes were
PyPI's; the install belonged to no run at all, the cells had
installed nothing, and a cell searching the profile for a file
format met that venv, the old environments, and the parked hold
together. Those cells are not rows. The topology is stated once,
here; every other suite document points at this section instead
of restating it.

- **One install per run, owned by the run.** A run — one setup per
  tier plus the job cells that run from its goldens — executes in
  its own **run environment**, created for that run. The setup
  session installs GameRight into that environment, from PyPI at
  the pinned published version, never from a dev checkout — or,
  when the run's setups stand from an earlier campaign and none
  is re-run, the hub installs the standing goldens' version as
  environment preparation (The setup phase, *The install when a
  setup stands*). That
  install belongs to the run and to nothing else: it is not shared
  with another run, another campaign, or the machine's general
  use, and a venv placed on the user profile beside the benchmark
  materials is not a run's install, even when its bytes came from
  PyPI.
- **Job cells never install.** A job cell receives the `gameright`
  CLI already on PATH, resolving to the run's own install, put
  there by the run's setup — or by the hub's environment
  preparation when the run's setups stand. A cell that finds no CLI, or a CLI
  that resolves anywhere else, does not install one, does not
  substitute another, and does not proceed: the cell is invalid,
  the hub repairs the environment or re-does the setup, and the
  failure is recorded — never worked around inside the cell.
- **check-env verifies the topology, before the prompt.** For the
  with arms, "verified" (Environment control) includes the
  topology: the `gameright` executable on PATH resolves — through
  any symlinks — to a path inside the run's own environment, and
  the version it answers with is the pinned version. A CLI
  resolving to a sibling environment, a system install, or a dev
  checkout fails check-env exactly as a dead MCP surface does:
  the run is repaired and re-checked before the job prompt is
  given, not recorded.
- **Isolation is placement, not vigilance.** While a run is in
  progress it is the only benchmark presence within any cell's
  search reach — everything a cell session can read; on a campaign
  machine, the user profile it searches. No sibling run
  environments, no earlier campaigns' installs, and no parked
  trees or holds sit within that reach: earlier material is
  removed, or moved outside the search reach, before the run's
  cells start. The run's own materials — its staged trees, its
  goldens, and its run environment with its install — live
  together in the run's own area (on a suite machine, the
  benchmark work area, `benchmarks/work/`). A cell that can see
  another run's environment or a parked tree is a contaminated
  cell, however clean its own tree is.

**Creating the run environment — the hub's step, before any
session of the run.** The run environment is a Python virtual
environment the hub creates fresh for the run, at
`benchmarks/work/<subject-id>/run-env/` in the benchmark work
area — created with `python3 -m venv` at that path (the runner derives the work-area root from its own
location; `--work-root` and `$GAMERIGHT_BENCH_WORK` move the
whole area, this environment included). The hub dispatches the
setup session — and later every with-arm job cell of the run —
with that environment activated: its scripts directory (`bin/`,
or `Scripts/` on Windows) prepended to the session's PATH, so
the session's `python` and `pip` are the environment's. That
activation is the whole mechanism: the setup session's install
lands in the run environment because that is the only Python it
can reach, a job cell inherits the install because it is
dispatched the same way, and the check-env rule above is how
the hub proves the placement before any prompt is given. The
environment starts with no GameRight in it — that is what "the
session starts without GameRight installed" means mechanically
— and it serves this run alone: kept with the run's recorded
state or removed when the run is retired, never reused by
another run, and never left where a later run's cells can see
it (the isolation rule above). WITHOUT cells are dispatched
**without** the run environment activated — their environment
is the machine's plain one, and check-env's absence assertions
are read there.
