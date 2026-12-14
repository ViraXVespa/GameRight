# Prove — the harness step's discipline
Skill: flow-prove
Version: 1
Applies when: a flow declaration's prove step names this language — the harness step that judges the diff (impl: prove-cases, or the interim prove-umbrella)
Summary: What the prove step owes the run: selection by the change, the cheapest check that would fail, one corrective edit and one rerun, then stop and report.

The prove step is a harness step: its verdicts come from the judging harness, so they stay comparable and stamped. This language states the discipline the registered implementations are held to; it does not replace them.

1. Select by the change: the cases the diff touches (prove-cases, over the tree's declared cases and their routing), or — under the interim binding — the prove umbrella over the tree's ruleset plus the landing check at the finish. The record names which binding ran.
2. Run the cheapest check that would fail if the outcome were wrong. Read each run's result once, in full; do not call unread errors harmless.
3. A failed or stale baseline is not evidence: fix the cause and capture again.
4. One corrective edit — an implement re-entry the record names as prove-driven — and one rerun. Still red: stop and report where the log lives. No silent loops.
5. Produce the verdicts artefact: every case's verdict with its judge stamp, the failures preserved in the step's own words. A gate that never ran is recorded as skipped, with why; a gate that ran red is recorded as red. Neither is ever dressed as a pass.
