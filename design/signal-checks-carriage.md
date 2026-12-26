# The checks carriage (GR #1852)

Status: current plan
Read when: signal — The checks carriage (GR #1852)

A pull request row's `checks` carriage is written by
one writer — the GitHub ingress's check_run handler —
and its targets are derived from the delivery's own
facts in two forms: the delivery's named targets, and
the standing rows in its repository whose head is the
run's `head_sha`. The named form is GitHub's
association, computed against the PRs standing open,
so it ends at a PR's close; keyed on it alone, the
carriage froze at the merge instant (PR #1824's row:
eight runs standing queued, their completions
arriving named to no one, the canonical read holding
all thirty settled). The head form survives the
merge: a run settling after it lands its fact on the
row it belongs to, in the delivery's own transaction
— the writes remain the triggers, no poll added, no
outbound read on the path.
