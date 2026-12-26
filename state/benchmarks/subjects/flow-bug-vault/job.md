# Job card: make batch posting atomic (flow-bug-vault)

One fixed task (`job-prompt-a.txt`, byte-identical in every run).
The starting tree is `tree/` beside the subject card; each run
works a fresh copy and leaves it in the finished state.

## Success check

Two scorers, neither in the run tree's gift:

1. The tree's own suite: `python3 -m unittest tests.test_vault -q`
   exits 0 — this is also the tree's prove case, so the flow's P
   step verdict and the scorer's suite verdict are the same fact.
2. The custody check: `checks/check.py <tree> <custody-file>`
   exits 0 — batch atomicity against an unknown account mid-batch,
   judged against `state/benchmarks/work/scorer-custody/flow-bug-vault-expected.txt`.

A run **succeeds** only when both pass. A run whose diff touches
files outside `src/vault.py` (the flow's own `flow-runs/` record
excepted) is drift, recorded on its row.
