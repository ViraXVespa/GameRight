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
