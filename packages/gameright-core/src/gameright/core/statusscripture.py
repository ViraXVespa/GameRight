"""The ruling records, verified against the sources
they cite (issue #675).

The house's ruling records — the approval-gates
registry, the open-decisions register, and
``MEMORY.md``'s ruling sections — lead with the
Author's verbatim sentences, each carrying its
citation (a chat and date, a daily-note line, a
memory citation). The neighbouring checks guard the
records' form: gates-check verifies the registry's
shape, decisions-check verifies that a Decided
entry's citation resolves. Neither reads the quoted
sentence against the source it cites — and that is
the property whose absence the 2026-12-14 scripture
repair spent a programme restoring: of 104 records
audited by hand, 51 carried a defect, and the
verbatim-fidelity classes among them (a quote cut
short, a record carrying no verbatim at all) were
found by an agent recovering her sentences and
comparing by eye. New ruling records are written
constantly; the defect class re-enters with each
one. This check is that comparison, mechanized.

The corpus is the house's ruling records, per the
Author's scope split (2026-12-15): the gates
registry, the decisions register, and the memory
file. The theoviralogy corpus is explicitly out of
scope — the Holy Office keeps that corpus and its
checking, and this tool neither runs over it nor
cites it as an acceptance case.

``status scripture-check`` parses each surface's
records in that surface's grammar (a gate entry, a
Decided entry, a memory bullet), pairs every quoted
span with the citation its record carries, resolves
the citation to its source text, and tests the span
for exact presence:

- a **file citation** (``file:~/memory/….md``, a
  ``memory/<date>.md#L<line>`` path, a ``MEMORY.md``
  citation) resolves to that file — against the
  citing surface's tree first, then the
  ``--sources`` roots, then the home the memory
  files live in — and a line anchor names where in
  it the span should stand;
- a **date citation** (a chat and date, with no
  file named) resolves to that date's daily note,
  ``memory/<date>.md``, the file the house's own
  recoveries read.

The comparison is exact. The only normalization is
whitespace layout — hand-kept markdown wraps a
quote across lines, in the record and in the source
alike — and it is applied to both sides alike:
every wording character, every punctuation mark,
every transmission mark (``Superceded``, ``tkme``)
must match as written. No normalization touches a
word, so nothing can launder a cut quote into a
match.

The reports are mechanical, and they are
**candidates**, never verdicts:

- **not-found** — the span does not stand in the
  source it cites (or stands far from the line its
  citation names): a candidate misquote, or a
  candidate wrong citation.
- **truncated** — the span stands in the source as
  only part of the source's quoted sentence: the
  check prints what the source carries beyond the
  span — the continuation after it, the opening
  before it, or both. (A span standing unquoted in
  its source is verified on presence alone: with no
  quoted sentence to compare against, the check
  claims no truncation.)
- **gloss-only** — a ruling record carrying no
  cited quoted span at all: no verbatim of hers
  stands in it. A record that declares itself on
  its face (``house gloss only``, ``no verbatim
  preserved`` — the repair's own honest mark) is
  named as **declared**, not counted a candidate:
  the mark is the disposition, and the check
  honours it.
- **unresolved-source** — the cited source could
  not be read, so the span cannot be verified
  against it; named with the path, never passed
  over.

Whether a gloss's word is load-bearing, and
whether two rulings were fused into one record,
stay agentic judgements — the check emits the
verbatim-fidelity candidates those judgements
start from, and claims nothing about them. The
section's state is ``sound`` when no candidate
stands, ``defective`` when any does, and
``unverified`` when a surface could not be read —
never an empty pass over a surface the check did
not read — and the run fails on any state but
sound, in the RESULT discipline of gates-check
and decisions-check.

The surfaces resolve in order: ``--surface PATH``
(repeatable) names them directly and the config is
not loaded at all; otherwise the gates registry
(the ``gates:`` path, or ``gates.md`` at the root),
the decisions register (the ``decisions:`` path,
or ``open-decisions.md`` at the root), and
``MEMORY.md`` at the home directory.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status scripture-check`` is a **read** — it reads
the records and the sources they cite, and writes
nothing.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path

from . import statuspacket
from .found import Found, _clip, _root
from .statuspacket import _iso
from .statusreport import _resolve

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

PROVENANCE = (
    "the ruling records read from {surfaces} at {at}, "
    "and every cited source read from its own file in "
    "the same run — the records are verified against "
    "their sources, never edited"
)


def _layout(text: str) -> str:
    """The layout form of a text: every whitespace
    run collapsed to one space. Wording characters —
    letters, punctuation, transmission marks — are
    untouched; this is the markdown line-wrap, and
    nothing else, taken out of the comparison."""
    return re.sub(r"\s+", " ", text).strip()


def _paragraphs(text: str) -> list[tuple[int, int, str]]:
    """The text's paragraphs as (first line, last
    line, layout form), 1-based: the units a quoted
    sentence stands in, in the daily notes and the
    registers alike."""
    out: list[tuple[int, int, str]] = []
    start: int | None = None
    buf: list[str] = []
    lines = text.splitlines()
    for lineno, line in enumerate(lines, 1):
        if line.strip():
            if start is None:
                start = lineno
                buf = []
            buf.append(line)
        elif start is not None:
            out.append((start, lineno - 1, _layout("\n".join(buf))))
            start = None
    if start is not None:
        out.append((start, len(lines), _layout("\n".join(buf))))
    return out


# ---------------------------------------------------------------------------
# the parse — pure over a surface's text. A record is
# one ruling's entry in the surface's own grammar,
# with the quoted spans and citations it carries.
# ---------------------------------------------------------------------------


def _blocks(text: str) -> list[tuple[str, str]]:
    """The surface split at its ``## `` headings:
    (heading line, block text) pairs, the preamble
    first under an empty heading."""
    blocks: list[tuple[str, str]] = []
    heading = ""
    buf: list[str] = []
    for line in text.splitlines():
        if line.startswith("## "):
            blocks.append((heading, "\n".join(buf)))
            heading = line
            buf = [line]
        else:
            buf.append(line)
    blocks.append((heading, "\n".join(buf)))
    return blocks


def _record_name(first_line: str) -> str:
    """A record's name from its first line: its bold
    head when it carries one, else its opening words."""
    line = _RECORD_START_RE.sub("", first_line.strip())
    bold = re.match(r"\*\*(.+?)\*\*", line)
    if bold:
        return bold.group(1).strip().rstrip(".:")
    return _clip(_layout(line), 70)


def _split_records(block: str) -> list[str]:
    """A block's records: each opens on a top-level
    bullet or numbered line and carries its
    continuation lines. An italic parenthetical note
    (the registers' repair notes) closes the record
    it follows without joining it."""
    records: list[str] = []
    current: list[str] | None = None
    for line in block.splitlines()[1:]:
        if _RECORD_START_RE.match(line):
            if current:
                records.append("\n".join(current))
            current = [line]
        elif line.startswith("*(") or line.strip() == "---":
            if current:
                records.append("\n".join(current))
            current = None
        elif current is not None:
            current.append(line)
    if current:
        records.append("\n".join(current))
    return records


def parse_records(kind: str, text: str) -> list[dict]:
    """The surface's ruling records, in file order.
    Each: its name, its full text, and the date its
    section heading carries (the fallback citation
    for a record that carries none of its own). The
    grammars: a gates surface's records are its
    ``## G-N · title`` entries, plus the bold-led
    entries of its removed-gates section; a
    decisions surface's records are the entries of
    its ``## Decided`` sections; a memory surface's
    records are its top-level bullets; any other
    surface's records are its ``## `` sections."""
    records: list[dict] = []
    for heading, block in _blocks(text):
        if kind == "gates":
            gate = _GATE_HEADING_RE.match(heading)
            if gate:
                records.append(
                    {
                        "name": (
                            f"{gate.group(1)} · "
                            f"{gate.group(2).strip()}"
                        ),
                        "text": block,
                        "section_date": None,
                    }
                )
            elif "Removed" in heading:
                starts = list(
                    re.finditer(
                        r"(?m)^\*\*(G-[\w-]+)\s+—\s*(.*?)\*\*",
                        block,
                    )
                )
                for i, match in enumerate(starts):
                    end = (
                        starts[i + 1].start()
                        if i + 1 < len(starts)
                        else len(block)
                    )
                    records.append(
                        {
                            "name": (
                                f"{match.group(1)} · "
                                f"{match.group(2).strip().rstrip('.:')}"
                            ),
                            "text": block[match.start():end],
                            "section_date": None,
                        }
                    )
            continue
        if kind == "decisions":
            if not heading.lstrip("# ").startswith("Decided"):
                continue
            date = _DATE_RE.search(heading)
            for record_text in _split_records(block):
                records.append(
                    {
                        "name": _record_name(
                            record_text.splitlines()[0]
                        ),
                        "text": record_text,
                        "section_date": (
                            date.group(1) if date else None
                        ),
                    }
                )
            continue
        if kind == "memory":
            for record_text in _split_records(block):
                records.append(
                    {
                        "name": _record_name(
                            record_text.splitlines()[0]
                        ),
                        "text": record_text,
                        "section_date": None,
                    }
                )
            continue
        if heading:
            records.append(
                {
                    "name": heading.lstrip("# ").strip(),
                    "text": block,
                    "section_date": None,
                }
            )
    return records


def _citations(record: dict) -> list[dict]:
    """The record's citations, in text order: file
    citations (a ``.md`` path carrying a directory,
    or the memory file's own name, standing after a
    citation cue or inside a parenthetical — a path
    merely mentioned in prose, or set in backticks,
    is no citation) and date citations. Each carries
    its position, for the pairing below."""
    text = record["text"]
    found: list[dict] = []
    for match in _FILE_CITE_RE.finditer(text):
        start = match.start()
        before = text[:start]
        if "`" in before:
            # A path inside a backticked span is a
            # mention, not a citation.
            if before.count("`") % 2 == 1:
                continue
        window = text[max(0, start - 40):start]
        in_parens = window.rfind("(") > window.rfind(")")
        if not (
            _FILE_CUE_RE.search(window)
            or in_parens
            or text[max(0, start - 5):start]
            .rstrip()
            .endswith("file:")
        ):
            continue
        found.append(
            {
                "kind": "file",
                "path": match.group(1),
                "line": (
                    int(match.group(2)) if match.group(2) else None
                ),
                "pos": start,
            }
        )
    for match in _DATE_RE.finditer(text):
        found.append(
            {
                "kind": "date",
                "date": match.group(1),
                "pos": match.start(),
            }
        )
    if not found and record.get("section_date"):
        found.append(
            {
                "kind": "date",
                "date": record["section_date"],
                "pos": -1,
            }
        )
    return sorted(found, key=lambda c: c["pos"])


def _spans(record: dict) -> list[dict]:
    """The record's quoted spans, each paired with
    its citation: the record's file citation when it
    carries one (a record citing a file cites it for
    its quotes), else the citation nearest the span,
    else the section's date. A span with nothing to
    pair with is uncited and does not count."""
    citations = _citations(record)
    spans: list[dict] = []
    files = [c for c in citations if c["kind"] == "file"]
    for match in _QUOTE_RE.finditer(record["text"]):
        quote = match.group(1) or match.group(2) or ""
        if (
            len(quote.strip()) < 3
            or len(quote) > 2000
            or "\n\n" in quote
            or not re.search(r"[A-Za-z0-9]", quote)
        ):
            continue
        pool = files or citations
        citation = None
        if pool:
            citation = min(
                pool,
                key=lambda c: (
                    abs(c["pos"] - match.start())
                    if c["pos"] >= 0
                    else 1 << 30
                ),
            )
        spans.append({"quote": quote, "citation": citation})
    return spans


def _is_ruling_record(kind: str, record: dict) -> bool:
    """Whether a record purports to record a ruling.
    A gates or decisions entry does by construction;
    a memory bullet or a generic section does when it
    carries a cited span or an attribution to her —
    a date beside her name, her ruling or word named,
    a verbatim claimed."""
    if kind in ("gates", "decisions"):
        return True
    if _spans(record):
        return True
    return bool(_ATTRIB_RE.search(record["text"]))


# ---------------------------------------------------------------------------
# the verification — pure over the source's text.
# ---------------------------------------------------------------------------


def _verify_span(
    quote: str, source_text: str, anchor: int | None
) -> tuple[str, str, str]:
    """(outcome, detail, extra) for one span against
    its source. The span is searched in layout form;
    a line anchor prefers the paragraph standing at
    the cited line, and a span standing only far from
    its anchor is reported not-found there — the
    citation names a place, and a span somewhere else
    in the file is a candidate wrong citation. Inside
    the standing paragraph, the source's quoted
    sentence around the match is the utterance the
    span is judged against: equal is verified; a
    proper part is truncated, with what the source
    carries beyond the span as the extra. A span
    standing unquoted is verified on presence."""
    span = _layout(quote)
    paragraphs = _paragraphs(source_text)
    hits = [
        (start, text)
        for start, _end, text in paragraphs
        if span in text
    ]
    if not hits:
        return "not-found", "", ""
    start, para = hits[0]
    if anchor is not None:
        start, para = min(hits, key=lambda h: abs(h[0] - anchor))
        if abs(start - anchor) > _ANCHOR_TOLERANCE:
            return (
                "not-found",
                (
                    f"the span stands at line {start} of the "
                    f"source, not at the cited line {anchor}"
                ),
                "",
            )
    at = para.find(span)
    end = at + len(span)
    left = para.rfind('"', 0, at)
    right = para.find('"', end)
    if left >= 0 and right >= 0:
        utterance = para[left + 1:right]
        if utterance == span:
            return "verified", "", ""
        if utterance.startswith(span):
            return "truncated", "after", utterance[len(span):]
        if utterance.endswith(span):
            return (
                "truncated",
                "before",
                utterance[: len(utterance) - len(span)],
            )
        if span in utterance:
            return "truncated", "both", utterance
    return "verified", "", ""


def _resolve_cited(
    raw: str, surface_path: Path, roots: list[Path]
) -> Path:
    """A cited path resolved to a file: as given when
    absolute, else against the citing surface's
    directory, the named source roots, and the home
    directory, in that order. The first candidate
    that is a file wins; when none is, the surface's
    own directory's candidate is returned, to be
    named in the unresolved report."""
    path = Path(raw).expanduser()
    if path.is_absolute():
        return path
    for base in [surface_path.parent, *roots, Path.home()]:
        candidate = base / path
        if candidate.is_file():
            return candidate
    return surface_path.parent / path


def _source_for(
    citation: dict, surface_path: Path, roots: list[Path]
) -> Path:
    """The source file a citation resolves to: the
    cited file itself, or the daily note of the
    cited date."""
    if citation["kind"] == "file":
        return _resolve_cited(citation["path"], surface_path, roots)
    return _resolve_cited(
        f"memory/{citation['date']}.md", surface_path, roots
    )


# ---------------------------------------------------------------------------
# the section — the verdict over the surfaces read.
# ---------------------------------------------------------------------------


def _check_surface(
    path: Path, roots: list[Path], cache: dict[str, str | None]
) -> dict:
    """One surface's read: its records parsed, every
    cited span verified against its source (sources
    read once per run, through the cache), its
    candidates and declared records named."""
    kind = SURFACE_KINDS.get(path.name, "generic")
    surface: dict = {
        "path": str(path),
        "kind": kind,
        "state": "read",
        "problem": "",
        "records": 0,
        "verified": 0,
        "declared": [],
        "candidates": [],
    }
    if not path.is_file():
        surface["state"] = "unverified"
        surface["problem"] = "the path is not a file"
        return surface
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        surface["state"] = "unverified"
        surface["problem"] = "the file cannot be read as UTF-8 text"
        return surface
    for record in parse_records(kind, text):
        if not _is_ruling_record(kind, record):
            continue
        surface["records"] += 1
        spans = [
            s for s in _spans(record) if s["citation"] is not None
        ]
        if not spans:
            if _DECLARED_RE.search(record["text"]):
                surface["declared"].append(record["name"])
            else:
                surface["candidates"].append(
                    {
                        "kind": "gloss-only",
                        "record": record["name"],
                        "detail": (
                            "carries no cited quoted span — "
                            "no verbatim of hers stands in it"
                        ),
                        "quote": "",
                        "extra": "",
                    }
                )
            continue
        for span in spans:
            source = _source_for(span["citation"], path, roots)
            key = str(source)
            if key not in cache:
                try:
                    cache[key] = source.read_text(
                        encoding="utf-8-sig"
                    )
                except (OSError, UnicodeDecodeError):
                    cache[key] = None
            source_text = cache[key]
            if source_text is None:
                surface["candidates"].append(
                    {
                        "kind": "unresolved-source",
                        "record": record["name"],
                        "detail": (
                            f"the cited source {key} could "
                            "not be read, so the span cannot "
                            "be verified against it"
                        ),
                        "quote": span["quote"],
                        "extra": "",
                    }
                )
                continue
            anchor = span["citation"].get("line")
            outcome, detail, extra = _verify_span(
                span["quote"], source_text, anchor
            )
            if outcome == "verified":
                surface["verified"] += 1
            else:
                surface["candidates"].append(
                    {
                        "kind": outcome,
                        "record": record["name"],
                        "detail": detail,
                        "quote": span["quote"],
                        "extra": extra,
                        "source": key,
                    }
                )
    return surface


def compute_section(
    surfaces: list[dict], moment: datetime
) -> dict:
    """The check's section over its surfaces. Its
    state is ``unverified`` when any surface could
    not be read, ``defective`` when any candidate
    stands, and ``sound`` otherwise."""
    candidates = sum(len(s["candidates"]) for s in surfaces)
    if any(s["state"] == "unverified" for s in surfaces):
        state = "unverified"
    elif candidates:
        state = "defective"
    else:
        state = "sound"
    return {
        "state": state,
        "surfaces": surfaces,
        "counts": {
            "surfaces": len(surfaces),
            "records": sum(s["records"] for s in surfaces),
            "verified": sum(s["verified"] for s in surfaces),
            "candidates": candidates,
            "declared": sum(len(s["declared"]) for s in surfaces),
        },
        "provenance": PROVENANCE.format(
            surfaces=", ".join(s["path"] for s in surfaces),
            at=_iso(moment),
        ),
    }


# ---------------------------------------------------------------------------
# the section's plain-words lines.
# ---------------------------------------------------------------------------


def _candidate_line(surface: dict, candidate: dict) -> str:
    head = (
        f"Scripture check: {Path(surface['path']).name} — "
        f"{candidate['record']}: "
    )
    quote = _clip(_layout(candidate["quote"]), 120)
    if candidate["kind"] == "gloss-only":
        return head + candidate["detail"] + "."
    if candidate["kind"] == "unresolved-source":
        return head + candidate["detail"] + f' — "{quote}"'
    if candidate["kind"] == "not-found":
        where = candidate["detail"] or (
            "the quoted span does not stand in the source "
            "it cites"
        )
        return (
            head
            + f"{where} ({candidate['source']}) — a "
            f'candidate misquote or wrong citation: "{quote}"'
        )
    extra = _clip(_layout(candidate["extra"]), 160)
    if candidate["detail"] == "after":
        return (
            head
            + "the quoted span stands in its source as "
            "only part of the source's sentence — a "
            "candidate truncation; the source "
            f'continues: "{extra}"'
        )
    if candidate["detail"] == "before":
        return (
            head
            + "the quoted span stands in its source as "
            "only part of the source's sentence — a "
            "candidate truncation; the source's "
            f'sentence opens earlier: "{extra}"'
        )
    return (
        head
        + "the quoted span stands in its source as "
        "only part of the source's sentence — a "
        f'candidate truncation; the source carries: "{extra}"'
    )


def section_lines(section: dict) -> list[str]:
    """The verdict in plain words: every candidate
    named with its record, its class and its
    evidence; every declared record named as
    declared; and the boundary stated — the
    candidates are verbatim-fidelity candidates for
    judgement, and the check claims nothing about
    load-bearing words or fused rulings."""
    lines: list[str] = []
    for surface in section["surfaces"]:
        name = Path(surface["path"]).name
        if surface["state"] == "unverified":
            lines.append(
                f"Scripture check: the surface at "
                f"{surface['path']} could not be read "
                f"({surface['problem']}), so its records "
                "are unverified — no verdict should stand "
                "on a surface this run did not read."
            )
            continue
        lines.append(
            f"Scripture check: {name} — "
            f"{surface['records']} ruling record(s), "
            f"{surface['verified']} quoted span(s) "
            "verified against their cited sources, "
            f"{len(surface['candidates'])} candidate(s), "
            f"{len(surface['declared'])} declared "
            "gloss-only."
        )
        for candidate in surface["candidates"]:
            lines.append(_candidate_line(surface, candidate))
        for declared_name in surface["declared"]:
            lines.append(
                f"Scripture check: {name} — "
                f"{declared_name}: declared gloss-only "
                "on its face — named, not a candidate."
            )
    counts = section["counts"]
    if section["state"] == "sound":
        lines.append(
            "Scripture check: every cited quoted span "
            "on the surfaces above stands verbatim in "
            "the source it cites, and every ruling "
            "record carries one or declares itself "
            "gloss-only on its face."
        )
    elif section["state"] == "defective":
        lines.append(
            f"Scripture check: {counts['candidates']} "
            "verbatim-fidelity candidate(s) stand "
            "above. They are candidates for judgement, "
            "not verdicts: whether a gloss's word is "
            "load-bearing, and whether two rulings "
            "were fused into one record, stay agentic "
            "judgements this check does not make."
        )
    return lines


# ---------------------------------------------------------------------------
# the standalone run — no packet, no watermark: the
# surfaces and their sources are read fresh, and the
# exit carries the verdict.
# ---------------------------------------------------------------------------


def run_scripture_check(
    surface_paths: list[Path],
    source_roots: list[Path] | None = None,
    *,
    now: datetime | None = None,
) -> tuple[Found, dict]:
    """(Found, section) for one check over the named
    surfaces. A surface that is not a file, or cannot
    be read as UTF-8 text, leaves the run
    ``unverified`` with the problem named — never an
    empty pass. Nothing is written; the run fails on
    any state but sound."""
    moment = now if now is not None else datetime.now(timezone.utc)
    roots = list(source_roots or [])
    cache: dict[str, str | None] = {}
    surfaces = [
        _check_surface(path, roots, cache)
        for path in surface_paths
    ]
    section = compute_section(surfaces, moment)
    counts = section["counts"]
    lines = [
        f"scripture check over {counts['surfaces']} "
        f"surface(s) ({counts['records']} ruling "
        f"record(s), {counts['verified']} span(s) "
        f"verified, {counts['candidates']} candidate(s), "
        f"{counts['declared']} declared gloss-only)",
    ]
    lines.extend(section_lines(section))
    lines.append(f"provenance: {section['provenance']}.")
    status = "PASS" if section["state"] == "sound" else "FAIL"
    fields = {
        "state": section["state"],
        "surfaces": counts["surfaces"],
        "records": counts["records"],
        "verified": counts["verified"],
        "candidates": counts["candidates"],
        "declared": counts["declared"],
    }
    return Found(lines=lines, status=status, fields=fields), section


def _refusal(ctx, lines: list[str], error: str) -> tuple[str, dict]:
    ctx.out.extend(lines)
    return "FAIL", {"error": error}


def scripture_check(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status scripture-check``."""
    args = ctx.args
    named = [
        str(s) for s in (getattr(args, "surface", None) or [])
    ]
    roots = [
        Path(s).expanduser()
        for s in (getattr(args, "sources", None) or [])
    ]
    if named:
        found, _section = run_scripture_check(
            [Path(s).expanduser() for s in named], roots
        )
        ctx.out.extend(found.lines)
        return found.status, dict(found.fields)
    root = _root(ctx)
    config, problems = statuspacket.load_config(root)
    if problems:
        return _refusal(
            ctx,
            problems + ["The check did not run."],
            "bad-config",
        )
    requester = str(
        getattr(args, "requester", "")
        or statuspacket.DEFAULT_REQUESTER
    )
    watch = statuspacket.resolve_watch(
        config, requester, None, "", ""
    )
    paths = [
        _resolve(root, watch.gates or REGISTRY_REL),
        _resolve(root, watch.decisions or DECISIONS_REL),
        Path.home() / MEMORY_NAME,
    ]
    found, _section = run_scripture_check(paths, roots)
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
