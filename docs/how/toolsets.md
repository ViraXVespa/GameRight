# How GameRight Works — The Toolset Packages


The toolsets are GameRight's domain packages: five toolsets that register their commands onto the core, each covering one kind of work. They are the modular half of the harness — install the ones a project needs, and the surface is exactly those. The foundation underneath them is generic; nothing in the core is Godot-specific, and the Godot toolsets are the included example of what a domain toolset looks like, not the harness's premise.

## The five toolsets

- **img** — image operations: keying, mattes, and plates. Its keyer is the tool the house's own advertisement and brand work was produced with.
- **look** — visual review: the surface for looking at visual material and recording what the look found.
- **media** — the media toolset, covering media handling alongside img and look.
- **godot** — Godot project tooling, including the ship route for Godot projects.
- **godot-shot** — screenshot and shot tooling for Godot projects: capturing the game's actual frames as evidence.

## How it interacts with the other systems

All five toolsets register their commands through the [core registry](core.md) — that registration is what puts them on the one CLI/MCP surface alongside every other system. Between themselves: godot-shot's captures feed look, so a shot taken as evidence can be reviewed as evidence. And because the toolsets are packages, [setup](setup.md) installs them as part of standing a harness up, and the surface a session gets is the toolsets that were installed — no more, no less.

**Deeper:** [docs/img.md](../../docs/img.md) · [docs/look.md](../../docs/look.md) · [docs/media.md](../../docs/media.md) · [docs/godot.md](../../docs/godot.md) · [docs/godot-ship.md](../../docs/godot-ship.md) · [docs/godot-shot.md](../../docs/godot-shot.md)
