from __future__ import annotations
import re
from pathlib import Path
from .patterns import _ANCHOR_TOLERANCE, _ATTRIB_RE, _DATE_RE, _FILE_CITE_RE, _FILE_CUE_RE, _QUOTE_RE
from .records import _layout, _paragraphs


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
