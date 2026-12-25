## Red, generated stale: main moved

A settled-red PR whose only failing check is the generated-surfaces
job (`generated` — the one verify-only read over every declared
surface) has its own named transition, when a second fact stands
beside the verdict: the base moved under the head (issue #1846).

```json
{"kind": "watch-event", "version": 1, "repo": "OWNER/REPO", "pr": 42,
 "head_sha": "…", "verdict": "red", "mergeable": "clean",
 "transition": "generated-stale",
 "title": "red, generated stale: main moved",
 "remedy": "the reconciler merges the base branch in, regenerates the generated surfaces over the merged tree, re-derives the baselines at landing, reads the composed tree with the verify read, pushes, and lets a fresh CI round settle on the reconciled head",
 "base_head": "…", "merge_base": "…",
 "destination": "main-desk", "source": "reconcile",
 "fired_at": "2026-12-14T…Z"}
```

The verdict alone cannot carry the condition: a PR can stand red on
the generated check by its own hand, with no landing anywhere near
it, and that red is the author's to cure. So the condition is
completed by a read, in the label-staleness pattern — the **base
fact**: the head's merge-base with the base and the base's standing
head, from the host's compare read, saved in the watcher's own
shape (`{head_sha, base_head, merge_base}`) and noted through the
reconcile path (`watch reconcile --base-fact FILE`). The transition
fires when the triple completes — the red fired, the failing set
exactly the generated check, and the fact showing
`merge_base != base_head` — whichever of the settle or the read
lands second, and at most once per head. A head the reconciler
produced is excluded: its red flags as `red-on-reconciled`, and the
act never answers its own product. No fact is noted on the webhook
path, so the condition never completes there; the reconcile path —
the Actions form's driver, which reads the compare per evaluated
PR — is where it fires.

**The transition is a trigger, not a flag** — the same act, in its
generated form. `watch reconcile-act` serves it on a clean or a
conflicting PR (the green-unmergeable road keeps its own live gate:
a PR no longer conflicting is a plain no-op there), with three
differences the transition carries:

1. the registry surfaces are regenerated over the merged tree on
   every such act, not only when the merge conflicted on them — a
   clean merge can compose a catalog that stands stale against the
   merged sources, and its freshness is the act's office either
   way;
2. the composed tree is read by the verify read itself
   (`gameright setup verify`, the generated check's own read)
   before anything pushes — a tree that still stands stale pushes
   nothing and flags `generated-still-stale`, naming the surfaces
   the read names; a verify read that cannot judge flags
   `content-conflict` with its refusal;
3. the act's record on the PR names the transition and the landing
   that caused it — the base head the merge brought in, against
   the merge-base the head stood at — and the `reconciled` event
   carries the trigger that fired it.

The rest of the act is the standing one: the merge-in with its
derived-conflict machinery, the baselines re-derived at landing
against the union of the two landings' claims, the label
correction, the ledger assembly, the push, the record. The routine
landing-moved case never reaches a human; only a genuine conflict
— a merge that does not compose, a derivation that refuses, a tree
the verify read still judges stale — names itself, as a flag, with
its reason.
