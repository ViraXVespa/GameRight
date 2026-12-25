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
