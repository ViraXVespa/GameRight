## Flags: valid issues only

A flag is the watcher's one escalation shape, and it fires only when
the reconciliation meets something real. The record names the issue,
not the state:

```json
{"kind": "watch-event", "version": 1, "repo": "OWNER/REPO", "pr": 42,
 "head_sha": "…", "verdict": "", "mergeable": "conflicting",
 "transition": "watch-flag", "flag": "content-conflict",
 "issue": "a content conflict the merge cannot take cleanly: src/app.py",
 "destination": "main-desk", "source": "reconcile-act",
 "fired_at": "2026-12-14T…Z"}
```

The classes: `content-conflict` (a conflict outside the baselines,
the changelog entries' names, the registry surfaces and the
code map's tick coverage — prose and code are a human's to
merge; a conflict in the registry surfaces joins this class
only when the landing regeneration refuses it, and a code-map
conflict whose rows' prose outside the ticks differs lands
here too, as does a landing sync that refuses),
`baseline-beyond-growth` (a landing re-derivation the owning
check's save refused), `generated-still-stale` (a
generated-stale act whose composed tree the verify read still
judges stale after the merge-in and regeneration — the
surfaces it names stand in the issue), `red-on-reconciled` (checks settling red on a
head the reconciler produced), and
`repeated-reconciliation-failure` (the act has failed twice on the
same PR; it is not retried automatically). Flags dedup per (repo,
PR, head, class).
