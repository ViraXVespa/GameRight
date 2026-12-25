from __future__ import annotations
from .patterns import _BARE_REF_RE, _DATE_RE, _ENTRY_START_RE, _FULL_REF_RE, _HEADING_RE, _QUOTE_RE, _URL_RE


def _subject(kind: str, repo: str | None, number: int, raw: str) -> dict:
    return {"kind": kind, "repo": repo, "number": number, "raw": raw}


def parse_subjects(text: str) -> list[dict]:
    """The issue subjects a text names, in order,
    deduplicated: GitHub issue/pull URLs and
    ``owner/repo#N`` references carry their repo; a
    bare ``#N`` names a number on no board this check
    will guess at."""
    found: list[tuple[int, dict]] = []
    url_spans: list[tuple[int, int]] = []
    for match in _URL_RE.finditer(text):
        repo = f"{match.group(1)}/{match.group(2)}"
        found.append(
            (
                match.start(),
                _subject(
                    "pull" if match.group(3) == "pull" else "issue",
                    repo,
                    int(match.group(4)),
                    match.group(0),
                ),
            )
        )
        url_spans.append((match.start(), match.end()))
    for match in _FULL_REF_RE.finditer(text):
        if any(start <= match.start() < end for start, end in url_spans):
            continue
        repo = f"{match.group(1)}/{match.group(2)}"
        found.append(
            (
                match.start(),
                _subject("issue", repo, int(match.group(3)), match.group(0)),
            )
        )
    for match in _BARE_REF_RE.finditer(text):
        if any(start <= match.start() < end for start, end in url_spans):
            continue
        found.append(
            (
                match.start(),
                _subject("bare", None, int(match.group(1)), match.group(0)),
            )
        )
    subjects: list[dict] = []
    seen: set[tuple[str | None, int]] = set()
    for _pos, subject in sorted(found, key=lambda pair: pair[0]):
        key = (subject["repo"], subject["number"])
        if key in seen:
            continue
        seen.add(key)
        subjects.append(subject)
    return subjects


def _fold(text: str) -> str:
    """Whitespace folded to single spaces: the
    register wraps its lines, so a verbatim quote
    stands across line breaks there and on one line
    at its source. The verbatim tests compare folded
    text — the words must match exactly; the
    wrapping may differ."""
    return " ".join(text.split())


def parse_quotes(text: str) -> list[str]:
    """The verbatim spans a text carries, in order:
    straight- or curly-double-quoted, three characters
    or more — the register's ruling quotes run from
    "Fix it." up. Each span is whitespace-folded
    (see ``_fold``)."""
    quotes: list[str] = []
    for match in _QUOTE_RE.finditer(text):
        quotes.append(_fold(match.group(1) or match.group(2)))
    return quotes


def parse_register(text: str) -> dict:
    """The register's entries, in file order, each
    with its section (``open`` / ``decided``), its
    section heading's date (an entry inherits it),
    its own first date, its subjects, its verbatim
    quotes, and its first line as its name. Judgement
    lives in the resolution below; this reads the
    grammar the register is written in."""
    sections: list[dict] = []
    current: dict | None = None
    entry: dict | None = None
    for line in text.splitlines():
        heading = _HEADING_RE.match(line)
        if heading:
            title = heading.group(1).strip()
            lowered = title.lower()
            kind = None
            if lowered.startswith("open"):
                kind = "open"
            elif lowered.startswith("decided"):
                kind = "decided"
            date = _DATE_RE.search(title)
            current = {
                "kind": kind,
                "title": title,
                "date": date.group(1) if date else None,
                "entries": [],
            }
            sections.append(current)
            entry = None
            continue
        if current is None or current["kind"] is None:
            entry = None
            continue
        if _ENTRY_START_RE.match(line):
            entry = {
                "section": current["kind"],
                "section_title": current["title"],
                "section_date": current["date"],
                "lines": [line],
            }
            current["entries"].append(entry)
            continue
        if entry is not None:
            entry["lines"].append(line)
    entries: list[dict] = []
    for section in sections:
        for raw in section["entries"]:
            body = "\n".join(raw["lines"]).strip()
            dates = _DATE_RE.findall(body)
            entries.append(
                {
                    "section": raw["section"],
                    "section_title": raw["section_title"],
                    "date": dates[0] if dates else raw["section_date"],
                    "text": body,
                    "name": body.splitlines()[0].strip()[:110]
                    if body
                    else "(empty entry)",
                    "subjects": parse_subjects(body),
                    "quotes": parse_quotes(body),
                    "defects": [],
                    "notes": [],
                }
            )
    decided_dates = {
        section["date"]
        for section in sections
        if section["kind"] == "decided" and section["date"]
    }
    return {"entries": entries, "decided_dates": decided_dates}


def _subjects_match(left: dict, right: dict) -> bool:
    """Whether two subjects name the same issue: the
    numbers must agree, and the repos must agree
    unless either side names none — a bare reference
    matches by its number, and the verdict line names
    the match it stands on."""
    if left["number"] != right["number"]:
        return False
    if left["repo"] is None or right["repo"] is None:
        return True
    return left["repo"] == right["repo"]


def decided_subjects(entries: list[dict]) -> list[dict]:
    """The subjects the register's Decided entries
    stand for: each entry's first subject, or all of
    them when the entry names exactly one — a decided
    entry's passing mentions are not its subject."""
    subjects: list[dict] = []
    for entry in entries:
        if entry["section"] != "decided" or not entry["subjects"]:
            continue
        if len(entry["subjects"]) == 1:
            subjects.extend(entry["subjects"])
        else:
            subjects.append(entry["subjects"][0])
    return subjects
