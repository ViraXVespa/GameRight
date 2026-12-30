# The doc system

Status: current plan  
Read when: the doc system's own design — the design-document system, the roadmap machinery, the code map, bounded writing, and the guards  
Code: `packages/gameright-doc/` (code-map: `gameright-doc`, `design docs`, `roadmap`, `code map`, `write batch`, `guards`)

The doc system is the machinery that carries the project's documents — including this design database. Its subject is documents as data: a document is a file with a declared shape, a place in a routing table, and checks that judge whether it still matches what it claims. The system's design is stated here, in the layer it carries; its manual (`docs/doc.md`) states how its commands are used, which is a different thing.

One member of the group is not this package's: `gameright doc changelog` is core's, by the standing ruling that what everything requires lives in core; the changelog's design stands in the core platform's record ([core-platform-changelog.md](core-platform-changelog.md)).

## Core invariants

- **Documents are written through bounded tools, not by hand.** A patch is bounded (the write batch), a new document is scaffolded into its shape, a number that tunes behaviour lives in the tunables layer. Hand edits that bypass the forms are how documents drift from the shapes the checks judge.
- **Every routed document has one home.** The routing table (`design/routes.yaml`) names each document's door and job; a document two doors claim, or none, is a defect of the table, decided — never left undecided.
- **Derived surfaces render from their source.** The roadmap renders from `design/roadmap.yaml`; the code map is judged against the live files; a render edited by hand is a stale claim waiting to be caught.
- **The design corpus renders from the design database.** The corpus stands as an actual database on the shared PostgreSQL server (its own `design` schema); the repo's design documents are its generated render, in that one direction — the database authors, the docs render, and a design note is dispatched to the database in the act it arises rather than carried by hand afterward (GR #2750). The system's form stands in [design-database.md](design-database.md).
- **A guard judges a stated expectation.** Drift, size, and freshness checks each name what they compare and what a failure means; a check that cannot state its expectation does not run.

## The parts, and where they live

- **The design-document system** — [doc-system-design-docs.md](doc-system-design-docs.md): the facade-and-sibling form, scaffolding, tasks, and the tunables layer — the system this database is built with.
- **The design database** — [design-database.md](design-database.md): the corpus as an actual database — its schema, the write route that makes note dispatch a reflex, the render leg, and the crossing that carried the corpus into its rows.
- **The roadmap machinery** — [doc-system-roadmap.md](doc-system-roadmap.md): the roadmap as one source file, its modes, its two axes, and its renders.
- **The code map and the guards** — [doc-system-code-map-and-guards.md](doc-system-code-map-and-guards.md): the code map's table and its check, the bounded write batch, the drift guard, and log pruning.

## Jobs

| Job | Open |
|---|---|
| The design-document system | [doc-system-design-docs.md](doc-system-design-docs.md) |
| The design database | [design-database.md](design-database.md) |
| The roadmap machinery | [doc-system-roadmap.md](doc-system-roadmap.md) |
| The code map and the guards | [doc-system-code-map-and-guards.md](doc-system-code-map-and-guards.md) |
| The design-docs carry-over inventory | [doc-system-carry-over.md](doc-system-carry-over.md) |
| The carry-over inventory: the demo's checks and gates | [doc-system-carry-over-checks.md](doc-system-carry-over-checks.md) |
