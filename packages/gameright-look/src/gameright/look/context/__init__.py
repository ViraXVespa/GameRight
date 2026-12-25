"""``gameright look context``: assemble a bounded context packet for a target.

This is the rebuild of the demo's slice.py packet idea as a first-class
command (CONVENTIONS.md): instead of a multi-step ritual that pasted
~152 KB of routing docs into a session, one call reads a declared set of
sources from a tree — routes, the codemap, the generated catalog, the
root docs, the design docs, and file names — and prints only the parts
that match the target, in priority order, inside a hard size cap. The
contract kit then applies the stdout budget on top, so the best material
is what survives on stdout and the full packet lands in the detail file.

``build_packet`` is pure (tree in, packet out) so it is testable without
the CLI; ``context`` is the thin handler the registry points at.

Sources are declared, not discovered by convention creep: the first
existing candidate wins, and absent sources are named in the packet —
never an error. An unknown target or a missing root still returns a
plain-words packet with status INFO, and a missing root is disclosed
in the header block on every path — matched or not (issue #554).
"""
from __future__ import annotations
from .limits import (
    MAX_CODEMAP_ROWS,  # noqa: F401
    MAX_COMMANDS,  # noqa: F401
    MAX_DOC_SECTIONS,  # noqa: F401
    MAX_FILES,  # noqa: F401
    MAX_LINE_CHARS,  # noqa: F401
    MAX_PACKET_BYTES,  # noqa: F401
    MAX_ROUTE_BLOCKS,  # noqa: F401
    MAX_SECTION_LINES,  # noqa: F401
    PRUNE_DIRS,  # noqa: F401
    Packet,  # noqa: F401
)
from .packet import (
    _default_root,  # noqa: F401
    build_packet,  # noqa: F401
    context,  # noqa: F401
)
from .sources import os_walk_sorted  # noqa: F401
