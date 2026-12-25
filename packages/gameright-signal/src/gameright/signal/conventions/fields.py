from __future__ import annotations
import re
from datetime import datetime
from zoneinfo import ZoneInfo


HOUSE_TZ = ZoneInfo("America/Chicago")


TRIGGERS = ("on-merge", "on-finish", "on-gate-release")


WAIT_LABELS = ("blocked", "needs-design-decision", "awaiting-verdict", "waiting-external")


#: The posture labels (issues #1603, #1607): the second
#: label family, naming not a wait but the worker's
#: epistemic posture toward the work. ``audit`` is
#: read-only investigation — its workers are Audit
#: workers, drawing no seat against any pool; ``blind``
#: is the input-quarantined run — the worker's only
#: input is the minimal brief, and the issue's face is
#: output until the run ends. Both are commissioned-form
#: work: neither stands in any pool's draw, and neither
#: derives as build work awaiting a seat. The spec is
#: the canonical definition — name, colour, and the
#: one-line meaning — exactly as the labels stand on
#: the boards; a board reconciling its labels reads
#: them from here.
POSTURE_LABELS = {
    "audit": (
        "0e8a16",
        "Worked read-only under the investigation protocol by Audit workers "
        "(no slot drawn); ends at a filing",
    ),
    "blind": (
        "5319e7",
        "Blind protocol: worker input is the minimal brief only; "
        "the face is output until the run ends",
    ),
}


_FIELD_RE = re.compile(
    r"^\s*(?:[-*]\s*)?(?:"
    r"\*\*([A-Za-z][\w /-]*?):\*\*\s*"  # **Key:** value — colon inside the bold
    r"|\*\*([A-Za-z][\w /-]*?)\*\*\s*:\s*"  # **Key**: value — colon outside
    r"|([A-Za-z][\w /-]*?)\s*:\s*"  # Key: value — plain
    r")(.+?)\s*$"
)


def parse_fields(text: str) -> dict[str, str]:
    """Every ``key: value`` line in a text, keys lower-cased."""
    fields: dict[str, str] = {}
    for line in text.splitlines():
        match = _FIELD_RE.match(line)
        if match:
            key = next(group for group in match.groups()[:3] if group is not None)
            fields.setdefault(key.strip().lower(), match.group(4).strip())
    return fields


def find_block(text: str, *needles: str) -> str:
    """The segment from the first line containing any needle to the
    next heading (or end of text). Convention records live in their
    own headed section or comment; the block is that section."""
    lines = text.splitlines()
    start = None
    for idx, line in enumerate(lines):
        if any(needle.lower() in line.lower() for needle in needles):
            start = idx
            break
    if start is None:
        return ""
    end = len(lines)
    for idx in range(start + 1, len(lines)):
        if lines[idx].lstrip().startswith("#"):
            end = idx
            break
    return "\n".join(lines[start:end])


_ZONE_ABBREV = {
    "CST": "America/Chicago",
    "CDT": "America/Chicago",
    "UTC": "UTC",
    "Z": "UTC",
}


def parse_time(text: str) -> float | None:
    """Parse the house's time forms to an epoch: ISO 8601, or
    ``YYYY-MM-DD HH:MM`` with a zone abbreviation (CST/CDT read as
    America/Chicago wall time). Unparseable → None, never a guess."""
    text = text.strip().strip(".,;")
    if not text:
        return None
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=HOUSE_TZ)
        return parsed.timestamp()
    except ValueError:
        pass
    match = re.match(r"^(\d{4}-\d{2}-\d{2})[ T](\d{2}:\d{2})(?::(\d{2}))?\s*([A-Za-z]{1,4})?$", text)
    if match:
        zone = ZoneInfo(_ZONE_ABBREV.get((match.group(4) or "CST").upper(), "America/Chicago"))
        stamp = f"{match.group(1)} {match.group(2)}:{match.group(3) or '00'}"
        try:
            return datetime.strptime(stamp, "%Y-%m-%d %H:%M:%S").replace(tzinfo=zone).timestamp()
        except ValueError:
            return None
    return None
