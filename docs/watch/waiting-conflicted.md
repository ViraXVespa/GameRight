## Waiting, conflicted: main moved

A PR still waiting on its checks — no verdict stands fired for its
head — standing conflicting has its own named transition (issue
#1576). Until it stood, the state derived nothing at all for such a
PR: the green-unmergeable pair needs the green, a settled red
carries the mergeable fact as a field and wakes on the red, and the
PR's required checks can stand pending behind the conflict
indefinitely — the card's specimen stood with 21 required checks
pending, its conflict visible only to a human opening the PR.

```json
{"kind": "watch-event", "version": 1, "repo": "OWNER/REPO", "pr": 42,
 "head_sha": "…", "verdict": "", "mergeable": "conflicting",
 "transition": "waiting-conflicted",
 "title": "waiting, conflicted: main moved",
 "remedy": "the reconciler merges the base branch in, regenerates the generated surfaces over the merged tree, re-derives the baselines at landing, reads the composed tree with the verify read, pushes, and lets a fresh CI round settle on the reconciled head",
 "destination": "main-desk", "source": "reconcile",
 "fired_at": "2026-12-14T…Z"}
```

The condition completes at the watcher's read doors, in the
label-staleness pattern — a mergeable read that finds the head
waiting: check activity standing for the head (its runs recorded,
settled or not), the fact `conflicting`, and no verdict fired for
the head. The doors are the `pull_request` delivery (its fact
judged against the activity the state already stands), the
reconcile read (`watch reconcile --pr-read`, its own runs the
activity), and no other: the per-delivery settle path never judges
it, so a head mid-settle is spoken for by its verdict alone, and a
fact that arrives ahead of the head's checks fires nothing until a
read finds the head waiting. Once a verdict fires for the head the
verdict family owns it — a green landing while the head still
stands conflicting fires green-unmergeable as it always has, and
the waiting fire does not consume the head before it. Dedup is per
(repo, PR, head, condition): a re-read at the same head fires
nothing; a new head is a new condition.

**The transition is a trigger, not a flag** — the same act, in its
waiting form. `watch reconcile-act` serves it in the
generated-stale form's course (the registry regeneration over the
merged tree on every act, the verify read before the push), since
its conflict classes are the same family: the routine mechanical
case — generated surfaces, baselines, labels — is repaired in
place and a fresh CI round settles on the reconciled head; a
content conflict the merge cannot take cleanly flags
`content-conflict` to the holder through the act, so the holder is
woken with the conflict named either way. The act serves a
transition that stands fired — a bare PR read in the act's hand
fires nothing — and keeps the live gate: a PR no longer
conflicting is a plain no-op, an unreadable mergeable fact stands
the act down without counting a failure. The record names the
transition and the landing that caused it, as the generated form's
does.
