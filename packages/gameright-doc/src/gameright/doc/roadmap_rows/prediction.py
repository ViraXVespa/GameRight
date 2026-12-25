from __future__ import annotations
import re
from dataclasses import dataclass, field as dc_field
from .. import codemap


MEASURED = "measured"


PREDICTED = "predicted"


_PREDICTED_RE = re.compile(r"^Row \(predicted\):\s*(\S+)\s*$")


_SATELLITES_RE = re.compile(r"^Satellites:\s*(.+?)\s*$")


_NONE_RE = re.compile(r"^Row: none\s+—\s*(.+?)\s*$")


_NONE_HYPHEN_RE = re.compile(r"^Row: none\s+-\s*(.+?)\s*$")


def slugify(system: str) -> str:
    """A code-map system name in slug form: the name before
    any ` — ` description, lowercased, every run of
    non-alphanumerics collapsed to one hyphen."""
    name = system.split(" — ", 1)[0].strip().lower()
    return re.sub(r"[^a-z0-9]+", "-", name).strip("-")


def row_slugs(rows: list[codemap.Row]) -> dict[str, str]:
    """slug → system name for every row the code-map declares
    — the vocabulary recorded rows and cache labels are
    judged against."""
    return {slugify(row.system): row.system.split(" — ", 1)[0] for row in rows}


@dataclass
class Prediction:
    """One issue's recorded row, in the settled grammar: a
    predicted primary slug (kind "row") with its satellites,
    or an exception (kind "none") with its reason — a door
    name, `programme`, or the miss reason. `source` is where
    the record stood: "body" or "comment"."""

    kind: str
    slug: str = ""
    satellites: tuple[str, ...] = ()
    reason: str = ""
    source: str = ""


def _parse_record(lines: list[str], start: int) -> Prediction | None:
    """The record beginning at `lines[start]`, or None when
    that line opens no record. A predicted record's
    satellites stand on the line immediately after."""
    line = lines[start]
    m = _PREDICTED_RE.match(line)
    if m:
        satellites: tuple[str, ...] = ()
        if start + 1 < len(lines):
            sm = _SATELLITES_RE.match(lines[start + 1])
            if sm:
                satellites = tuple(
                    s.strip() for s in sm.group(1).split(",") if s.strip()
                )
        return Prediction(kind="row", slug=m.group(1), satellites=satellites)
    m = _NONE_RE.match(line) or _NONE_HYPHEN_RE.match(line)
    if m:
        return Prediction(kind="none", reason=m.group(1))
    return None


def parse_prediction(text: str) -> Prediction | None:
    """The first derivation record standing in a text (an
    issue body or one comment), or None when it carries none.
    The record is found by its opening line, wherever the
    surrounding template prose puts it."""
    if not text:
        return None
    lines = text.splitlines()
    for i in range(len(lines)):
        rec = _parse_record(lines, i)
        if rec is not None:
            return rec
    return None


def find_prediction(
    body: str, comments: list[str]
) -> Prediction | None:
    """An issue's recorded row: the BODY's record wins (the
    birth form); otherwise the first migration derivation
    comment carrying one. The source is named on the result —
    a rendered line never has to guess where a prediction
    came from."""
    rec = parse_prediction(body)
    if rec is not None:
        rec.source = "body"
        return rec
    for comment in comments:
        rec = parse_prediction(comment)
        if rec is not None:
            rec.source = "comment"
            return rec
    return None


def measured_row(
    files: list[str], rows: list[codemap.Row]
) -> tuple[str | None, tuple[str, ...]]:
    """(primary slug, satellite slugs) for one closing PR's
    file list, mapped through the code-map: each file votes
    for its owning row(s); the primary holds the majority of
    votes (ties break by slug, so the answer is stable), the
    other voted rows are satellites. Files no row owns do not
    vote. (None, ()) when no file maps."""
    votes: dict[str, int] = {}
    for path in files:
        for system in codemap.row_owners(path, rows):
            slug = slugify(system)
            votes[slug] = votes.get(slug, 0) + 1
    if not votes:
        return None, ()
    ranked = sorted(votes.items(), key=lambda kv: (-kv[1], kv[0]))
    return ranked[0][0], tuple(sorted(s for s, _ in ranked[1:]))
