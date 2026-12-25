## What it emits

One JSON line per settled transition, appended to the sink (default
`watch-events.jsonl` beside the state file) — the record the owning
desk consumes:

```json
{"kind": "watch-event", "version": 1, "repo": "OWNER/REPO", "pr": 42,
 "head_sha": "…", "verdict": "red", "mergeable": "clean",
 "failing": [{"name": "tests", "conclusion": "failure"}],
 "runs": 3, "destination": "main-desk", "source": "webhook",
 "fired_at": "2026-12-14T…Z"}
```

`failing` is empty on green. `source` is `webhook`, `reconcile` or
`reconcile-act`.
