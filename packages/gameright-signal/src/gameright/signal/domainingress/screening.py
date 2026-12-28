from __future__ import annotations
import re
from dataclasses import dataclass
from .gist import gist_line


#: The screen's marker: a matched span is replaced by
#: this, naming the pattern class that took it. The
#: marker is the only trace a screened span leaves.
SCREEN_MARKER = "[screened: {cls}]"


#: The safety screen's pattern classes, in standing
#: order: (class name, pattern). Mechanical shapes only
#: — the forms a credential or private string takes,
#: never a list of values. A span matching any class is
#: screened whatever else it also is.
SCREEN_CLASSES: tuple[tuple[str, str], ...] = (
    ("private-key-block",
     r"-----BEGIN [A-Z ]*PRIVATE KEY-----"
     r"(?:.*?-----END [A-Z ]*PRIVATE KEY-----)?"),
    ("bearer-token",
     r"Bearer\s+[A-Za-z0-9._~+/=-]{8,}"),
    ("token-shape",
     r"(?:gh[pousr]_[A-Za-z0-9_]{20,}"
     r"|github_pat_[A-Za-z0-9_]{20,}"
     r"|AKIA[0-9A-Z]{16}"
     r"|sk-[A-Za-z0-9]{20,}"
     r"|xox[baprs]-[A-Za-z0-9-]{10,}"
     r"|eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,})"),
    ("credential-assignment",
     r"(?i)\b(?:api[_-]?key|access[_-]?token|auth[_-]?token"
     r"|client[_-]?secret|password|passwd|secret)\b\s*[:=]\s*\S+"),
    ("basic-auth-url",
     r"[a-zA-Z][a-zA-Z0-9+.-]*://[^\s/:@]+:[^\s/@]+@"),
)


_SCREENERS: tuple[tuple[str, re.Pattern], ...] = tuple(
    (name, re.compile(pattern, re.DOTALL))
    for name, pattern in SCREEN_CLASSES
)


#: The ambiguous-case check's table: (marker, flag), one
#: row per flag the check can land. Every flag named here
#: must stand in ``domainschema.FIGURE_FLAGS`` — the
#: schema's CHECK enforces the set on the row, and the
#: shape tests pin the table against it, so the check
#: can never land a value the row refuses. The 🤦 is the
#: first row, as it is the set's first member.
AMBIGUOUS_CASES: tuple[tuple[str, str], ...] = (
    ("🤦", "facepalm"),
)


def screen(text: str) -> tuple[str, tuple[str, ...]]:
    """One pass of the safety screen over a text: every
    span matching a pattern class replaced by the class's
    marker. Returns the screened text and the classes hit,
    in the classes' standing order — names only, a matched
    value stands in neither."""
    hit: list[str] = []
    out = text
    for name, pattern in _SCREENERS:
        out, count = pattern.subn(
            SCREEN_MARKER.format(cls=name), out)
        if count:
            hit.append(name)
    return out, tuple(hit)


def ambiguous_flags(text: str) -> tuple[str, ...]:
    """The ambiguous-case check over a text: the flags
    whose marker stands in it, in the table's order.
    The check reads the text it is given — the route
    runs it on the input, as it arrives (the Author's
    ruling, GR #2422), so a marker the gist drops or
    a model strips lands its flag all the same."""
    return tuple(
        flag for marker, flag in AMBIGUOUS_CASES if marker in text
    )


@dataclass(frozen=True)
class ProcessedText:
    """One input's processing, whole: the body the route
    stores, the flags the check landed on it, and the
    screen classes hit along the way (names only)."""

    body: str
    flags: tuple[str, ...]
    screened: tuple[str, ...]


def process_text(raw: str, gist=None) -> ProcessedText:
    """The route's processing, whole: screen in, the
    ambiguous-case check over the input, the gist,
    and screen out. The check stands on the input
    (the Author's ruling, GR #2422): it reads the
    screened input as it arrives, before the gist
    touches it, so nothing a condensation does —
    extract or model — can un-land a flag the input
    carries. The screen runs on both sides of the
    gist because the gist works on the screened text
    and the stored text is the screened output — a
    credential-shaped span reaches the store by
    neither path. The gist is the route's standing
    extractive clause condenser unless a condenser
    is named (the model condenser, where a caller
    engages it)."""
    screened_in, hit_in = screen(raw)
    flags = ambiguous_flags(screened_in)
    condensed = gist_line(screened_in, gist)
    body, hit_out = screen(condensed)
    screened = tuple(
        name for name, _ in SCREEN_CLASSES
        if name in hit_in or name in hit_out
    )
    return ProcessedText(body=body, flags=flags, screened=screened)
