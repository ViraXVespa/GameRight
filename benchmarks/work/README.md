# benchmarks/work/ — the suite's work area (never committed)

The benchmark suite is self-contained with this repo (the owner's
architecture ruling, 2026-12-13). Everything the suite needs that is
not committed lives here, under the repo's own root — subject trees,
golden setup snapshots, run state, and the scorer-side key custody
(`scorer-custody/`, GameRight #483) — never scattered across a
machine's home directories.

The contents of this directory (this README excepted) are gitignored
and are state, not source: any clone on any machine grows its own.
The runner derives this root from its own location
(`benchmarks/runner/runner.py`); `--work-root` and
`$GAMERIGHT_BENCH_WORK` override it deliberately.
