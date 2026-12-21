# How GameRight Works — Status


Status is how GameRight answers "what is true right now?" — as one projection, read at the moment it is asked. It holds the claims board (who is working on what, claimed on the board before work starts), the status packet (the composed read of a project's standing), PR verification, and seat-span records of who worked, and for how long.

## Features

- **The claims board** — work is claimed before it is dispatched, and the claim is the assignment's public record.
- **The status packet** — a composed, single read of current standing, rather than a scatter of separate queries.
- **PR verification** — a pull request's state read to a verdict through the status surface.
- **Seat-span records** — when a piece of work lands, the span of the seat that did it is recorded with it.

## How it interacts with the other systems

Status reads the [signal system's](signal.md) folded state and GitHub, and composes them into the one projection. The roadmap it reports against is the one the [design-doc system](design-doc.md) maintains. Its packet is the house's status instrument — the read that status reports are built from.

**Deeper:** [docs/status.md](../../docs/status.md)
