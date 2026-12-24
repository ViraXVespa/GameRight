# Watch: the PR watcher

For desks whose agents wait on pull requests. An agent that opens or
takes up a PR registers a watch on it once; from then on the PR's CI
state arrives as an **event** — green, or red naming the failing runs —
the moment it settles, instead of the agent sleep-polling the PR and
burning its turns on reads that change nothing.

```console
$ gameright watch register --repo OWNER/REPO --pr 42 --destination main-desk
$ gameright watch serve            # the endpoint, run by the adopter
$ gameright watch list             # standing registrations
$ gameright watch reconcile --repo OWNER/REPO --pr 42 --check-runs read.json --sink events.jsonl
$ gameright watch queue --repo OWNER/REPO --reads reads/ --main-read main.json --sink events.jsonl
```

## The shape

- **Webhook-first.** GitHub POSTs `check_run` and `check_suite`
  deliveries to an endpoint the adopter stands up; the endpoint folds
  each delivery into the watch state and fires when a PR's CI settles.
  A resident reader exists only as the fallback (`watch reconcile`,
  below) — no part of the watcher polls.
- **Check runs are the event source, never the combined status.** The
  verdict is computed from the run set itself: every run completed.
  A run carrying a conclusion while its status has not completed is a
  known GitHub glitch shape, and the watcher holds through it — it
  fires only on a **settled** state, all runs completed and mutually
  consistent.
- **Exactly one event per settled transition.** Green when every run's
  conclusion is in the green set (`success`, `skipped`, `neutral` —
  a skipped conditional run is this repo's own green shape); red
  otherwise, naming each failing run and its conclusion. A re-run that
  flips the verdict on the same head is a new transition and fires
  again; a duplicate delivery fires nothing.
- **The mergeable condition rides beside the verdict.** Green earned
  against a stale base is green a desk cannot merge — a PR can stand
  conflicting while every check passes, and nothing in its check
  state says so. So every event record carries a `mergeable` field —
  `clean`, `conflicting` or `unknown` — read from the PR's
  own mergeable state (the `pull_request` deliveries on the webhook
  path; a saved PR read on the reconcile path), never folded into the
  verdict: the verdict judges the checks alone. An unreadable state
  stands `unknown`, never guessed clean.
- **The label-staleness condition rides beside the verdict too.** A
  waiting PR whose claimed changelog label a landing ahead of it has
  taken learns it as its own named transition (below), read from the
  live chain and the PR's entry set through the landing step's own
  plan. It exists for claimed names only: an entry under the
  versionless working name claims no number, so the chain can take
  nothing from it — the condition retires with the claimed form.
- **The verdict core is pure.** `gameright.core.watchverdict` judges a
  payload with no I/O: signature, settled or not, fire or hold, which
  run failed. The service, the replay command and the reconciler are
  three thin doors into that one core, so what the tests judge is what
  the endpoint runs.
- **Detection and act are separate doors.** The endpoint detects and
  records; it never merges or pushes. The reconciliation act
  (`watch reconcile-act`, below) is the one door with hands, and it
  is run by the desk the transition names — the watcher system
  autocorrects the routine case and flags only valid issues.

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

## Green, unmergeable: main moved

A settled-green PR standing `conflicting` fires its own named
transition, as a second event record:

```json
{"kind": "watch-event", "version": 1, "repo": "OWNER/REPO", "pr": 42,
 "head_sha": "…", "verdict": "green", "mergeable": "conflicting",
 "transition": "green-unmergeable",
 "title": "green, unmergeable: main moved",
 "remedy": "the reconciler merges the base branch in, re-derives what conflicts at landing, pushes, and lets a fresh CI round settle on the reconciled head",
 "destination": "main-desk", "source": "webhook",
 "fired_at": "2026-12-14T…Z"}
```

It fires when the pair completes — the green verdict and the
conflicting fact, whichever lands second — and at most once per head:
a conflicting fact re-read for the same head fires nothing, and a new
head is a new condition. It is distinct from the red event and from
the zero-CI-runs conflict heuristic (which cannot see this case at
all: CI ran, and passed).

**The transition is a trigger, not a flag.** The system reconciles
the PR itself — `gameright watch reconcile-act --repo OWNER/REPO
--pr 42 --checkout DIR --pr-read FILE` performs the act over a
checkout of the PR's branch:

1. merge the base branch in;
2. re-derive the baselines at landing — the merge takes baseline
   conflicts by unioning both sides' banked entries (every entry's
   raise record survives), then each baseline's owning check re-saves
   it over the merged tree with `--landing-with` naming the incoming
   side, so the recomputation is judged against the union of the two
   landings' recorded claims;
3. correct a claimed changelog label the chain has taken — the
   corrections are read from the landing step's own plan
   (`doc changelog land`'s machinery) against the live chain;
4. regenerate the registry surfaces when the merge conflicts on
   them — `generated/catalog.md` and `generated/mcp_tools.json`
   are derived from the registry, so a conflict in them is
   resolved by regenerating them from the merged tree's own code,
   never by hand-merging generated text; a regeneration the
   tree's generator refuses flags the conflict as a valid issue;
5. reconcile the code map, when the merge conflicts on it — the
   two sides' rows are unioned where their text outside the ticks
   agrees, and `doc code-map sync` re-derives the ticks over the
   merged tree (issue #734); what the sync leaves standing is
   named on the record, and a union the rows' prose cannot
   support is a content conflict, flagged like any other;
6. re-emit the shot protocol artifact (issue #737) — the
   godot-shot package's generated artifact is derived content,
   so a merge conflict on it is taken by neither side, and on
   every act the artifact is re-emitted over the merged tree by
   the tree's own generator (a subprocess with the tree's source
   dirs on PYTHONPATH: the installed gameright renders only its
   own protocol), emitted twice and verified idempotent, then
   read clean by the tree's own check; a generator that cannot
   emit or settle is flagged like any other valid issue;
7. assemble the growth ledger's records, where the repo
   declares one (issue #760) — a conflict on
   `design/baseline-growth.json` with both sides standing is
   taken by the union of its records, the ledger being
   append-only; then, after the re-derivation, the act runs
   `prove baselines --assemble-ledger` against the merge
   base the landing was taken at, appending the record for
   every upward move no standing record names — the derived
   half read off the base and the landed tree, the authored
   half off the raise records standing on the landed
   entries. A move with no authored half to assemble from
   flags `baseline-beyond-growth` and pushes nothing; a
   repo carrying no ledger owes nothing;
8. push, and let CI re-settle on the reconciled head;
9. record the act on the PR — the merge-in, what was re-derived,
   corrected, regenerated, re-synced, re-emitted or
   assembled, the new head — and emit a `reconciled` event
   record.

The registry surfaces' place in this act is the standing rule
for derived content (issue #731): programmatically determined
content carries no decisions, so it pays no adjudication — no
gate taxes a PR for its committed copies' freshness, and no
landing hand-merges them. The auto-render regenerates them on
the landed tree after every landing, and this act regenerates
them when a merge conflicts on them; the checks verify the
regeneration is clean and idempotent on the landed tree instead.

The routine main-moved case never reaches a human. The endpoint
(`watch serve`) still never grows hands: it detects and records;
the act is the desk-run command the transition triggers, the same
shape as the `reconcile` fallback.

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

## Red, staleness alone: main moved

A settled-red PR can fail for one reason alone: the base moved
under it, and its generated surfaces and baselines lag the
landing — across however many checks carry the lag at once. The
generated-stale form above covers only the PR failing solely the
`generated` check; the specimen that priced the gap (PR #1863,
settled by hand) stood red across four checks — prove, generated,
tests, affected-tests — every one of them staleness in its ground,
and the course a seat ran by hand over it raced a main that lands
hourly. The stale-course transition (issue #1929) is that course,
mechanized: `gameright watch reconcile-course --repo OWNER/REPO
--pr 42 --checkout DIR`.

The course is a read door in the label-staleness pattern, because
no delivery carries what completes its condition: a speciation.
The command reads the board itself — the PR, its head's check
runs, and every failing check's own lines (its failure
annotations and its job log) — and speciates the red from those
lines, never from a check's name alone, through a closed set of
tells drawn from the standing tools' own vocabularies: the
baselines derivation's refusals and the banked-record states
(`STALE`, `DUPE-STALE`, the forked chains' standing heads), the
generated surfaces' stale statements, the catalogs check's
derived-content payload. A check speciates as the staleness class
only when every failure block and every failure-stating line in
it carries a tell; lines that state no ground — the verdict
lines, the suite headings, the runner's carriage — are never
judged as grounds, the heading judged by its body and the RESULT
line read as the verdict, not the reason. A failed case speciates
as a real defect on the prove triage's own rule, and unbaselined
debt (a `NEW` or `GREW` row) is a deliberate raise, never a tell.

```json
{"kind": "watch-event", "version": 1, "repo": "OWNER/REPO", "pr": 42,
 "head_sha": "…", "verdict": "red", "mergeable": "clean",
 "transition": "stale-course",
 "title": "red, staleness alone: main moved",
 "remedy": "the reconciler merges the base branch in, regenerates the generated surfaces over the merged tree, re-derives the baselines at landing, re-proves the failing checks' local forms over the composed tree, pushes, and lets a fresh CI round settle on the reconciled head",
 "failing": [{"name": "prove", "species": "baseline banking", "tests": []},
             {"name": "tests", "species": "stale generated surface", "tests": ["test_prove.CatalogsTests.test_gameright_own_tree_passes_catalogs"]}],
 "destination": "main-desk", "source": "reconcile-course",
 "fired_at": "2026-12-24T…Z"}
```

**The transition is a trigger, not a flag** — the same act, in
its course form. `watch reconcile-act` serves it in the
generated form's course, with one leg the other forms do not
carry: before anything pushes, the composed tree re-proves the
failing checks' local forms — the prove triage over the landing
range, and every board-named failing test re-run by name —
because the board's speciation reads lines, and a defect can
stand under a staleness tell. A re-proof that speciates against
the course flags `course-defect` and pushes nothing. The act's
record on the PR names the transition, each failing check with
the species its lines carried, and the re-proof's verdict.

The stops are the course's other half, and each stands on the
PR's face: a red that speciates as a build defect, or one no
species names, stops the course before any git act — no merge
made, nothing pushed — with the lines read stated; a true merge
conflict stops it at the act's `content-conflict` flag, likewise
recorded. The course never lands the PR it serves and never
cures a defect it meets. An unregistered PR is registered in the
act under the course's own destination — the registration is how
the act's events carry a destination, and `watch unregister`
reverses it — and a head the reconciler produced is excluded, as
in every form: its red flags as `red-on-reconciled`, and the act
never answers its own product.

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

## Setup (the adopter's, once)

The watcher is an **optional feature**: the endpoint and the webhook
secret are outside setup no install can do for you.

1. **Choose a secret** — any long random string; it is the endpoint's
   only authentication. Keep it out of the repo: the service reads it
   from `$GAMERIGHT_WATCH_SECRET` or a `--secret-file` outside the
   repo, never stores it in the state file, and refuses to start
   without one. The same value goes into the webhook settings next.
2. **Start the service:** `gameright watch serve` (binds
   `127.0.0.1:8765` by default; `--state` / `--sink` to place the
   state and the event sink).
3. **Expose it over HTTPS.** The documented front door is **Tailscale
   Funnel** — `tailscale funnel 8765` on the serving machine — because
   the house already runs on Tailscale and the secret then lives in
   exactly one place. Any HTTPS reverse proxy forwarding deliveries
   is equally valid; the payload contract is the same either way, and
   the service — not the front door — verifies signatures and judges
   payloads.
4. **Add the webhook** in the repo's GitHub settings: payload URL =
   the front door's URL, content type `application/json`, secret = the
   watch secret, events = **check runs**, **check suites** and **pull
   requests** (all three: runs carry the per-run facts, suite
   completion says the set is whole, pull-request deliveries carry
   the mergeable fact).
5. **Register the PRs** to watch: `gameright watch register --repo
   OWNER/REPO --pr N --destination <the desk that acts on the event>`.

**One-time setup smoke (the adopter's checklist):** the endpoint
answers `GET /health`; on a throwaway PR in a scratch repo, one green
settled event lands in the sink after CI completes; a deliberately
failing run produces one red event naming it. That smoke is the
feature's only live-GitHub touch.

## The fallback: reconcile

If a delivery is missed or the endpoint was down, a desk reconciles
from a check-runs read it already trusts (the canonical
`get_check_runs` output, saved to a file):

```console
$ gameright watch reconcile --repo OWNER/REPO --pr 42 --check-runs read.json --sink events.jsonl
```

The read goes through the same verdict core and the same dedup, so a
verdict the webhook already fired does not fire twice. An unsettled or
self-contradictory read fires nothing and says so.

This is also the only path the Actions form drives (see the
Actions-form section below): its runs assemble the two reads from
gh's API — the check-runs read deduped by name keeping the latest
started-at cluster, the pull-request read beside it — and hand them
to `watch reconcile` unchanged, so a verdict means the same thing
whichever carrier assembled the read.

With `--pr-read pr.json` (the saved pull-request read for the same
PR), the read's mergeable state judges the event record's `mergeable`
field on this path too — and if the PR stands settled-green and
conflicting, the green-unmergeable transition fires here as well,
including for a green the webhook fired earlier while no mergeable
fact stood. Without a PR read, the field stands `unknown`.

## Debugging a delivery

`gameright watch verdict --payload FILE --event check_suite` replays
one recorded payload at the core over a throwaway state and prints
what it settles — held, or the event record. Replay a recorded
sequence delivery by delivery to watch the fire happen on the last
one. With `--signature`, the payload's raw bytes are verified against
`$GAMERIGHT_WATCH_SECRET` first.

## The honest boundary

The handler's brain is a pure function of the payload, and it is
tested exactly that way: the suite replays recorded payload fixtures —
green, red, out-of-order and duplicate deliveries, the glitch
sequence (a run carrying a conclusion before its status completes),
and the mergeable sequences (green clean, green conflicting before
and after the settle, red conflicting, reconcile with and without a
PR read) — signed with a test secret, so signature verification is
covered by the same tests, plus one loopback HTTP round-trip of the
real service. The reconciliation act is tested the same way one
level down: over real local git trees (a local bare remote stands
in for the host), the PR record captured at its seam and the
baseline re-derivation injected — the routine reconciliation, each
flag class, and the label correction running the tree's own landing
plan. The label-staleness read is tested over the same trees: a
claimed label taken by a landing ahead fires the transition, a
versionless entry or a label still free fires nothing, and the
dedup holds per head.
**The feature is not tested against
live GitHub, by design**: it ships as an optional setup feature whose
endpoint and secret are the adopter's, and the one live touch is the
adopter's one-time setup smoke above.

## The Actions form

A house that runs its work on GitHub can carry the trigger in-repo
instead of at an endpoint or on a polling cadence (issue #689): the
workflow `.github/workflows/watch-reconcile.yml` is triggered by
GitHub's own state changes — a check suite or check run completing,
and a push landing on the base branch — and in the run it reads each
concerned PR's check runs and mergeable state fresh through gh's
API, judges the read through `watch reconcile` over the same pure
core, and performs the act through `watch reconcile-act` on the
green-unmergeable transition, exactly as the polling carrier of
#686 did. The machinery the run installs is the latest published
build, resolved at run time from the registry's version metadata
and installed only when that version has moved against the cached
environment's recorded version — no version literal stands in the
workflow (issue #1194), and the run's record names the build it
ran.

Two properties of the platform shape the form. A head pushed with a
workflow token does not retrigger workflows, so the reconciled head
would stand unchecked without a remedy: after a successful act the
run explicitly dispatches the repo's CI workflows against the
reconciled branch — the dispatch set enumerated at runtime from the
workflows that ran on the old head under the pull-request event,
intersected with the workflow files declaring both the
pull-request and workflow-dispatch triggers, never a hand-kept
list. And the verdict and failure ledgers must survive across runs
that share nothing else, so the watch state rides the Actions
cache: a cold cache degrades to a fresh state, and every judgement
re-derives from live reads, so the cache is a memory, never a
source of truth. Settled events land in the run's artefacts, and
flag-class events are named in the run summary — the artefact and
the summary are where a desk reads them. The form's runs serialize
on one concurrency group, so the state has exactly one writer at a
time, and the machinery's idempotence (a verdict fires once per
head; the act re-reads the mergeable fact live) makes a stray
second trigger a no-op rather than a second act.
