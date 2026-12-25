from __future__ import annotations
import re
from .. import statusgates, statuspacket


STORE_REL = "dispatch.d"


STORE_README = "README.md"


STORE_MARKER = "dispatch store"


REGISTRY_STATES = statusgates.STATES


_TITLE_RE = re.compile(r"^#\s+(.+?)\s*$")


_FIELD_RE = re.compile(r"^-\s+\*\*(.+?):\*\*\s*(.*)$")


_HEADING_RE = re.compile(r"^##\s+(.+?)\s*$")


_DATE_SHAPE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


_GATE_PAIR_RE = re.compile(r"(G-[A-Za-z0-9-]+)\s+([A-Za-z]+)")


_COMMENT_URL_RE = re.compile(
    r"^https://github\.com/([^/\s]+)/([^/\s]+)/"
    r"(?:issues|pull)/(\d+)#issuecomment-(\d+)$"
)


_ISSUE_URL_RE = re.compile(
    r"^https://github\.com/([^/\s]+)/([^/\s]+)/issues/(\d+)$"
)


_PULL_URL_RE = re.compile(
    r"^https://github\.com/([^/\s]+)/([^/\s]+)/pull/(\d+)$"
)


_FILE_CITE_RE = re.compile(
    r"^file:(.+?)(?:#L(\d+)(?:-L(\d+))?)?$"
)
