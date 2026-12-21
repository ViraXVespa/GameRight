# How GameRight Works — Watch


Watch is the PR watcher: it reads a pull request's CI state to a verdict. A change is not done when it is pushed, and it is not done when its author says so — it is done when the board says so, and watch is the surface that reads the board.

## Features

- **CI state read to a verdict** — a pull request's checks are read and resolved into a verdict, not left as raw run lists for a human to interpret.
- **A standing watch** — the watcher serves and queues its reads, so PR state is a watched surface rather than something polled by hand or noticed late.

## How it interacts with the other systems

Watch consumes GitHub's check state. Its verdicts are what [prove's](prove.md) board half is read through: prove runs the checks in CI, and watch is how the result is known. [Status](status.md) reads PR state through the same discipline — a red PR standing unread is a defect this system exists to prevent.

**Deeper:** [docs/watch.md](../../docs/watch.md)
