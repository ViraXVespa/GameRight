"""The closure sweep's record grammar and its
plain-words lines (issue #638).

The grammar reads the named issue's own record:
the numbers its body and comments link, and the
lines that declare work outstanding — an
un-ingested set, an un-presented case, a carved-out
limitation — in the record's own forms. The lines
render the sweep's section in the family's plain
status form: every outstanding item named with its
evidence, every gap named, and the verdict stated
— a clean close, a named waiver, or a sweep the
run could not finish.
"""
from __future__ import annotations

import re

_REF_RE = re.compile(r"#(\d+)")
_LIMITATION_RE = re.compile(
    r"documented limitations?\b|known limitations?\b"
    r"|limitations?\s*:|as an? limitations?\b",
    re.IGNORECASE,
)
_LIMITATION_NEGATED_RE = re.compile(
    r"\bno (?:known )?limitations?\b|limitations?\s*:\s*none\b",
    re.IGNORECASE,
)
_INGEST_FORMS = (
    "not ingested", "not yet ingested",
    "ingest outstanding", "ingest is outstanding",
    "awaiting ingest", "pending ingest", "ingest owed",
)
_PRESENT_FORMS = (
    "not presented", "not yet presented",
    "never presented", "presentation outstanding",
)


def extract_references(text: str) -> list[int]:
    """The issue numbers a text links, in order,
    deduped: every `#NNN` it names."""
    numbers: list[int] = []
    for match in _REF_RE.finditer(text or ""):
        number = int(match.group(1))
        if number not in numbers:
            numbers.append(number)
    return numbers


def _quote(line: str) -> str:
    """A declaring line as the sweep quotes it:
    whitespace folded, capped so one item stays
    one line of the verdict."""
    folded = " ".join(line.split())
    return folded if len(folded) <= 157 else folded[:157] + "…"


def scan_declarations(record: dict) -> list[dict]:
    """The declared outstanding items in an issue
    record: un-ingested sets, un-presented cases
    and carved-out limitations, each with the line
    that declares it and the source it stands in
    (the body, or a comment with its author and
    date). The forms are declaration forms: a line
    that merely mentions a category (a bare
    "un-ingested", a list naming limitations)
    declares nothing — a gate that names waivers
    over mentions teaches its closers to ignore
    it. A line that negates a limitation ("no
    limitations stand") declares nothing either —
    that negation guard is the grammar's named
    limit; every other declaring line is the
    closer's to judge from its quote. Pure over
    the record."""
    sources: list[tuple[str, str]] = [
        ("the issue's body", str(record.get("body") or ""))
    ]
    comments = record.get("comments")
    if isinstance(comments, list):
        for comment in comments:
            if not isinstance(comment, dict):
                continue
            author = comment.get("author")
            login = (
                str(author.get("login"))
                if isinstance(author, dict) and author.get("login")
                else "an unnamed author"
            )
            at = str(comment.get("createdAt") or "")[:10]
            where = f"a comment by {login}"
            if at:
                where += f" at {at}"
            sources.append((where, str(comment.get("body") or "")))
    items: list[dict] = []
    seen: set[tuple[str, str]] = set()
    for where, text in sources:
        for line in text.splitlines():
            lowered = line.lower()
            kind = ""
            if _LIMITATION_RE.search(line) and not (
                _LIMITATION_NEGATED_RE.search(line)
            ):
                kind = "limitation"
            elif "ingest" in lowered and any(
                form in lowered for form in _INGEST_FORMS
            ):
                kind = "un-ingested"
            elif any(form in lowered for form in _PRESENT_FORMS):
                kind = "un-presented"
            if not kind:
                continue
            quoted = _quote(line)
            if (kind, quoted) in seen:
                continue
            seen.add((kind, quoted))
            items.append(
                {"kind": kind, "where": where, "line": quoted}
            )
    return items


_KIND_WORDS = {
    "un-ingested": "an un-ingested set stands declared",
    "un-presented": "an un-presented case stands declared",
    "limitation": "a carved-out limitation stands declared",
}


def section_lines(section: dict) -> list[str]:
    """The sweep in plain words: every outstanding
    item named, every gap named, and the verdict —
    a clean close, a named waiver, or an unfinished
    sweep — stated on the run's face."""
    repo, number = section["repo"], section["issue"]
    target = f"{repo} #{number}"
    lines: list[str] = []
    if section["issue_state"] == "CLOSED":
        lines.append(
            f"Closure sweep: {target} already stands "
            "closed — this sweep reads as its post-close "
            "audit."
        )
    for item in section["items"]:
        kind = item["kind"]
        if kind in ("linked-issue", "linked-pr"):
            what = "issue" if kind == "linked-issue" else "PR"
            lines.append(
                f"Closure sweep: linked {what} "
                f"#{item['number']} · {item['title']} "
                "stands open."
            )
        else:
            lines.append(
                f"Closure sweep: {_KIND_WORDS[kind]} in "
                f"{item['where']}: “{item['line']}”"
            )
    for gap in section["gaps"]:
        lines.append(f"Closure sweep: {gap}.")
    counts = section["counts"]
    if section["state"] == "clean":
        lines.append(
            f"Closure sweep: nothing outstanding stands "
            f"against {target} — no open linked issue or "
            "PR, no declared un-ingested set, un-presented "
            "case or carved-out limitation, and every "
            "source read. A close from here is a clean "
            "close: the sweep, the close's second key, "
            "turns."
        )
    elif section["state"] == "outstanding":
        lines.append(
            f"Closure sweep: closing {target} over the "
            f"{counts['outstanding']} outstanding item(s) "
            "above is a WAIVER, named as such: the close "
            "would record the waiver, not a clean close. "
            "Land or disposition each item first, or "
            "close knowing the waiver stands on the "
            "record."
        )
    else:
        lines.append(
            f"Closure sweep: the sweep over {target} "
            "could not be finished — the gap(s) above "
            "stand unread, so the sweep is unverified "
            "and no close should stand on it."
        )
    return lines
