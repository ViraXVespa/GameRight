## Entry label stale: the chain moved

A PR not in an active landing loop can wait while a landing ahead of
it takes the changelog label its entry claims. Under the sequential
mode the collision otherwise surfaces only at merge time, as a red
merged head and a manual rename. The watcher names it when it
happens instead: `gameright watch label-check --repo OWNER/REPO
--pr 42 --checkout DIR` reads the branch's claimed labels against
the live chain — through the landing step's own plan, so the name
reported stale is the name the landing step assigns — and fires its
own named transition:

```json
{"kind": "watch-event", "version": 1, "repo": "OWNER/REPO", "pr": 42,
 "head_sha": "…", "verdict": "", "mergeable": "unknown",
 "transition": "entry-label-stale",
 "title": "entry label stale: the chain moved",
 "remedy": "the landing step corrects the label when the PR lands (doc changelog land); or the entry takes the versionless working name (next-<slug>.md) and claims nothing",
 "stale": [{"name": "0.17.34-nodes.md", "claimed": "0.17.34", "assigned": "0.17.35"}],
 "destination": "main-desk", "source": "label-check",
 "fired_at": "2026-12-14T…Z"}
```

The read is the trigger: unlike the green-unmergeable pair, the
staleness read completes the condition on its own, so no verdict is
required and none is implied — the record stands beside the verdict.
It dedups per (repo, PR, head, condition): a re-read at the same
head fires nothing, and a new head whose claim still stands stale
fires again. Surface and trigger only — the correction is the
landing step's (`doc changelog land`) or the reconcile act's, never
the watcher's; `label-check` renames, merges and pushes nothing.

The condition exists for claimed names only. An entry in flight
under the versionless working name (`next-<slug>.md`) claims no
number and this condition has nothing to fire on; in a pooled repo,
whose entries all name the one derived version, no plan stands and
the read says so. The condition retires with the claimed form.
