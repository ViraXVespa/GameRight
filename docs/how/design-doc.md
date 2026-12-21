# How GameRight Works — The Design-Doc System


The design-doc system keeps a project's design documents as maintained data rather than prose that rots. Routes, the code map, the roadmap, tunables, and tasks live in the project, in stated forms the tools can read and check — and the changelog has its own machinery, a pool of fragments that land into the changelog as a deliberate act.

## Features

- **Routes** — the project's routes as a stated map.
- **Code map** — the map of the codebase, kept in sync by tooling rather than by memory.
- **Roadmap** — the project's roadmap as data, in the same maintained form.
- **Tunables and tasks** — the project's adjustable values and its task records, held in the doc tree.
- **Changelog pool and landing** — changelog fragments collect in a pool and are landed into the changelog deliberately, not appended ad hoc.
- **Drift and prune** — tooling that finds where the documents have drifted from the project and prunes what no longer stands.

## How it interacts with the other systems

The doc system feeds the [slice system](slice.md): the slice index is seeded from the project's map, which lives here. [Prove](prove.md) checks this system's baselines — the docs-size and file-cap baselines stand over the doc tree. And the roadmap kept here is what the [status](status.md) packet reads when it reports where a project stands.

**Deeper:** [docs/doc.md](../../docs/doc.md) · [docs/routes.md](../../docs/routes.md) · [docs/roadmaps.md](../../docs/roadmaps.md)
