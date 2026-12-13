"""The derived row axis of ``gameright doc roadmap`` (#465, as
re-keyed by Vira's adoption ruling, 2026-12-13).

The label families (`roadmap_labels`) say who owns work and
how ready it is; this axis says WHERE the work lives — the
adopting repo's system rows, read off its own code-map
(``design/code-map.md``, parsed by `codemap` under the same
subset discipline). An item's row is DERIVED from its cited
issues, never stored on the item and never hand-labelled as
the source of truth:

- **Measured** — a cited issue's closing PR exists: the PR
  diff's files map through the code-map to rows; the row
  holding the majority of files is the issue's primary row,
  the rest are its satellites.
- **Predicted** — no closing PR yet: the row recorded on the
  issue itself by the filing/migration pass, in the settled
  grammar (HQ, 2026-12-13): a record whose first line is
  ``Row (predicted): <system-slug>``, followed by
  ``Satellites: <slugs>`` where the work is cross-row — or an
  exception line instead of a row: ``Row: none —
  door:<name>`` (doc/design-shaped), ``Row: none —
  programme``, or ``Row: none — <the miss reason>``. The
  record stands in the issue BODY (issues born under the
  revised template) or in a single migration derivation
  COMMENT; the wording is identical in both places. The
  ``row:`` label the pass also applies is a filter CACHE
  only: it must agree with the record, and a disagreement is
  a derivation miss — the label never outranks the record.

A rendered triage line names which kind it carries
(measured / predicted), and the `issues` reconciliation
reports the misses: a prediction a later measurement
contradicts, a cache label disagreeing with (or standing
without) its record, a recorded row the code-map does not
declare. System slugs are the code-map's system names in
slug form. This module is the pure half — parsing, row math,
miss lines; the reads (board, views, merged PRs, the map
file) live in the roadmap module.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field as dc_field

from . import codemap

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


@dataclass
class IssueRow:
    """One cited issue's row evidence: its measured row (from
    its closing PR, when one exists), its recorded prediction
    (when one stands), and its `row:` cache label (when one is
    applied) — the three witnesses the item derivation and
    the miss report judge."""

    num: int
    measured_slug: str | None = None
    measured_satellites: tuple[str, ...] = ()
    pr: int | None = None
    prediction: Prediction | None = None
    label_slug: str | None = None

    def effective(self) -> tuple[str | None, str]:
        """(primary slug, kind): measurement outranks the
        record — a closed issue's row is what its PR touched;
        the prediction is what an open issue carries until
        then. (None, "") when neither witness speaks."""
        if self.measured_slug:
            return self.measured_slug, MEASURED
        if self.prediction is not None and self.prediction.kind == "row":
            return self.prediction.slug, PREDICTED
        return None, ""


@dataclass
class ItemRow:
    """One cited item's derived row: the primary slug its
    cited issues' evidence elects (plurality of issues;
    measured weight, then slug order, break ties), the
    satellite slugs the evidence also touches, and the kinds
    the evidence came in — a rendered line names them, so a
    predicted row never wears a measured row's clothes."""

    slug: str | None = None
    satellites: tuple[str, ...] = ()
    kinds: tuple[str, ...] = ()

    def kind_name(self) -> str:
        return "+".join(self.kinds)


def item_row(issues: list[IssueRow]) -> ItemRow:
    votes: dict[str, int] = {}
    weight: dict[str, int] = {}
    satellites: set[str] = set()
    kinds: list[str] = []
    for issue in issues:
        slug, kind = issue.effective()
        if slug is None:
            continue
        votes[slug] = votes.get(slug, 0) + 1
        if kind == MEASURED:
            weight[slug] = weight.get(slug, 0) + 1
        if kind not in kinds:
            kinds.append(kind)
        if issue.measured_slug:
            satellites.update(issue.measured_satellites)
        if issue.prediction is not None:
            satellites.update(issue.prediction.satellites)
    if not votes:
        return ItemRow()
    ranked = sorted(
        votes.items(),
        key=lambda kv: (-kv[1], -weight.get(kv[0], 0), kv[0]),
    )
    primary = ranked[0][0]
    # Every other row the evidence elected or touched is a
    # satellite of the item; the primary never lists itself.
    satellites.update(s for s in votes if s != primary)
    satellites.discard(primary)
    order = {MEASURED: 0, PREDICTED: 1}
    kinds.sort(key=lambda k: order.get(k, 9))
    return ItemRow(
        slug=primary, satellites=tuple(sorted(satellites)),
        kinds=tuple(kinds),
    )


def miss_lines(issue: IssueRow, valid: dict[str, str]) -> list[str]:
    """The derivation-miss lines one issue's row evidence
    earns: a prediction a measurement contradicts, the cache
    label disagreeing with — or standing without — its
    record, a recorded or cached row the code-map does not
    declare. Plain words, one line per fact, each naming the
    remedy."""
    out: list[str] = []
    pred = issue.prediction
    if (
        pred is not None and pred.kind == "row"
        and issue.measured_slug and pred.slug != issue.measured_slug
    ):
        out.append(
            f"issue #{issue.num}'s recorded row (predicted) "
            f"{pred.slug} is contradicted by its closing PR "
            f"#{issue.pr}'s measured row {issue.measured_slug} — "
            "a derivation miss: correct the record on the issue, "
            "or the code-map row it was read from"
        )
    if pred is not None and pred.kind == "row" and pred.slug not in valid:
        out.append(
            f"issue #{issue.num}'s derivation record names row "
            f"{pred.slug}, which design/code-map.md does not "
            "declare — correct the record, or add the system to "
            "the map"
        )
    if issue.label_slug:
        if issue.label_slug not in valid:
            out.append(
                f"issue #{issue.num} carries row:{issue.label_slug}, "
                "which design/code-map.md does not declare — "
                "relabel it to a declared row, or add the system "
                "to the map"
            )
        if pred is None:
            out.append(
                f"issue #{issue.num} carries row:{issue.label_slug} "
                "but no derivation record stands on its body or "
                "comments — the label is a cache of the record, "
                "not a source: record the row (`Row (predicted): "
                "…`), or drop the label"
            )
        elif pred.kind == "none":
            out.append(
                f"issue #{issue.num} carries row:{issue.label_slug} "
                f"but its derivation record says Row: none — "
                f"{pred.reason} — the label is a cache of the "
                "record and the two disagree (a derivation miss): "
                "drop the label, or correct the record"
            )
        elif pred.slug != issue.label_slug:
            out.append(
                f"issue #{issue.num} carries row:{issue.label_slug} "
                f"but its derivation record names {pred.slug} — "
                "the label is a cache of the record and the two "
                "disagree (a derivation miss): relabel to match "
                "the record, or correct the record"
            )
    return out
