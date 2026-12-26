# benchmarks/work/ — the suite's work area

The benchmark suite is self-contained with this repo (the owner's
architecture ruling, 2026-12-13). Everything the suite needs lives
here, under the repo's own root — subject trees, golden setup
snapshots, run state, and the scorer-side key custody
(`scorer-custody/`, GameRight #483) — never scattered across a
machine's home directories.

A run's GameRight install is run state in the same sense: it lives
in the run's own environment, in the run's own area — never in a
venv placed elsewhere on the machine, beside the benchmark
materials or anywhere else (suite README, *The install topology*).

The contents of this directory are gitignored state, not source —
any clone on any machine grows its own. The suite's standing
state (goldens, the attrs adopted tree) stands in the work area
of the suite's standing checkout, on the machine that produced
it; a campaign runs there, or treats every golden as not
standing and re-runs the setups as a new measurement (suite
README, *The setup phase*). The standing checkout is identified
by exactly that: its work area holds the standing state. A
fresh clone's work area starts empty by design — a campaign is
never run from one — **with one exception to the
gitignored rule: the
scorer custody is committed** (the owner's ruling, 2026-12-13: "The
home is committed to the repo, but not included with packaged
GameRight installs"). The keys' home is this repo; they are never
part of a packaged install, and they never live inside a subject
tree or a run tree — that separation is the control #483 exists to
make mechanical.
The runner derives this root from its own location
(`state/benchmarks/runner/runner.py`); `--work-root` and
`$GAMERIGHT_BENCH_WORK` override it deliberately.
