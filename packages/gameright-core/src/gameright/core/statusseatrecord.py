"""The seat-span record itself: its fields, its text
grammar, its parse (issue #1480).

Split from ``statusseat`` at the file cap's seam: this
module carries what a record IS — the identity fields,
the span fields in their standing order, the size
classes — and the two directions of its standing text
(the dispatch store's ``- **key:** value`` grammar, so
the house's record readers meet one form). The append
op and the store resolution live in ``statusseat``;
the table read in ``statusseattable``; the store's
resolution (_store_path) also lives here, so neither
reader imports the append module and no cycle stands.
The parse is
strict by design: any defect — a missing field, a span
that is not a whole non-negative second count, an
unknown build class — raises the record family's
Refusal naming the file and the defect, so no reader
ever renders over a record it could not read.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from . import statuspacket
from .found import _root


class Refusal(Exception):
    """A plain-words refusal: a slug for the fields, a
    message for the reader."""

    def __init__(self, slug: str, message: str):
        super().__init__(message)
        self.slug = slug
        self.message = message


SPAN_FIELDS = (
    "setup",
    "survey",
    "build",
    "prove_cheap",
    "prove_heavy_local",
    "ci_wait",
    "landing",
)
BUILD_CLASSES = ("small", "large")

_FIELD_RE = re.compile(r"^-\s+\*\*(.+?):\*\*\s*(.*)$")
_TITLE_RE = re.compile(r"^#\s+(.+?)\s*$")


@dataclass
class SeatRecord:
    seat: str
    repo: str
    issue: str
    date: str
    build: str
    contention: str
    spans: dict[str, int] = field(default_factory=dict)
    regates: int = 0

    @property
    def total(self) -> int:
        return sum(self.spans[name] for name in SPAN_FIELDS)


def render_record(record: SeatRecord) -> str:
    """The record's standing text: a title, the identity
    fields, and one line per span, in the store's field
    grammar (the dispatch store's ``- **key:** value``
    shape, so the house's record readers meet one form)."""
    lines = [
        f"# Seat span record — {record.seat}",
        "",
        f"- **seat:** {record.seat}",
        f"- **repo:** {record.repo}",
        f"- **issue:** {record.issue}",
        f"- **date:** {record.date}",
        f"- **build:** {record.build}",
        f"- **contention:** {record.contention}",
    ]
    for name in SPAN_FIELDS:
        lines.append(f"- **{name}_s:** {record.spans[name]}")
    lines.append(f"- **regates:** {record.regates}")
    lines.append("")
    return "\n".join(lines)


def parse_record(text: str, where: str) -> SeatRecord:
    """One record's text back into its fields. Any defect
    — a missing field, a span that is not a whole
    non-negative second count, an unknown build class —
    raises Refusal naming the file and the defect: the
    table never renders over a record it could not read."""
    fields: dict[str, str] = {}
    title = ""
    for line in text.splitlines():
        if not title:
            match = _TITLE_RE.match(line)
            if match:
                title = match.group(1)
                continue
        match = _FIELD_RE.match(line)
        if match:
            fields[match.group(1).strip()] = match.group(2).strip()

    def need(key: str) -> str:
        value = fields.get(key, "")
        if not value:
            raise Refusal(
                "malformed-record", f"{where}: the record carries no {key} field"
            )
        return value

    def span(key: str) -> int:
        raw = need(f"{key}_s")
        try:
            value = int(raw)
        except ValueError:
            raise Refusal(
                "malformed-record",
                f"{where}: {key}_s reads {raw!r}, not a whole second count",
            ) from None
        if value < 0:
            raise Refusal(
                "malformed-record", f"{where}: {key}_s is negative ({value})"
            )
        return value

    build = need("build")
    if build not in BUILD_CLASSES:
        raise Refusal(
            "malformed-record",
            f"{where}: build reads {build!r} — one of {', '.join(BUILD_CLASSES)}",
        )
    regates_raw = need("regates")
    try:
        regates = int(regates_raw)
    except ValueError:
        raise Refusal(
            "malformed-record",
            f"{where}: regates reads {regates_raw!r}, not a count",
        ) from None
    if regates < 0:
        raise Refusal(
            "malformed-record", f"{where}: regates is negative ({regates})"
        )
    return SeatRecord(
        seat=need("seat"),
        repo=need("repo"),
        issue=need("issue"),
        date=need("date"),
        build=build,
        contention=fields.get("contention", ""),
        spans={name: span(name) for name in SPAN_FIELDS},
        regates=regates,
    )


STORE_REL = "seat-spans.d"
STORE_README = "README.md"


def _store_path(ctx) -> Path:
    """The store, resolved in the order the module head
    states. With --store the config is never loaded."""
    store = str(getattr(ctx.args, "store", "") or "")
    if store:
        return Path(store).expanduser().resolve()
    root = _root(ctx)
    config, problems = statuspacket.load_config(root)
    if problems:
        raise Refusal(
            "config",
            "the status config could not be read: " + "; ".join(problems),
        )
    requester = str(getattr(ctx.args, "requester", "") or "default")
    watch = statuspacket.resolve_watch(config, requester, None, "")
    if watch.seat_spans:
        return Path(watch.seat_spans).expanduser().resolve()
    return root / STORE_REL
