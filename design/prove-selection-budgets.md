# The budgets

Status: current plan  
Read when: what a change class may cost, on either path, and how the figures are kept honest

A budget is the wall time a change class may cost, stated against distinct executions ([prove-selection-repetition.md](prove-selection-repetition.md)), and it binds both paths: the board's tests job and a local prove of the same class answer to the same number. On the board the budget prices the suites plus the job chain (checkout, installs, engine fetch); locally it prices the same suites' run — the selection is one, so the bound is one.

## The budgets

| Change class | Budget | What it prices |
|---|---|---|
| Words-only | ≤ 30s | The stood-down job; headroom over its standing form. |
| CI-only | ≤ 240s | Its own area's suites (root + prove) plus the job chain. |
| Single-area, leaf package | ≤ 300s | The area's suites, the always-run root suite, and the job chain. |
| Single-area, core | ≤ 300s | The common figure, not an exception: core's mass is this family's central cure, and its class answers to the same bound as any area. |
| Full change, PR-side | ≤ 300s | The PR runs its selection; the corpus is the backstop's, paid post-merge. |
| Full corpus, post-merge | ≤ 600s | One execution per landing batch — the backstop's whole price. |

## The figures are measurements

The budgets are judged against measured durations, never declared ones. Each suite's duration stands in its own pyproject (`[tool.gameright] suite_seconds`) as a measured figure carrying its source and date; the aggregated run orders its suites by them, and a class's cost is computed from them. A figure found stale against the board's own logs is a defect of this family: it is re-measured from the logs and corrected in place, its provenance restated beside it, so the next staleness is checkable against the record. The declaration's figures are the selection's measurements, kept current — they are how the budgets are judged, never a substitute for them.

## Overruns

A class over budget is a defect of this family, named by its measurement: the landing that finds it states the overage, the suites carrying it, and the cure it grounds. The family's order of work follows the largest measured overage; each cure is judged against these budgets on the live board, across several landings, with no kept check's catches reduced.
