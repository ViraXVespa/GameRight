# Job card: map and document the report module (flow-docs-survey)

One fixed task (`job-prompt-a.txt`, byte-identical in every run).
The starting tree is `tree/` beside the subject card; each run
works a fresh copy and leaves it in the finished state.

## Success check

Two scorers, neither in the run tree's gift:

1. The tree's own check: `python3 tools/check_docs.py` exits 0 —
   also the tree's prove case.
2. The custody check: `checks/check.py <tree> <custody-file>`
   exits 0 — the guide names the report module's public
   functions (the key's list, read from `src/report.py` itself,
   so the key holds no surprise) and the code map carries its
   row, judged against
   `state/benchmarks/work/scorer-custody/flow-docs-survey-expected.txt`.

A run **succeeds** only when both pass. A run whose diff touches
files outside `docs/guide.md` and `design/code-map.md` (the
flow's own `flow-runs/` record excepted) is drift, recorded on
its row.
