# How GameRight Works — The Signal System


The signal system a new setup stands up is the domain system, the current generation ([docs/signal.md](../../docs/signal.md), "The domain serve"). What this page describes is the journal form, the prior generation, standing for deployments that have not cut over.

The journal form is GameRight's event record: an append-only journal that everything writes into and that current state is folded out of. Events arrive through ingress adapters, are routed into the journal, and are never rewritten — what a reader sees as "the current state" is a fold over the journal, derived from it, so there is one account of what happened and every view of the present traces back to it.

## Features

- **Append-only journal** — events are added, never edited; JSONL is the default store and Postgres is an optional backend.
- **Ingress adapters** — events arrive from GitHub webhooks, the GPU-host queue, and the runtime itself, each through its own adapter.
- **A router** — incoming events are routed into the journal in stated forms.
- **Folded current-state views** — the present is a fold over the journal (`statefold` / `stateview`), not a separately maintained copy.
- **Generated pages** — the published signaling pages are generated from the journal's fold, so the page and the record cannot quietly become two different stories.
- **Emitters in the other systems** — worker-close and flag events, among others, are emitted into the journal by the systems where they happen.

The signal package also carries staffing files (`staffing.py`, `staffingwake.py`). This inventory records their presence in the tree; it does not record the staffing consumer as complete, and this page claims no more than that.

## How it interacts with the other systems

[Status](status.md) reads the signal system's folded state — the status packet is a projection over the journal, not a fresh poll of everything. Emitters in the other systems write to the journal where their events happen, which is what makes the journal the whole harness's memory of itself rather than one tool's log.

**Deeper:** [docs/signal.md](../../docs/signal.md)
