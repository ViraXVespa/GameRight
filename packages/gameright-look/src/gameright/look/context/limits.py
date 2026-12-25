from __future__ import annotations
from dataclasses import dataclass, field


# Per-section caps. Together with MAX_PACKET_BYTES they keep the full
# packet ≲12 KB — the detail file included — versus the ~152 KB manual
# assembly this replaces.
MAX_COMMANDS = 8


MAX_ROUTE_BLOCKS = 10


MAX_CODEMAP_ROWS = 10


MAX_DOC_SECTIONS = 5


MAX_SECTION_LINES = 10


MAX_FILES = 20


MAX_LINE_CHARS = 240


MAX_PACKET_BYTES = 12_000


PRUNE_DIRS = {".git", "__pycache__", "_logs", ".venv", "node_modules"}


@dataclass
class Packet:
    """One assembled packet: printable lines plus what produced them."""

    lines: list[str] = field(default_factory=list)
    matches: int = 0
    found: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
