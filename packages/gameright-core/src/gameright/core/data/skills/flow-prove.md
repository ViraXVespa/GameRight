# Prove — the harness step, run by its command
Skill: flow-prove
Version: 3
Applies when: a flow declaration's prove step names this language — the harness step that judges the diff (impl: prove-cases, or the interim prove-umbrella)
Summary: The prove step is machinery: `gameright flow prove` selects, runs, judges and records. The agent's part is to invoke it, read its verdicts whole, and supply the one judgement in its loop — the corrective edit, which is the implement step's.

Address: this step stands at `flow.run` — resolve it with `gameright look route --job flow.run` and read the manual it names; the selection the command makes among cases stands at `prove.selection`.

The prove step is a harness step: its verdicts come from the judging harness, so they stay comparable and stamped. The step's discipline is the command's contract, stated here so the declaration's language names what runs; the prose carries no procedure the command performs.

1. Run the step: `gameright flow prove` over the run. Selection is the command's — the cases the run's diff routes to, over the tree's declared and derived case universe; with no diff standing, the run is a baseline capture over every live case. Under the interim prove-umbrella binding the command composes the umbrella's verdict with the landing check at the finish, each half standing on the record. The record names which binding ran.
2. Read the verdicts artefact whole: every case's verdict with its judge stamp, read back from the verdict ledger, the coverage read's four zeros, and the outcome word — PASS, FAIL with its failure classes, or UNPROVED when nothing was judged. A gate that never ran stands as skipped with its why; a gate that ran red stands red. Neither is ever dressed as a pass, and unread errors are not called harmless.
3. The one judgement in the loop is not the prove step's: on a FAIL verdict the run admits one corrective edit — an implement re-entry the record names as prove-driven — and the command reruns over the re-entered diff. What the edit changes is the implement step's judgement, taken from the failed verdicts; the prove step borrows it and supplies none of its own.
4. The bound is the command's, not a resolve: one re-entry, one rerun. Still red, the run is terminal — stop and report where the record lives. No silent loops, and no second edit under the same run.
