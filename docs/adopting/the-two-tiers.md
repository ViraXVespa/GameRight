## The two tiers

- **Simple** (steps 1–5 below; the default): no restructuring.
  Your layout, changelog history, and habits stay as they are;
  GameRight state is added file by file, each step independently
  useful, in the order given.
- **Full** (the last section; opt-in only): the agent may
  restructure the repo into GameRight's layout — all design
  docs under the `design/` surfaces, first-party scripts moved
  under the `scripts/` layout the tools verify against, the
  entry-based changelog discipline adopted wholesale and
  enforced in CI, a code map covering every script, the shot
  protocol implemented in the game. That is the tier's Godot
  shape; a non-Godot project adopts the same tier in its own
  prescribed shape (its own section below), in which the docs
  and the discipline move and the code does not. Full means complete: a
  setup that leaves the script or design organization undone
  is a partial configuration, not a full one — the full
  section below states the completion checks that define the
  difference. Completeness includes the mapping and the caps:
  routes carrying a door over every real area of the project
  and a code map covering every script (complete door/job-area
  mapping, not a subset), and size-cap compliance — oversize
  first-party files split to threshold as part of the setup,
  so a finished full setup carries no file over its cap. It is the invasive option, and it is never the
  default: it happens only on the project owner's explicit
  say-so.

Simple upgrades to full later with nothing to undo — every
file simple adoption creates is a file full adoption uses.
