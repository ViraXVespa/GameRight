# Repetition

Status: current plan  
Read when: what counts as a repeated execution, the roads that refuse it, and the one repetition the design prices

## The definition

A repeated execution of an unchanged selection on an unchanged head is cost with no catch value: the second run can catch nothing the first did not already judge. This family's measure therefore counts **distinct executions per change**, and its budgets ([prove-selection-budgets.md](prove-selection-budgets.md)) are stated against distinct executions — a change whose selection runs twice pays the repetition as a defect of this family, whatever either run's duration says.

## The roads that refuse it

- **Standing verdicts, on the PR path.** A commit's verdict stands when a settled green run names the commit itself; when its tree is byte-identical to a commit whose verdict stands (the byte-identical re-push runs nothing again); or when it is a clean composition — a merge introducing no content of its own, every path standing exactly as one of its two parents held it — of two parents whose verdicts stand. The head then reports in the trivial form and no suite re-runs. Any read that cannot settle the question closes the road and the selection runs exactly as before: the failure mode is a duplicate run, never a missed verdict.
- **The merge-up road, on the PR path.** A verdict also stands in part. When a pull request's head is a merge-up of the base into the branch — a two-parent merge whose second parent stands on the base and whose first parent is the head the pull request's last settled green run judged, that run's aggregated step having actually run and passed — the judged tree differs from the tree that verdict judged only by the landed changes: what the merge-up brought in, resolution content included, unioned with everything the base landed since the branch forked, both read from the actual commits. The derivation over that set names the suites the new run re-earns; every other suite's verdict stands inherited from the prior run over inputs the landed changes do not touch. A prior verdict earned by a run that itself stood down carries nothing to inherit, and the road does not hunt older heads. Any read that cannot settle the question closes the road and the selection derives against the base exactly as before: the failure mode is a duplicate run, never a missed verdict.
- **The completion loop, on the branch.** The full corpus on the default branch runs under a completion loop: a merge landing under a running full run neither interrupts it nor queues its own — when the run completes, it runs once more against the latest head if merges landed under it, and not otherwise. At most one in flight, at most one owed.
- **Dispatch against a verdicted sha.** A dispatch, or any re-run, against a sha whose full verdict already stands settled stands down, as a push against a verdicted sha does. A repetition requested by hand is still a repetition.

## The priced exception

Every landed change executes at least twice, by design: once as its PR selection, and once inside the post-merge corpus. The second execution is the backstop — the landing's verdict earned on main, against the composed tree no PR ran — and it is priced once per landing batch in the budgets, not charged to the change. What the design refuses is any execution beyond those two: a third run of an unchanged selection on an unchanged head, on either path, is waste of this family's named class.
