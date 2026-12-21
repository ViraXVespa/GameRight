# How GameRight Works — Skills


The skills system manages skill packs for the harness: the reusable playbooks an agent session loads for kinds of work. Packs are registered, pinned to stated versions, guarded, and configured through settings — treated as maintained parts of the harness rather than loose files a session happens to find.

## Features

- **A skill registry** — packs are registered in one place, so what exists is a fact, not a search.
- **Pins** — a pack's version is pinned, so a session gets the pack it was set up for.
- **Guards** — checks that stand over pack loading and use.
- **Settings** — pack and flow configuration held as settings. The Understand flow's settings ride here — the web-search toggle, for instance, is set and read through this system's settings surface.

## How it interacts with the other systems

Packs register into the [core surface](core.md) — a skill pack's presence is part of the surface an installed harness presents. Its settings are where flow behaviour is configured for the [slice/session system's](slice.md) work.

**Deeper:** [docs/skills.md](../../docs/skills.md)
