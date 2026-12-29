"""The session-plan seed: ``gameright slice plan`` and
``gameright slice start``.

The demo's ``slice.py plan`` (``session_plan.py``), carried into
GameRight (issue #1334) and generalized: the demo seeded its card
from its own tree's routes and code-map; this seed reads the
carried map every GameRight consumer carries —
``design/routes.yaml`` (doors, their ``read_when``, their jobs
and the systems each door governs) plus the code map's rows
(the systems' live files — the authored rows source,
``design/code-map-rows.md``, where the tree carries the
source/render split, else ``design/code-map.md``) — through
the same map read the status packet's door axis uses
(``gameright.core.statusdoors``), so the address a card is
born with is judged by the one join.

The seed writes ``session-plan.md`` in the tree root: the kept
heads (Outcome, Open questions, Changed files, Latest results,
Approach — always kept; a refresh never drops them) above the
marker, and the tool-maintained context index below it
(``gameright.core.sliceindex``). The seed is an index, never a
paste: no doc or code bodies are copied into it. Approach is
written only with ``gameright slice adjust approach``, never by
hand.

The address is resolved before anything is written, and the
written card is read back and judged against the map: a door
the routes do not declare, a job the door does not carry, a
system the door declares that the code-map does not, or a door
or job doc that does not stand on disk refuses the seed in
plain words, naming each miss — an address wrong by one letter
(the house's ``door:roadmap`` specimen, GR #1200) fails here,
at open, not later in someone's reading.
"""
from __future__ import annotations
from ..statusdoors import DoorMap, read_map_checkout
from .build_plan import (
    build_plan,  # noqa: F401
    handoff,  # noqa: F401
    law_lines,  # noqa: F401
    plan,  # noqa: F401
    start,  # noqa: F401
)
from .rel import (
    CODE_SUFFIXES,  # noqa: F401
    INTRO,  # noqa: F401
    KEPT_HEADS,  # noqa: F401
    MARKER,  # noqa: F401
    MAX_CANDS,  # noqa: F401
    MAX_KEY_FILES,  # noqa: F401
    MAX_PATHS,  # noqa: F401
    NAMED_RE,  # noqa: F401
    REL,  # noqa: F401
    TICK_RE,  # noqa: F401
    _door_job,  # noqa: F401
    _routes,  # noqa: F401
    address_problems,  # noqa: F401
    default_kept,  # noqa: F401
    kept_block,  # noqa: F401
    plan_path,  # noqa: F401
)
from .seed import (
    ensure,  # noqa: F401
    is_slice_worktree,  # noqa: F401
    render,  # noqa: F401
    seed,  # noqa: F401
)
