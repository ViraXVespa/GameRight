from __future__ import annotations
import re


REGISTRY_REL = "gates.md"


DECISIONS_REL = "open-decisions.md"


MEMORY_NAME = "MEMORY.md"


SURFACE_KINDS = {
    "gates.md": "gates",
    "open-decisions.md": "decisions",
    "MEMORY.md": "memory",
}


_QUOTE_RE = re.compile(r'"([^"]+)"|“([^”]+)”')


_DATE_RE = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")


_FILE_CITE_RE = re.compile(
    r"((?:~/|/)?[A-Za-z0-9_.@-]+(?:/[A-Za-z0-9_.@-]+)+\.md"
    r"|MEMORY\.md)"
    r"(?:#L(\d+)(?:\s*[-–]\s*L?(\d+))?)?"
)


_FILE_CUE_RE = re.compile(
    r"(?:file:|recorded in|see|at)\s*$", re.IGNORECASE
)


_ATTRIB_RE = re.compile(
    r"(?:\bVira\b[^\n]{0,80}?\d{4}-\d{2}-\d{2}"
    r"|\d{4}-\d{2}-\d{2}[^\n]{0,80}?\bVira\b"
    r"|\bher (?:ruling|word|sentence|standard)\b"
    r"|\bverbatim\b)",
    re.IGNORECASE,
)


_DECLARED_RE = re.compile(r"gloss only|no verbatim", re.IGNORECASE)


_GATE_HEADING_RE = re.compile(r"^##\s+(G-[\w-]+)\s*·\s*(.+?)\s*$")


_RECORD_START_RE = re.compile(r"^(?:- |\d+\.\s)")


_ANCHOR_TOLERANCE = 80
