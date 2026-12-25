from __future__ import annotations
import re
from ..found import Found, _clip, _root


# The map-moving vocabulary: the design's five
# (verified, live, passing, drained, landed) and the
# state words the receipts channel actually moves
# the map with. A unit asserting any of them is a
# claim, and owes the block.
MAP_MOVING = (
    "verified", "live", "passing", "drained", "landed",
    "merged", "closed", "shipped", "published",
    "released", "green", "complete", "completed",
)


_MAP_MOVING_RE = re.compile(
    r"\b(" + "|".join(MAP_MOVING) + r")\b", re.IGNORECASE
)


_FIELD_RE = re.compile(
    r"^\s*(?:[-*]\s*)?\**"
    r"(substrate|evidence|provenance|figure)"
    r"\**\s*:\**\s*(.*)$",
    re.IGNORECASE,
)


_HEADING_RE = re.compile(r"^#{1,6}\s")


_BULLET_RE = re.compile(r"^[-*]\s")


_FENCE_RE = re.compile(r"^\s*```")


def split_units(text: str) -> list[str]:
    """The units of one claims source: top-level
    bullets and blank-line-separated paragraphs.
    Headings and fenced code are separators, never
    units — a heading asserts nothing, and a code
    fence is an exhibit, not a claim. A blank line
    closes a unit; a top-level bullet opens a new
    one even without a blank line before it (the
    receipts channel's shape)."""
    units: list[str] = []
    current: list[str] = []

    def flush() -> None:
        if current:
            joined = "\n".join(current).strip()
            if joined:
                units.append(joined)
            current.clear()

    in_fence = False
    for line in text.splitlines():
        if _FENCE_RE.match(line):
            flush()
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if _HEADING_RE.match(line):
            flush()
            continue
        if _BULLET_RE.match(line):
            flush()
            current.append(line)
            continue
        if not line.strip():
            flush()
            continue
        current.append(line)
    flush()
    return units


def parse_block(unit: str) -> dict:
    """The evidence block one unit carries, if any:
    the substrate / evidence / provenance / figure
    lines, in whatever bullet or bold dress the
    channel writes them in. The evidence kind is
    the first word of its value — ``rendered`` or
    ``flag``; any other word is no kind at all."""
    block: dict = {}
    for line in unit.splitlines():
        field = _FIELD_RE.match(line)
        if field:
            block[field.group(1).lower()] = field.group(2).strip()
    kind = None
    raw_kind = block.get("evidence")
    if raw_kind:
        first = re.split(r"[\s(]", raw_kind.strip().lower(), 1)[0]
        if first in ("rendered", "flag"):
            kind = first
    block["kind"] = kind
    return block


def parse_claims(source: str, text: str) -> list[dict]:
    """Every map-moving claim in one source's text,
    each with the block it carries (or does not).
    Judgement about substrates lives in the run
    below; this reads the shape."""
    claims: list[dict] = []
    for unit in split_units(text):
        if not _MAP_MOVING_RE.search(unit):
            continue
        first_line = unit.splitlines()[0].strip()
        claims.append(
            {
                "source": source,
                "text": _clip(first_line, 110),
                "block": parse_block(unit),
                "defects": [],
                "weak": False,
                "unresolved": None,
                "unreached": None,
                "compared": None,
            }
        )
    return claims
