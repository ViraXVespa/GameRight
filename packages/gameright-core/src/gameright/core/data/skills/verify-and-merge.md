# Verifying and merging a pull request
Skill: verify-and-merge
Version: 1
Applies when: a pull request must be verified for merge — its check state and mergeability read, a verdict stated, and the merge made or refused on that read
Summary: Read a PR's check state and mergeability through the GitHub connector's canonical reads, derive the verdict from the runs themselves, and merge only on a settled green read.
Routes: local, cloud

1. Check state is one read: the GitHub connector's `pull_request_read` with method `get_check_runs`, for this PR. That call is the whole check-state route — no sleep-poll loops, no hand-rolled `gh` invocations with hand-built field lists. The verdict is derived from the returned runs: every run's status and conclusion, read per run. There is no separate rollup call; any rollup is computed from the runs themselves.
2. `get_status` is not part of the route. It reads the legacy combined commit status, and where CI reports as check-runs it answers total_count 0 / "pending" forever — for merged, fully green PRs included. A "pending" from `get_status` is an instrument artifact, never evidence about a PR.
3. An empty read is not a state. `get_check_runs` can return an empty set while the PR's runs exist; when a read comes back empty and the PR should have runs, re-read before concluding anything. Only settled runs — status completed, conclusion read — count as verdicts; a run still in progress is a wait, not a colour.
4. Read mergeability and PR state through the same connector (`pull_request_read`, the PR itself) before concluding anything from missing runs: zero CI runs usually means merge conflicts, not a quiet queue. Conflicts are resolved on the branch — merge the base in, regenerate what the tree generates, re-verify — never merged around.
5. Raw `gh` is the fallback for what the connector's surface does not cover — the merge itself, check reruns, issue edits — and for nothing it does cover. When a step uses `gh`, it is because the connector lacks that surface, and the report says so; the boundary is stated here, not discovered per task.
6. Merge only on a settled read: every required run completed and green (or skipped by the workflow's own design), and the PR mergeable. After merging, verify from the record, not from the merge's say-so: the PR stands merged, any issue it closes stands closed (auto-close can miss — close it by hand, with the landing note), and the remote branch is deleted.
