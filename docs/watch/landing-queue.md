## The landing queue: order, and whose a red is

The watcher reconciles; it never stated the order
landings are taken in, or whose a red is. The queue is its
ordering half (`gameright watch queue`): from saved reads —
one check-runs read per registered PR in a `--reads`
directory (the Actions form's names: `pr-<N>-check-runs.json`,
a saved PR read beside it as `pr-<N>-read.json`) and the
base branch's own check-runs read at `--main-read` — it
states, over the repo's registered PRs:

- **The order.** Landings that stand ready (settled green,
  mergeable clean) are taken one at a time in registration
  order. Exactly one is named **next**; every other ready
  standing is provisional, to be re-read after the landing
  ahead of it lands, because a landing moves the base every
  later standing was earned against. A PR that is not ready
  is named with its standing and its remedy — held for the
  reconcile act, waiting on its checks, red, unverified,
  unknown — and blocks nothing: the queue proceeds past it.
- **The attribution.** A red is attributed before it is
  taxed. A failing run that also fails on the base branch's
  settled head is red on main too, and is carried to the
  repo's **one standing residuals item** (a record in the
  watch state) instead of being taxed to the PR or the
  landing that met it; a red whose failing runs all carry
  stands attributed, not owned. A carried run stands on
  the item with the head it was first seen failing at, and
  clears when a later settled read of the base branch no
  longer fails it. The item's transitions fire as their own
  event records beside the verdict:

```json
{"kind": "watch-event", "version": 1, "repo": "OWNER/REPO", "pr": 0,
 "head_sha": "…", "verdict": "", "mergeable": "unknown",
 "transition": "residual-carried",
 "title": "residual carried: red on main too", "run": "tests",
 "remedy": "the red stands on the repo's one standing residuals item; no landing is taxed for it — the fix lands forward as its own change",
 "destination": "main-desk", "source": "queue",
 "fired_at": "2026-12-15T…Z"}
```

There is no undo here, deliberately: this house lands
through GitHub PRs under branch protection, where a reset
of the shared trunk is a force-push and is not ours to
perform. The honest equivalent stands in its place — the
landing is named, the residual is filed, the fix lands
forward. (The shape is ADE's standing residuals card,
fitted to a public trunk; prior art in docs/credits.md.)
The reads are judged through the same verdict core as the
reconciler, so the settled events they fire are the
watcher's own, deduped as everywhere; without a `--main-read`,
the last settled main standing on record attributes, and
is named as such — a red with no settled main standing
behind it stands unattributed, never guessed.
