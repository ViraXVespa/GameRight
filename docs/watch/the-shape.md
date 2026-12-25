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
