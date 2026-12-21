# How GameRight Works — Sweep


Sweep is GameRight's machinery for going over a board or a repo as a whole — and for retiring things cleanly when their time is done. Where most GameRight systems work on the change in front of them, sweep works on the standing set: what is on the board, what state it is in, and what should be stood down.

## Features

- **Board and repo sweeps** — a whole board or repo read as one pass, through the sweep API and core.
- **Retire machinery** — things are retired by a stated act, with the retirement carried out by tooling rather than by quietly deleting or abandoning them.

## How it interacts with the other systems

Sweep operates over GitHub boards and the [design-doc system](design-doc.md) — the boards whose items it reads are the project's issues, and the documents it sweeps are the doc system's maintained forms. Its dispositions are the kind of state change the [signal system](signal.md) records and [status](status.md) reports.

**Deeper:** [docs/sweep.md](../../docs/sweep.md)
