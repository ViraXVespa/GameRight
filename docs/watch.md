# Watch: the PR watcher

Status: current
Read when: waiting on pull requests — the PR watcher's events, verdicts and landing queue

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

| Job | Open |
| --- | --- |
| The shape | [the-shape.md](watch/the-shape.md) |
| What it emits | [what-it-emits.md](watch/what-it-emits.md) |
| Green, unmergeable: main moved | [green-unmergeable.md](watch/green-unmergeable.md) |
| Red, generated stale: main moved | [red-generated-stale.md](watch/red-generated-stale.md) |
| Waiting, conflicted: main moved | [waiting-conflicted.md](watch/waiting-conflicted.md) |
| Red, staleness alone: main moved | [red-staleness-alone.md](watch/red-staleness-alone.md) |
| The landing queue: order, and whose a red is | [landing-queue.md](watch/landing-queue.md) |
| Entry label stale: the chain moved | [entry-label-stale.md](watch/entry-label-stale.md) |
| Flags: valid issues only | [flags.md](watch/flags.md) |
| Setup (the adopter's, once) | [setup.md](watch/setup.md) |
| The fallback: reconcile | [fallback-reconcile.md](watch/fallback-reconcile.md) |
| Debugging a delivery | [debugging-a-delivery.md](watch/debugging-a-delivery.md) |
| The honest boundary | [the-honest-boundary.md](watch/the-honest-boundary.md) |
| The Actions form | [the-actions-form.md](watch/the-actions-form.md) |
