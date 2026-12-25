"""The derived door axis of ``gameright doc roadmap`` (#469 —
the door side of the adopted door/row triage).

The row axis (`roadmap_rows`) says where CODE work lives.
This axis covers the rest of the territory:

- **Door derivation** — an item whose cited issues touch no
  code files is doc/design-shaped: its area is a DOOR, one of
  the doors `design/routes.yaml` declares (one door per
  design doc, `prove load-graph`-checked). Like the row, the
  door is DERIVED from the cited issues' evidence, in the
  same two kinds, and every rendered line names which kind it
  carries:

  - **Measured** — a cited issue's closing PR amended a
    design doc: the door whose `file:` the PR diff names.
  - **Predicted** — no closing PR yet: the door named by the
    issue's derivation record, the exception line of the
    settled row grammar (`Row: none — door:<name>`).

  An item with neither code files nor a design doc carries
  the record's exception class instead (`Row: none —
  programme`, or the miss reason) — rendered as that named
  class, never as a guessed door.

- **The row→door join** — where an item derives a row, the
  render also names the row's nearest door(s): the reading
  packet its batch ingests. The join is DECLARED, not
  guessed from prose: a door in `design/routes.yaml` may
  carry a `systems:` list naming the code-map systems its
  doc governs, and a top-level `doorless_systems:` list
  records the deliberate no-door decision for the rows no
  door governs. A door may also govern a COUPLED system's
  row — a system whose code-map row stands in another
  tree's map by design: a top-level `external_systems:`
  declaration names the system and the tree whose code map
  carries its row, and a door's join to a system so
  declared is honoured; a join to a system neither in this
  tree's map nor so declared is refused, so the exception
  stays a deliberate act, not a hole (issue #1376). The
  join is checked like the code-map once a tree declares
  it: a declaration naming a system the code-map does not
  declare is a problem, a row claimed by both a door and
  the doorless list is a problem, and a row with NO join
  decision is a problem wherever the join is consulted
  whole (`check`, once declared) and a loud refusal in a
  batch context (the batch packet). A tree that declares
  no join at all has simply not taken the decision yet:
  renders name that plainly instead of implying doors, and
  `check` holds its peace.

This module is the pure half — parsing the routes data,
door math, the join, its problem lines; the reads (the
routes file, the board, merged PRs) live in the roadmap
module, exactly as the row axis splits.
"""
from __future__ import annotations
from .doors import (
    DOOR_PREFIX,  # noqa: F401
    Door,  # noqa: F401
    ExternalSystem,  # noqa: F401
    measured_door,  # noqa: F401
    parse_doorless,  # noqa: F401
    parse_doors,  # noqa: F401
    parse_external,  # noqa: F401
    predicted_door,  # noqa: F401
)
from .items import (
    IssueDoor,  # noqa: F401
    ItemDoor,  # noqa: F401
    door_miss_lines,  # noqa: F401
    item_door,  # noqa: F401
)
from .join import (
    Join,  # noqa: F401
    build_join,  # noqa: F401
    join_problem_lines,  # noqa: F401
)
