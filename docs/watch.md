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

## Topic pages

| Page | What it answers |
| --- | --- |
| [the-shape.md](watch/the-shape.md) | The shape |
| [what-it-emits.md](watch/what-it-emits.md) | What it emits |
| [green-unmergeable.md](watch/green-unmergeable.md) | Green, unmergeable: main moved |
| [red-generated-stale.md](watch/red-generated-stale.md) | Red, generated stale: main moved |
| [waiting-conflicted.md](watch/waiting-conflicted.md) | Waiting, conflicted: main moved |
| [red-staleness-alone.md](watch/red-staleness-alone.md) | Red, staleness alone: main moved |
| [landing-queue.md](watch/landing-queue.md) | The landing queue: order, and whose a red is |
| [entry-label-stale.md](watch/entry-label-stale.md) | Entry label stale: the chain moved |
| [flags.md](watch/flags.md) | Flags: valid issues only |
| [setup.md](watch/setup.md) | Setup (the adopter's, once) |
| [fallback-reconcile.md](watch/fallback-reconcile.md) | The fallback: reconcile |
| [debugging-a-delivery.md](watch/debugging-a-delivery.md) | Debugging a delivery |
| [the-honest-boundary.md](watch/the-honest-boundary.md) | The honest boundary |
| [the-actions-form.md](watch/the-actions-form.md) | The Actions form |
