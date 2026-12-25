# How GameRight Works — The Slice/Session System


The slice system is the centre the README names: the discipline the whole harness is a printing of. A session does not roam the project reading whatever it finds. It works from a maintained index of what the project knows — and its context packet, the material it actually thinks with, is expanded from that index.

## Features

- **A maintained index** — what the project knows, held as a standing structure, seeded from the project's map.
- **Changed only through the tool** — the index is never edited casually; every change goes through the slice tooling.
- **A delta log** — every change to the index is kept, so the index's history is part of the record.
- **Packets expanded from the index** — the context packet is built from the index, and it is small because the index is stingy: the packet carries what the index holds, not the whole tree.

## How it interacts with the other systems

The index is seeded from the [design-doc system's](design-doc.md) map of the project — the doc system is where the project's knowledge is maintained as data, and the slice index is that knowledge in working form. The packet the slice system builds is what a session works from, so every other system's commands are exercised inside the frame this one sets.

**Deeper:** [protocol/slice.md](../../protocol/slice.md) · [docs/flow.md](../../docs/flow.md) · [docs/job-cycle.md](../../docs/job-cycle.md)
