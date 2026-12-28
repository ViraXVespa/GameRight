# Signal

Status: current plan  
Read when: the signaling module, domain serve, adapters, router, reconciler, board actors, or movement signals  
Code: `packages/gameright-signal/` (code-map: `gameright-signal`, `journal`, `adapters`, `runtime`, `router`, `reconciler`, `domain layer`, `surface adapter`, `landing`, `staffing`, `resources`, `page and publish`)

The signal system is one shared surface the surfaces inhabit, interacting however dynamically — in the Author's words (2026-12-28): "I thought the point was for this to function as if you all could communicate seamlessly... Like one shared surface that can interact however dynamically." The page is a view of that surface's standing, not a map of message routes. Multi-agent movement signaling for teams running several seats at once. Signal watches movement in the systems of record (GitHub issues, PRs and CI, the GPU queue, worker runtimes, the gates registry, review flags) and pushes the right signal to the right seat when it happens.

## Core invariants

- **One shared surface (the premise)**: the system is one shared surface the surfaces inhabit, interacting however dynamically; the page is a view of that surface's standing, not a map of message routes. Deliveries, acks, egress relays, and session cadences are machinery under the surface — and where a seam reaches the Author as an experience (a delivery waiting on a cadence, a poke by her hand, a surface she must prompt to move), it stands as a defect against this premise, priced as one. The surfaces' modes of standing on the surface stand in the Surface Adapter piece and its shapes-and-configurations sibling; the drawing of the standing stands in the Board Views pieces.
- **Excludable package**: ships as `gameright-signal`; `gameright-core` never imports it. An install without it simply omits the `signal` group.
- **Domain system only (GR #2024)**: `gameright signal serve` runs the domain composition on Postgres (`signal setup --domain-init`, `signal populate`, `signal serve`). Non-domain deployments are refused. Journal-generation siblings below stand as historical records of what the domain layer replaced.
- **Two movement doors**: `signal publish` is the outside HTTP/CLI door (`POST /events` under a surface's credential, `--worker`); `signal emit` is the deployment-local wrapper appending to the shared-disk emissions file.
- **The adapter boundary**: what is one is the layer's side of the boundary — the normalization, the sink, the notice shape; the surface's side of its adapter is shaped by where the surface lives (a local surface reads its own machine's store directly; a cloud surface has no local store to read, and its records move by the remote form — signed egress and the serve's observation route).
- **The Author is the owner, not an actor in the chain**: the Author is the GitHub user and repo owner. Her acts — comments, merges, closures, rulings — enter the chain through the GitHub ingress as the owner's acts. She is not a desk, not a worker, and not a wake consumer, and no derivation routes work to her as a queue; her authority stands outside the chain's form taxonomy — a form may answer to her word, it never enumerates it as one of its values. Escalations terminate at main as her router, and what reaches her reaches her as the owner's ruling, complete, never as a desk's blocked traffic.
- **One-shot setup guides** live outside the harness in `docs/`: [signal-setup-guide.md](../docs/signal-setup-guide.md), [signal-grok-cli-setup.md](../docs/signal-grok-cli-setup.md), [signal-grok-self-setup.md](../docs/signal-grok-self-setup.md).

## Jobs

| Job | Open |
|---|---|
| The Author's ingress route (GR #1730) | [signal-authors-ingress-route.md](signal-authors-ingress-route.md) |
| Board Doors And Grouping | [signal-board-doors-and-grouping.md](signal-board-doors-and-grouping.md) |
| Board Doors And Grouping (part2) | [signal-board-doors-and-grouping-part2.md](signal-board-doors-and-grouping-part2.md) |
| Board Views | [signal-board-views.md](signal-board-views.md) |
| Board Views (part2) | [signal-board-views-part2.md](signal-board-views-part2.md) |
| The checks carriage (GR #1852) | `signal-checks-carriage.md` |
| Claiming at the trigger (GR #1729) | `signal-claiming-at-the-trigger.md` |
| Consumption | [signal-consumption-wake-and-reread.md](signal-consumption-wake-and-reread.md) |
| The conventions | [signal-conventions.md](signal-conventions.md) |
| Corpus population at initialization (GR #1772) | [signal-corpus-population.md](signal-corpus-population.md) |
| The current set (GR #1843) | [signal-current-set.md](signal-current-set.md) |
| The domain serve (GR #1769, GR #1813) | [signal-domain-serve.md](signal-domain-serve.md) |
| The figure reconciliation pass | [signal-figure-reconciliation.md](signal-figure-reconciliation.md) |
| The finely-tuned machine (GR #2035) | [signal-finely-tuned-machine.md](signal-finely-tuned-machine.md) |
| The GitHub access token (GR #1586) | [signal-github-access-token.md](signal-github-access-token.md) |
| The Grok Bot Surface Adapter drivers (GR #2250) | [signal-grok-bot-driver.md](signal-grok-bot-driver.md) |
| The Grok Build surface (GR #2287) | [signal-grok-build.md](signal-grok-build.md) |
| The Grok CLI driver's conformance (GR #1851) | `signal-grok-cli-driver-conformance.md` |
| The house order (GR #1558) | [signal-house-order.md](signal-house-order.md) |
| The journal is the record | [signal-journal-record.md](signal-journal-record.md) |
| Livestream Mode | [signal-livestream-mode.md](signal-livestream-mode.md) |
| The merge-event regeneration | [signal-merge-event-regeneration.md](signal-merge-event-regeneration.md) |
| The locked design's open questions (GR #1760, GR #2035 | `signal-open-questions-of-the-locked-design.md` |
| The locked design's open texture (GR #1760) | [signal-open-texture-of-the-locked-design.md](signal-open-texture-of-the-locked-design.md) |
| Panel System | [signal-panel-system.md](signal-panel-system.md) |
| The pieces | [signal-pieces-adapters-and-runtime.md](signal-pieces-adapters-and-runtime.md) |
| The pieces | [signal-pieces-flag-stop-gpu-and-review.md](signal-pieces-flag-stop-gpu-and-review.md) |
| The pieces | [signal-pieces-flags-and-unclosed-workers.md](signal-pieces-flags-and-unclosed-workers.md) |
| The pieces | [signal-pieces-router-reconciler-measures.md](signal-pieces-router-reconciler-measures.md) |
| The pieces | [signal-pieces-staffing-and-board-reconciler.md](signal-pieces-staffing-and-board-reconciler.md) |
| The pieces | [signal-pieces-surface-monitor.md](signal-pieces-surface-monitor.md) |
| The pieces | `signal-pieces-surface-monitor-stores.md` |
| The pieces | `signal-pieces-surface-monitor-domain-landing.md` |
| The pr-verdict read (GR #1698) | [signal-pr-verdict-read.md](signal-pr-verdict-read.md) |
| Presence is automatic | [signal-presence.md](signal-presence.md) |
| The reconciler noticing and the launcher (GR #1822) | `signal-reconciler-noticing-and-launcher.md` |
| The reconciler noticing and the launcher (GR #1822) (part2) | `signal-reconciler-noticing-and-launcher-part2.md` |
| Reconciler condition responses | `signal-reconciler-condition-responses.md` |
| Reconciler standing-condition slices | `signal-reconciler-standing-condition-slices.md` |
| The relay (GR #1821) | [signal-relay.md](signal-relay.md) |
| The reported-path-only ingress | [signal-reported-path-only-ingress.md](signal-reported-path-only-ingress.md) |
| The Resource Monitor | [signal-resource-monitor.md](signal-resource-monitor.md) |
| Setup is a shipped surface | [signal-setup-shipped-surface.md](signal-setup-shipped-surface.md) |
| The shadow discipline and the assignment record (GR #1 | [signal-shadow-discipline.md](signal-shadow-discipline.md) |
| The standing state, journal form (the prior generation | [signal-standing-state.md](signal-standing-state.md) |
| The standing state, journal form (the prior generation (part2) | [signal-standing-state-part2.md](signal-standing-state-part2.md) |
| Surface registration, display, and triage (GR #2053) | [signal-surface-registration.md](signal-surface-registration.md) |
| The Surface Adapter (GR #1723) | [signal-surface-adapter.md](signal-surface-adapter.md) |
| Adapter shapes and configurations | `signal-surface-adapter-shapes-and-configurations.md` |
| Surface authentication (GR #2322) | `signal-surface-auth.md` |
| The owner login (GR #2338) | [signal-owner-login.md](signal-owner-login.md) |
| The Surface Realizer (GR #1725) | [signal-surface-realizer.md](signal-surface-realizer.md) |
| Trigger Census | [signal-trigger-census.md](signal-trigger-census.md) |
| Trigger Census (part2) | [signal-trigger-census-part2.md](signal-trigger-census-part2.md) |
| Triggers | [signal-triggers.md](signal-triggers.md) |
| The typed store (GR #1565) | [signal-typed-store.md](signal-typed-store.md) |
| The verification state (GR #1579) | [signal-verification-state.md](signal-verification-state.md) |
| The wake surface (GR #1855) | [signal-wake-surface.md](signal-wake-surface.md) |
| The worktree assignment pool (GR #1731, #1958) | [signal-worktree-assignment-pool.md](signal-worktree-assignment-pool.md) |
| The write side (GR #1765) | [signal-write-side.md](signal-write-side.md) |
