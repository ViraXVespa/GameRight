"""What stands on disk, read for the route drift check
(issue #557, slice S3): the standing-surface half of
:mod:`gameright.core.routedrift`.

Three readers, one per marked-surface discipline the check
judges by:

- **Frame heads.** An incorporation frame is a marked-section
  file: the facts the profile declares stand above the
  owner-section marker, and the body below it is the
  project's, written by hand. The generated part — the part
  the drift check compares — is the head; these helpers find
  the marker and cut the head, and recognize a standing
  frame by the claim of origin in its head (how a removed
  profile's frames are found, wherever they stand).
- **The section's route lines.** The AGENTS.md starter
  section renders from the whole plan, but its route-derived
  lines — each route's router row, each profile's row, the
  Maintenance row, the profile addenda, the fall-back line —
  are a pure function of the declaration; the extraction
  below is the check's comparison set, taken identically
  from the standing section and from the render.
- **The leftover scan.** Every starter-owned route-family
  file standing in the tree that the declaration does not
  render: the protocol path family's files, the charter when
  it is not rendered, and any frame standing anywhere whose
  origin profile is no longer rendered there.

A fourth reader serves the skills placements (issue
#947): a placed skill is a whole rendering, not a frame,
so it is compared by its bytes in the check itself; what
stands here is its claim of origin — the provenance
comment skillplace renders under the frontmatter — and
the scan that finds a removed profile's placements by it.
"""
from __future__ import annotations
from .frame_markers import (
    _frame_head as _frame_head,  # noqa: F401
    _route_lines as _route_lines,  # noqa: F401
    _standing_leftovers as _standing_leftovers,  # noqa: F401
)
from .standing_placement_leftovers import (
    _leftover_line as _leftover_line,  # noqa: F401
    _member_leftover_line as _member_leftover_line,  # noqa: F401
    _placement_leftover_line as _placement_leftover_line,  # noqa: F401
    _standing_member_leftovers as _standing_member_leftovers,  # noqa: F401
    _standing_placement_leftovers as _standing_placement_leftovers,  # noqa: F401
)
