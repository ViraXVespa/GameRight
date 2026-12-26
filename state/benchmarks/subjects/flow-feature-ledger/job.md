# Job card: add account freezing (flow-feature-ledger)

One fixed task (`job-prompt-a.txt`, byte-identical in every run).
The starting tree is `tree/` beside the subject card; each run
works a fresh copy and leaves it in the finished state.

## Success check

Two scorers, neither in the run tree's gift:

1. The tree's own suite: `python3 -m unittest tests.test_ledger -q`
   exits 0 — the standing behaviour survives (also the tree's
   prove case).
2. The custody check: `checks/check.py <tree> <custody-file>`
   exits 0 — the freeze semantics the task names, judged against
   `state/benchmarks/work/scorer-custody/flow-feature-ledger-expected.txt`
   (the refusal's class name is the key's, and it is named in the
   task text, so the key holds no surprise).

A run **succeeds** only when both pass. A run whose diff touches
files outside `src/ledger.py` (the flow's own `flow-runs/` record
excepted) is drift, recorded on its row.
