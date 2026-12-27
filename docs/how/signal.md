# How GameRight Works — The Signal System


The signal system a new setup stands up is the domain system, the current generation ([design/signal.md](../../design/signal.md), "The domain serve"): standing records on PostgreSQL — the flagship store — written by the write side as movement happens and answered by the read layer's prepared views. There is no fold to keep honest against a second account: the tables are the record, and every view of the present is composed from them.

## Features

- **Standing records on PostgreSQL** — issues, workers, claims and the rest stand as rows in the domain layer's tables, written at the moment of movement; a reader's current state is a composition over those rows, not a derivation from an event log.
- **A write side** — movement arrives through the three ingress points (GitHub, the Surface Monitor, the Resource Monitor) and the system's internal writers, and the writes themselves are the triggers the rest of the chain runs on.
- **Prepared views, one composition** — `/state` answers the read layer's prepared document; `/claims`, `/pr-verdict` and the deliveries routes compose from the domain tables; the presentation refresher is woken by the read layer's own change notices, never by polling.
- **Generated pages** — the published signaling pages read the domain serve's state, so the page and the record cannot quietly become two different stories.
- **Emitters in the other systems** — worker-close and flag events, among others, are written by the systems where they happen.

The signal package also carries the staffing wake file (`staffingwake.py`). This inventory records its presence in the tree; it does not record the staffing consumer as complete, and this page claims no more than that. (The staffing evaluator itself retired with the journal read path, GR #2212.)

## How it interacts with the other systems

[Status](status.md) reads the signal system's standing state — the status packet is a projection over the domain layer's records, not a fresh poll of everything. The other systems write where their events happen, which is what makes the domain layer the whole harness's memory of itself rather than one tool's log.

## The prior generation

The journal form — an append-only event journal with ingress adapters, a router, and folded current-state views — is the generation the domain system replaced. Its account stands in the manual's pages as history; the standing composition contains no journal, and journal-bound reads answer with the retirement named.

**Deeper:** [design/signal.md](../../design/signal.md)
