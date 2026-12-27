# The roadmap machinery

Status: current plan  
Read when: the roadmap system's design — its source file, modes, axes, renders, and diagnosis

The roadmap is a project's plan stated as one file and rendered to the surfaces readers use. Its design rule is the doc system's own: **the source is one file, edited through the tool; every other surface is a render.**

## The source

`design/roadmap.yaml` is the single source of truth for the plan. It is edited through `gameright doc roadmap` (pillar / milestone / add / set) or by hand in its exact block style; the renders (the README progress block and `ROADMAP.md`) are produced at the Pages publish from the landed source, under the decoupling design — no committed render stands in the tree to go stale — `gameright doc roadmap render` stands as the on-demand render, and `gameright doc roadmap check` catches a source whose derived state disagrees. A state that can be derived is never written into the source: a pillar's state, for instance, is derived from its items — planned, audited, in build, done — so the source cannot disagree with itself.

## Modes

The roadmap model (v3) offers modes that name the plan's shape: **pillar mode** — parallel themes worked across simultaneously, items naming their pillar directly — and the milestone form beneath it. A tree declares its mode in the source; conversion between modes is a tool act with the old shape's items carried, not a hand rewrite. The mode is the plan's grammar: what an item may name, what a state may be derived from, follows from it.

## The two axes

A roadmap item stands at the crossing of two axes, and the machinery reads both:

- **The row axis** — the plan's own order: pillars, milestones, items, their states and weights.
- **The door axis** — the work's address: the item's door and job in the routing table, the join by which a batch on a code-map row ingests its governing door's packet. An item with no door decision is undecided in the same sense as an unmapped file: the check names it.

Labels and milestones on the board are the roadmap's projection onto the tracker: the roadmap's rows carry the board's milestone and label vocabulary, so a read of the board and a read of the roadmap are two views of one plan, reconciled by the check rather than by a writer's memory.

## Diagnosis

`gameright doc roadmap` diagnosis reads the plan against the board and the tree: rows the board has moved past, items whose state the evidence contradicts. Diagnosis reports; it does not repair by inference — a divergence it names is decided by the plan's owner, and the source is then corrected through the tool.
