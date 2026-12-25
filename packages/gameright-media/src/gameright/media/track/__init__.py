"""Scene-tracking and montage helpers for ``gameright media clip`` —
ported from the demo's clip_track.py.

  keys / track   a callout box over time: inline [[t, x, y, w, h], ...],
                 a named track in movies.json (movie["tracks"][name],
                 same rows, px or fractions), or a per-frame JSON file
                 ([{"t": s, "box": [...]}, ...])
  tracked        keyed box with owned half-open occupancy and a
                 sticky/eased/clamped chip slot
  hold           freeze one frame for a while, then play on
  lower_third    a full-width title strip low in the frame (distinct
                 from the top-left chip titles)
  place_chip     chip spot beside a box that keeps out of the
                 label/title corners and of chips already placed
  portrait       the subject-tracking portrait fill: crop source
                 pixels to the native canvas before any chips, with
                 comparison rebuilds from clean legs (reframe)
"""
from __future__ import annotations
import json
from .chips import (
    CORNERS,  # noqa: F401
    _is_number,  # noqa: F401
    at,  # noqa: F401
    chip_records,  # noqa: F401
    corners,  # noqa: F401
    keys,  # noqa: F401
    live_chips,  # noqa: F401
    place_chip,  # noqa: F401
)
from .motion import (
    ChipMotion,  # noqa: F401
    hold,  # noqa: F401
    hold_end,  # noqa: F401
    tracked,  # noqa: F401
)
from .plates import (
    JOINS,  # noqa: F401
    PLATE_W,  # noqa: F401
    SUB_K,  # noqa: F401
    join,  # noqa: F401
    join_each,  # noqa: F401
    lower_third,  # noqa: F401
    strip_png,  # noqa: F401
)
from .portrait import (
    load_comparison_sidecar,  # noqa: F401
    portrait,  # noqa: F401
    portrait_box,  # noqa: F401
    portrait_geometry,  # noqa: F401
    reframe,  # noqa: F401
)
