# Signal: the movement-signaling module

For teams running several agents at once, whose coordination
otherwise depends on someone noticing movement, remembering it,
and relaying it to the seat it belongs to. The signal module
watches the movement that already happens in the systems of
record — GitHub issues, PRs and CI, the GPU queue, worker
runtimes, the gates registry, a review surface's flags — and
pushes the right signal to the right seat at the moment it
happens.

The module is **excludable**: it ships as its own distribution
(`gameright-signal`), core never imports it, and an install
without it simply has no `signal` group. A solo developer in a
single session needs none of it and pays nothing for it.

The signal system a setup stands up is the **domain
system**: a deployment declares it with `signal setup
--domain-init` on a Postgres database, the operator's
`signal populate` initializes it, and `signal serve` runs
the domain serve ("Setup is a shipped surface" and "The domain
serve" below). The journal form the commands and sections
below describe is the **prior generation**. Its serve
stood whole as its own composition and its own process
until the Author retired the composition (GR #2024):
GameRight's serve now supports domain deployments only,
and a deployment that does not declare the domain layer
is refused, not served in the old form. The journal
material in this manual stands as that generation's
record — its machinery's account, kept where a reader of
the current system can see what it replaced — never as a
standing alternative a setup might choose.

```console
$ gameright signal setup --root DEPLOY --repos OWNER/REPO
$ gameright signal serve --deployment DEPLOY
$ gameright signal publish worker.started --summary "..." --url http://HOST:PORT --token TOKEN
$ gameright signal emit started --worker ID --issue OWNER/REPO#NNN --line "..." --deployment DEPLOY
$ gameright signal tail --deployment DEPLOY
```

Two of those commands report movement, and they are not
interchangeable — which one is yours depends on where you
sit:

- **`signal publish` is the outside form.** An agent on
  another machine reports through the endpoint
  (`POST /events`, or the CLI with `--url` and the
  deployment's one publish token). Surfaces share that
  bearer and name themselves with `--desk` and `--worker`;
  the server stamps ingress from the token it accepted.
  If you do not share a disk with the deployment, this is
  your door — the only one that reaches the journal.
- **`signal emit` is the deployment-local wrapper.** It
  appends one record to the deployment's emissions file,
  which the deployment's own adapter then carries into the
  journal. It assumes a shared disk with the deployment —
  the file it writes lives beside the deployment's
  configuration — so it serves the desks a deployment's own
  host dispatches, and no one else.

## Topic pages

| Page | What it answers |
| --- | --- |
| [presence.md](signal/presence.md) | Presence is automatic |
| [journal-record.md](signal/journal-record.md) | The journal is the record: the event envelope, the viewer line, the work label and the GUIP phase |
| [board-doors-and-grouping.md](signal/board-doors-and-grouping.md) | A worker's door, the groupings the supply names, and the composition of a column |
| [board-views.md](signal/board-views.md) | The level of detail, the lane head, the current-work view, tags, movement figures and the bottom panel |
| [panel-system.md](signal/panel-system.md) | The panel system, the Workers monitor and the Board panel |
| [triggers.md](signal/triggers.md) | The triggers view, triggers in the graph, routing, failed firings, receipts and fire-condition scope |
| [trigger-census.md](signal/trigger-census.md) | The census of named triggers and the deployment-side producers |
| [livestream-mode.md](signal/livestream-mode.md) | Livestream mode, recording, and the app screen's text on the board |
| [standing-state.md](signal/standing-state.md) | The standing state the board is served, the Postgres backend, the legacy feed and connection supervision |
| [pr-verdict-read.md](signal/pr-verdict-read.md) | The pr-verdict read (GR #1698) |
| [typed-store.md](signal/typed-store.md) | The typed store (GR #1565) |
| [claiming-at-the-trigger.md](signal/claiming-at-the-trigger.md) | Claiming at the trigger (GR #1729) |
| [worktree-assignment-pool.md](signal/worktree-assignment-pool.md) | The worktree assignment pool (GR #1731, #1958) |
| [github-access-token.md](signal/github-access-token.md) | The GitHub access token (GR #1586) |
| [resource-monitor.md](signal/resource-monitor.md) | The Resource Monitor: one resource queue system (GR #1726) |
| [pieces-adapters-and-runtime.md](signal/pieces-adapters-and-runtime.md) | The pieces: adapters and the worker runtime |
| [pieces-surface-monitor.md](signal/pieces-surface-monitor.md) | The pieces: the Surface Monitor (GR #1724) |
| [pieces-router-reconciler-measures.md](signal/pieces-router-reconciler-measures.md) | The pieces: the router, the reconciler, the measures and derived signals |
| [pieces-staffing-and-board-reconciler.md](signal/pieces-staffing-and-board-reconciler.md) | The pieces: the staffing runner and the board-state reconciler |
| [pieces-flags-and-unclosed-workers.md](signal/pieces-flags-and-unclosed-workers.md) | The pieces: the reconciler's flags as journal events, and the unclosed-worker cures |
| [pieces-flag-stop-gpu-and-review.md](signal/pieces-flag-stop-gpu-and-review.md) | The pieces: the flag stop, the GPU lane's account and the review capture |
| [surface-adapter.md](signal/surface-adapter.md) | The Surface Adapter (GR #1723) |
| [surface-realizer.md](signal/surface-realizer.md) | The Surface Realizer (GR #1725) |
| [conventions.md](signal/conventions.md) | The conventions |
| [setup-shipped-surface.md](signal/setup-shipped-surface.md) | Setup is a shipped surface |
| [reported-path-only-ingress.md](signal/reported-path-only-ingress.md) | The reported-path-only ingress |
| [figure-reconciliation.md](signal/figure-reconciliation.md) | The figure reconciliation pass |
| [merge-event-regeneration.md](signal/merge-event-regeneration.md) | The merge-event regeneration |
| [write-side.md](signal/write-side.md) | The write side (GR #1765) |
| [corpus-population.md](signal/corpus-population.md) | Corpus population at initialization (GR #1772) |
| [consumption-wake-and-reread.md](signal/consumption-wake-and-reread.md) | Consumption: wake-and-reread (GR #1768) |
| [shadow-discipline.md](signal/shadow-discipline.md) | The shadow discipline and the assignment record (GR #1187) |
| [house-order.md](signal/house-order.md) | The house order (GR #1558) |
| [reconciler-noticing-and-launcher.md](signal/reconciler-noticing-and-launcher.md) | The reconciler noticing and the launcher (GR #1822) |
| [current-set.md](signal/current-set.md) | The current set (GR #1843) |
| [domain-serve.md](signal/domain-serve.md) | The domain serve (GR #1769, GR #1813) |
| [relay.md](signal/relay.md) | The relay (GR #1821) |
| [wake-surface.md](signal/wake-surface.md) | The wake surface (GR #1855) |
| [checks-carriage.md](signal/checks-carriage.md) | The checks carriage (GR #1852) |
| [grok-build-driver-conformance.md](signal/grok-build-driver-conformance.md) | The Grok Build driver's conformance (GR #1851) |
| [authors-ingress-route.md](signal/authors-ingress-route.md) | The Author's ingress route (GR #1730) |
| [open-questions-of-the-locked-design.md](signal/open-questions-of-the-locked-design.md) | The locked design's open questions — the standing open set no build resolves by building past (GR #1760, GR #2035) |
| [finely-tuned-machine.md](signal/finely-tuned-machine.md) | The finely-tuned machine — the signal system's acceptance condition (GR #2035) |
