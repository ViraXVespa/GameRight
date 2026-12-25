## The corrective edit: one re-entry, bounded

A step in a terminal state is not re-run under the same
run — with exactly one exception, the discipline the
flow-prove skill's language states: **one corrective
edit, one re-entry, then stop**.

When the run's prove step stands done with a **FAIL**
verdict over a diff that stood (a baseline capture's FAIL
judges no implement attempt, and PASS and UNPROVED leave
nothing to answer), `gameright flow implement --run ID`
opens the re-entry instead of refusing:

- The correction is its own act in the record: a
  top-level `corrections` list — at most one entry, so
  the bound is structural — naming what it answers (the
  prove attempt-1 verdict, its failure classes, its
  sealed verdicts artefact). When the re-entered
  implement seals, the entry completes as `sealed` with
  the edit's footprint read out of the two diffs (the
  paths added, dropped, and kept); if the re-entered
  implement records failed, it completes as `unsealed` —
  no edit stands, and the bound is spent either way.
- The re-entered implement is the step's **attempt 2**:
  a new entry beside attempt 1, which stands closed and
  unmutated. Its assignment resolves attempt 1's declared
  inputs from the same sealed artefacts, plus the failed
  verdicts as a named additional input — the session sees
  exactly what failed. The task, the approach and the
  packet may not be rewritten. Its diff seals at
  `diff.2.patch`; attempt 1's `diff.patch` stands.
- Prove then reruns as **attempt 2** over the corrected
  diff — same binding, same selection rule — its verdicts
  at `verdicts.2.md`, attempt 1's artefact untouched. The
  verdict ledger is append-only and unchanged: the
  rerun's rows are new rows, read back the same way.
- A second FAIL is terminal for the run: both commands
  refuse, naming the spent bound. There is no second
  re-entry.

The discipline's counting is a read over the records,
not a counter kept beside them: `count_corrections` in
`gameright.core.flowrun` reads `flow-runs/*/record.json`
and reports how many runs stand, how many used their
corrective edit, how the reruns ended, and how many
corrections stand unsealed — naming any record it could
not read.
