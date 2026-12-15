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
```

## The shape

- **Webhook-first.** GitHub POSTs `check_run` and `check_suite`
  deliveries to an endpoint the adopter stands up; the endpoint folds
  each delivery into the watch state and fires when a PR's CI settles.
  A resident reader exists only as the fallback (`watch reconcile`,
  below), run on the desk's own slow cadence — no part of the watcher
  polls.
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
  conflicting while every check passes, and nothing in its check state
  says so. So every event record carries a `mergeable` field —
  `clean`, `conflicting` or `unknown` — read from the pull request's
  own mergeable state (the `pull_request` deliveries on the webhook
  path; a saved PR read on the reconcile path), never folded into the
  verdict: the verdict judges the checks alone. An unreadable state
  stands `unknown`, never guessed clean.
- **The verdict core is pure.** `gameright.core.watchverdict` judges a
  payload with no I/O: signature, settled or not, fire or hold, which
  run failed. The service, the replay command and the reconciler are
  three thin doors into that one core, so what the tests judge is what
  the endpoint runs.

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

`failing` is empty on green. `source` is `webhook` or `reconcile`.

## Green, unmergeable: main moved

A settled-green PR standing `conflicting` fires its own named
transition, as a second event record:

```json
{"kind": "watch-event", "version": 1, "repo": "OWNER/REPO", "pr": 42,
 "head_sha": "…", "verdict": "green", "mergeable": "conflicting",
 "transition": "green-unmergeable",
 "title": "green, unmergeable: main moved",
 "remedy": "merge the base branch in, regenerate what conflicts, re-push, and let a fresh CI round settle",
 "destination": "main-desk", "source": "webhook",
 "fired_at": "2026-12-14T…Z"}
```

It fires when the pair completes — the green verdict and the
conflicting fact, whichever lands second — and at most once per head:
a conflicting fact re-read for the same head fires nothing, and a new
head is a new condition. It is distinct from the red event and from
the zero-CI-runs conflict heuristic (which cannot see this case at
all: CI ran, and passed).

**The boundary: the watcher surfaces, the desk repairs.** The
transition names the remedy and stops there. The watcher never
merges, pushes, or resolves — the repair (merge the base in,
regenerate what conflicts, re-push) is the owning desk's work under
its own authority, because conflicts in baselines and generated
surfaces are resolved by regeneration under the desk's hand, not
blind.

## Setup (the adopter's, once)

The watcher is an **optional feature**: the endpoint and the webhook
secret are outside setup no install can do for you.

1. **Choose a secret** — any long random string. It is the endpoint's
   only authentication. Keep it out of the repo: the service reads it
   from `$GAMERIGHT_WATCH_SECRET` or a `--secret-file` outside the
   repo, never stores it in the state file, and refuses to start
   without one. The same value goes into the GitHub webhook settings
   in the next step, and nowhere else.
2. **Start the service:** `gameright watch serve` (binds
   `127.0.0.1:8765` by default; `--state` / `--sink` to place the
   state and the event sink).
3. **Expose it over HTTPS.** The documented front door is **Tailscale
   Funnel** — `tailscale funnel 8765` on the serving machine — because
   the harness's own house already runs on Tailscale and the secret
   then lives in exactly one place: the serving machine. A Cloudflare
   Worker (or any HTTPS reverse proxy) forwarding deliveries to the
   service is an equally valid front door; the payload contract is the
   same either way, and the service — not the front door — verifies
   signatures and judges payloads.
4. **Add the webhook** in the repo's GitHub settings: payload URL =
   the front door's URL, content type `application/json`, secret = the
   watch secret, events = **check runs**, **check suites** and **pull
   requests** (the watcher needs all three: runs carry the per-run
   facts, suite completion says the set is whole, and pull-request
   deliveries carry the mergeable fact the green-unmergeable
   condition reads).
5. **Register the PRs** to watch: `gameright watch register --repo
   OWNER/REPO --pr N --destination <the desk that acts on the event>`.

**One-time setup smoke (the adopter's checklist):** the endpoint
answers `GET /health`; on a throwaway PR in a scratch repo, one green
settled event lands in the sink after CI completes; a deliberately
failing run produces one red event naming it. That smoke is the
feature's only live-GitHub touch, and it is the adopter's to run.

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
green sequences, red sequences, out-of-order deliveries, duplicates,
the glitch sequence (a run carrying a conclusion before its status
completes), and the mergeable sequences (green with a clean fact,
green with a conflicting fact before and after the settle, red with a
conflicting fact, reconcile with and without a PR read) — signed with
a test secret, so signature verification is covered by the same
tests, plus one loopback HTTP round-trip of the real service. **The feature is not tested against
live GitHub, by design**: it ships as an optional setup feature whose
endpoint and secret are the adopter's, and the one live touch is the
adopter's one-time setup smoke above.
