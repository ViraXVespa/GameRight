"""The decisions register, checked against the
record, and the continuity lag stamps (incorporation
slice 5, issue #534; the programme is #526, design
§2.4 and §4).

The open-decisions register is where main gathers
what awaits the Author's ruling and what she has
decided. Its failure mode is on the house's record
(2026-12-11): five of thirteen cards in a decision
deck were already decided, because the deck was
built from titles. Two ops guard the surface, and
both are advisory-output by design (design §7): they
name; main and the Author judge.

``status decisions-check`` verifies the register
(``open-decisions.md`` in the coordination project):

- **every Decided entry carries its citation** —
  a date (its own, or its section heading's), and
  the ruling's verbatim or a pointer that resolves:
  a GitHub issue, pull or comment URL, a ``file:``
  citation into the watching tree, or a comment id
  whose repo the entry names. An entry with neither
  half is an **uncited-decision** defect; a pointer
  in no resolvable form is an
  **unresolvable-citation** defect. A Decided entry
  carrying a date and an attributed verbatim quote
  is **cited-in-register** — the register is the
  record of chat rulings — and the verdict line says
  so rather than dressing it as a fetched source. A
  pointer that cannot be read in the run leaves its
  entry **unverified** when nothing else carries the
  citation: a claimed ruling that does not resolve
  is never passed over, and never upgraded.
- **every Open entry is checked against the
  record** — an entry whose subject already stands
  in a Decided entry is an **already-decided**
  defect (the re-ask, caught on the register before
  any deck is built from it); an entry whose cited
  issue stands closed is a **stale-decided** defect.
  Thread activity after an entry that no resolvable
  ruling explains is a **note**, not a defect: a
  ruling standing only on a thread, nowhere on the
  register, is not mechanically distinguishable
  from discussion, and the check names that limit
  instead of inventing a ruling detector.
- **the deck-preparation use** — ``--issue
  owner/repo#N`` (repeatable) answers for one
  proposed card whether a ruling already stands:
  **already-decided** (the register's entry or the
  thread's closure, the citation named),
  **registered-open** (the card is not new; it
  stands on the register as open),
  **undecided** (no ruling this run could resolve
  stands on the register or the thread), or
  **unverified** (the register claims a ruling for
  it whose citation does not resolve — the card is
  neither passed as open nor taken as decided).

The register's grammar is the family's: ``## Open``
and ``## Decided…`` sections; an entry is a bullet,
a numbered line, or a line opening ``DECIDED``,
with its continuation lines. A subject is a GitHub
issue or pull URL, an ``owner/repo#N`` reference, or
a bare ``#N``. A bare ``#N`` — or a desk-word
reference like ``DD #N`` — names a subject but is no
citation this check can resolve: three boards share
the number space, and the check names the ambiguity
rather than guessing a repo for it.

The register path resolves in order: ``--register
PATH`` → the ``decisions:`` path setting in
design/status.yaml (layered top-level / profile
exactly like ``gates:``) → ``open-decisions.md`` at
the watching tree's root. With ``--register`` given
the config is not loaded at all — an unrelated
config problem must not block the read, the
gates-check rule. ``file:`` citations resolve
against the tree that holds the register.

``status lag-check`` reads the lag stamps of design
§4. A hand-kept surface (the memory and continuity
class slice 0's code map labels) carries one
machine-readable stamp line:

    <!-- lag-stamp: reconciled <ISO instant> \
against <source>; bound <N><m|h|d> -->

The stamp names when the surface was last
reconciled, against what source, and the freshness
bound the surface declares for itself. The check
reads each surface the caller names (``--surface
PATH``, repeatable — the stamp duty itself is
declared per surface in the coordination project's
code map) and reports its stamp's age against its
own declared bound: **fresh**, or the defects
**stale** (past the bound), **unstamped** (no stamp
line stands), **malformed-stamp** (a stamp line
that does not parse, two stamp lines, or an instant
in the future). A surface that cannot be read is
**unverified**, never fresh. No surface named is a
plain-words refusal: a lag check over nothing would
be a vacuous pass in the family's founding shape.

Both sections' states follow the family: ``sound``
when nothing stands against them, ``defective``
when a defect does, ``unverified`` when a read the
verdict needs could not be made — and the runs fail
on any state but sound (the card run: on any card
but undecided / registered-open), so a cadence or a
deck preparation can gate on the exit. The framing
prose of the register stays hand-kept and labelled,
exactly as the design leaves it: the check gates
the facts a deck stands on, never its judgement.

MCP classification (see ``gameright.core.mcp.ACCESS``):
both ops are **read** — they read the register, the
cited sources and the named surfaces, and write
nothing.
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import statuspacket
from .found import Found, _gh_json, _root, github_stand_down
from .statuspacket import _iso, _parse_ts
from .statusreport import _resolve

REGISTER_REL = "open-decisions.md"

_HEADING_RE = re.compile(r"^##\s+(.+?)\s*$")
_DATE_RE = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")
_URL_RE = re.compile(
    r"https://github\.com/([^/\s]+)/([^/\s]+)/"
    r"(issues|pull)/(\d+)(?:#issuecomment-(\d+))?"
)
_FILE_CITE_RE = re.compile(r"file:(\S+)")
_FILE_SPAN_RE = re.compile(r"^(.*?)#L(\d+)(?:-L(\d+))?$")
_FULL_REF_RE = re.compile(r"\b([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)#(\d+)\b")
_BARE_REF_RE = re.compile(r"(?<![\w/#])#(\d+)\b")
_COMMENT_ID_RE = re.compile(r"\(comment\s+(\d{6,})\)")
_QUOTE_RE = re.compile(r'"([^"]{3,})"|“([^”]{3,})”')
_CROSS_REF_RE = re.compile(r"\bsee (?:the )?Decided (\d{4}-\d{2}-\d{2})", re.I)
_ENTRY_START_RE = re.compile(r"^(?:-\s|\d+\.\s|DECIDED\b|RESOLVED\b)")
_ISSUE_ARG_RE = re.compile(r"^([^/\s]+)/([^/\s#]+)#(\d+)$")

CHECK_PROVENANCE = (
    "the decisions register read from {path} at {at}; "
    "every citation resolved against its cited source "
    "in this run where the source is one this check "
    "can read — the register is verified, never edited"
)
CARD_PROVENANCE = (
    "the register read from {path} at {at}, and the "
    "issue read through gh in this run"
)
LAG_PROVENANCE = (
    "each surface read at {at}; every stamp's age "
    "computed against the bound the surface itself "
    "declares — the surfaces are verified, never edited"
)


# ---------------------------------------------------------------------------
# the register parse — pure over the register's text.
# ---------------------------------------------------------------------------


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


# ---------------------------------------------------------------------------
# board reads — the one IO seam besides the register
# and surface reads. An issue's state and comments,
# or a problem in plain words.
# ---------------------------------------------------------------------------


def _fetch_issue(repo: str, number: int) -> tuple[dict | None, str | None]:
    """(issue, problem) for one issue through gh: its
    state and creation instant. A source that cannot
    be read is a problem, never a guessed state."""
    data = _gh_json("api", f"repos/{repo}/issues/{number}")
    if not isinstance(data, dict) or not isinstance(data.get("state"), str):
        return None, "the issue could not be read through gh"
    return data, None


def _fetch_comments(repo: str, number: int) -> tuple[list | None, str | None]:
    """(comments, problem) for one issue through gh,
    every page up to ten — rulings are looked for by
    date and by quoted text, and a truncated read
    would hide both. Past the tenth page the read is
    a problem, named, not a silent partial."""
    comments: list = []
    for page in range(1, 11):
        data = _gh_json(
            "api",
            f"repos/{repo}/issues/{number}/comments"
            f"?per_page=100&page={page}",
        )
        if not isinstance(data, list):
            return None, "the issue's comments could not be read through gh"
        comments.extend(data)
        if len(data) < 100:
            return comments, None
    return None, "the issue's comments run past ten pages; the read is capped"


# ---------------------------------------------------------------------------
# citation resolution — a Decided entry's citation,
# resolved in the dispatch family's discipline.
# ---------------------------------------------------------------------------


def _citation_candidates(entry: dict, register: dict) -> list[dict]:
    """One Decided entry's pointer candidates, in
    text order: GitHub URLs, ``file:`` citations,
    comment ids (resolvable only with a repo the
    entry itself names), and register-internal
    cross-references to a Decided section's date."""
    text = entry["text"]
    found: list[tuple[int, dict]] = []
    for match in _URL_RE.finditer(text):
        repo = f"{match.group(1)}/{match.group(2)}"
        if match.group(5):
            found.append(
                (
                    match.start(),
                    {
                        "kind": "comment",
                        "repo": repo,
                        "comment": match.group(5),
                        "raw": match.group(0),
                    },
                )
            )
        else:
            found.append(
                (
                    match.start(),
                    {
                        "kind": "pull" if match.group(3) == "pull" else "issue",
                        "repo": repo,
                        "number": match.group(4),
                        "raw": match.group(0),
                    },
                )
            )
    for match in _FILE_CITE_RE.finditer(text):
        token = match.group(1).rstrip(".,;:")
        span = None
        path = token
        span_match = _FILE_SPAN_RE.match(token)
        if span_match:
            path = span_match.group(1)
            span = (
                int(span_match.group(2)),
                int(span_match.group(3) or span_match.group(2)),
            )
        found.append(
            (
                match.start(),
                {
                    "kind": "file",
                    "path": path,
                    "span": span,
                    "raw": match.group(0),
                },
            )
        )
    repo_hint = next(
        (s["repo"] for s in entry["subjects"] if s["repo"]), None
    )
    for match in _COMMENT_ID_RE.finditer(text):
        if repo_hint:
            found.append(
                (
                    match.start(),
                    {
                        "kind": "comment",
                        "repo": repo_hint,
                        "comment": match.group(1),
                        "raw": match.group(0),
                    },
                )
            )
    for match in _CROSS_REF_RE.finditer(text):
        if match.group(1) in register["decided_dates"]:
            found.append(
                (
                    match.start(),
                    {
                        "kind": "cross-ref",
                        "date": match.group(1),
                        "raw": match.group(0),
                    },
                )
            )
    return [candidate for _pos, candidate in sorted(found, key=lambda p: p[0])]


def _fetch_candidate(
    candidate: dict, root: Path
) -> tuple[str | None, str | None]:
    """(body, problem) for one citation candidate: a
    GitHub body as gh returns it, a file's text (the
    named span when the citation names one), or — for
    a register cross-reference — the register itself,
    which stands as its own source."""
    kind = candidate["kind"]
    if kind == "cross-ref":
        return "", None
    if kind == "file":
        path = _resolve(root, candidate["path"])
        if not path.is_file():
            return None, f"the file {candidate['path']} is not in the tree"
        try:
            text = path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            return None, f"the file {candidate['path']} cannot be read as UTF-8 text"
        if candidate["span"]:
            first, last = candidate["span"]
            sliced = text.splitlines()[first - 1 : last]
            if not sliced:
                return None, (
                    f"the span #L{first}-L{last} of "
                    f"{candidate['path']} names no lines"
                )
            text = "\n".join(sliced)
        return text, None
    if kind == "comment":
        data = _gh_json(
            "api",
            f"repos/{candidate['repo']}/issues/comments/{candidate['comment']}",
        )
    elif kind == "pull":
        data = _gh_json(
            "api", f"repos/{candidate['repo']}/pulls/{candidate['number']}"
        )
    else:
        data = _gh_json(
            "api",
            f"repos/{candidate['repo']}/issues/{candidate['number']}",
        )
    if not isinstance(data, dict) or not isinstance(data.get("body"), str):
        return None, "the cited GitHub source could not be read through gh"
    return data["body"], None


def resolve_decided(entry: dict, register: dict, root: Path) -> None:
    """Resolve one Decided entry's citation, in
    place: sets ``citation`` (``pointer`` /
    ``in-register`` / None), appends the citation
    defects (uncited-decision, unresolvable-citation,
    unresolved-quote), and sets ``unverifiable`` when
    a pointer the citation needs could not be read
    and no verbatim carries the entry."""
    entry["citation"] = None
    if not entry["date"]:
        entry["defects"].append(
            {
                "kind": "uncited-decision",
                "detail": (
                    "carries no date — neither its own nor "
                    "its section heading's — and a citation "
                    "is a date and a source; a decided "
                    "entry with no date cannot be followed "
                    "to when the ruling was given"
                ),
            }
        )
        return
    candidates = _citation_candidates(entry, register)
    if candidates:
        candidate = candidates[0]
        body, problem = _fetch_candidate(candidate, root)
        if problem is None:
            entry["citation"] = "pointer"
            entry["citation_raw"] = candidate["raw"]
            if entry["quotes"] and candidate["kind"] != "cross-ref":
                folded = _fold(body or "")
                if not any(quote in folded for quote in entry["quotes"]):
                    entry["defects"].append(
                        {
                            "kind": "unresolved-quote",
                            "detail": (
                                "carries a verbatim quote its "
                                "cited source does not carry — "
                                f"the source at {candidate['raw']} "
                                "was read in this run and does "
                                "not hold these words word for "
                                "word (whitespace folded: the "
                                "register wraps its lines, its "
                                "sources do not)"
                            ),
                        }
                    )
            return
        if entry["quotes"]:
            entry["citation"] = "in-register"
            entry["notes"].append(
                {
                    "kind": "pointer-unread",
                    "detail": (
                        f"its pointer ({candidate['raw']}) "
                        f"could not be read in this run "
                        f"({problem}); its citation stands "
                        "on the verbatim this register "
                        "records"
                    ),
                }
            )
            return
        entry["unverifiable"] = (
            f"its citation points at {candidate['raw']}, "
            f"which could not be read in this run ({problem})"
        )
        return
    if entry["quotes"]:
        entry["citation"] = "in-register"
        return
    if _BARE_REF_RE.search(entry["text"]) or _COMMENT_ID_RE.search(
        entry["text"]
    ):
        entry["defects"].append(
            {
                "kind": "unresolvable-citation",
                "detail": (
                    "its only pointers are references no "
                    "check can resolve — a bare #N or a "
                    "comment id with no repo named: three "
                    "boards share the number space, and a "
                    "citation must name the source it can "
                    "be followed to (a URL, a file: "
                    "citation, or the ruling's verbatim "
                    "recorded here)"
                ),
            }
        )
        return
    entry["defects"].append(
        {
            "kind": "uncited-decision",
            "detail": (
                "carries a date but no source: neither the "
                "ruling's verbatim nor a pointer that "
                "resolves stands on the entry — a decided "
                "entry whose ruling cannot be followed is "
                "a claim, not a record"
            ),
        }
    )


# ---------------------------------------------------------------------------
# Open entries — checked against the register and
# the boards they point at.
# ---------------------------------------------------------------------------


def resolve_open(
    entry: dict, register: dict, decided: list[dict], root: Path
) -> None:
    """Check one Open entry against the record, in
    place: the register's own Decided entries first
    (already-decided), then the first repo-carrying
    subject's board (stale-decided when the issue
    stands closed; thread movement after the entry
    is a note, the limit named in the module
    docstring)."""
    for subject in entry["subjects"]:
        for other in decided:
            if other is entry:
                continue
            targets = (
                other["subjects"]
                if len(other["subjects"]) == 1
                else other["subjects"][:1]
            )
            if any(_subjects_match(subject, t) for t in targets):
                entry["defects"].append(
                    {
                        "kind": "already-decided",
                        "detail": (
                            f"names {subject['raw']}, which "
                            "the register itself records as "
                            f"decided (the Decided entry "
                            f"dated {other['date'] or '—'}: "
                            f"{other['name']}) — the item is "
                            "not open, whatever this entry "
                            "says"
                        ),
                    }
                )
                return
    subject = next((s for s in entry["subjects"] if s["repo"]), None)
    if subject is None:
        if entry["subjects"]:
            entry["notes"].append(
                {
                    "kind": "no-readable-subject",
                    "detail": (
                        "names no issue this check can read "
                        "(a bare #N names a number on no "
                        "board this check will guess at), "
                        "so its standing on the boards is "
                        "unchecked"
                    ),
                }
            )
        else:
            entry["notes"].append(
                {
                    "kind": "no-subject",
                    "detail": (
                        "names no issue at all — an open "
                        "item the boards cannot speak to; "
                        "it stands as the register's prose "
                        "until it names a subject"
                    ),
                }
            )
        return
    issue, problem = _fetch_issue(subject["repo"], subject["number"])
    if problem is not None:
        entry["unverifiable"] = (
            f"its cited issue {subject['raw']} could not "
            f"be read ({problem})"
        )
        return
    if issue["state"] == "closed":
        entry["defects"].append(
            {
                "kind": "stale-decided",
                "detail": (
                    f"its cited issue {subject['raw']} "
                    "stands closed — the record has moved "
                    "past this entry; an open entry over a "
                    "closed issue is the re-ask in its "
                    "other coat"
                ),
            }
        )
        return
    comments, problem = _fetch_comments(subject["repo"], subject["number"])
    if problem is not None:
        entry["unverifiable"] = (
            f"the thread of {subject['raw']} could not "
            f"be fully read ({problem})"
        )
        return
    entry_date = _parse_ts(entry["date"]) if entry["date"] else None
    moved = False
    for comment in comments:
        if not isinstance(comment, dict):
            continue
        created = _parse_ts(comment.get("created_at"))
        if entry_date is None or created is None or created <= entry_date:
            continue
        moved = True
        break
    if moved:
        entry["notes"].append(
            {
                "kind": "thread-moved",
                "detail": (
                    f"the thread of {subject['raw']} moved "
                    "after this entry and no ruling this "
                    "check can resolve stands on it — the "
                    "entry is named moved, not stale: "
                    "whether a ruling stands there is a "
                    "reading, and this check names the "
                    "limit rather than inventing one"
                ),
            }
        )


# ---------------------------------------------------------------------------
# the register section — resolutions become a
# verdict. Plain words throughout: the register's
# readers are the house, and the Author.
# ---------------------------------------------------------------------------


def compute_section(
    register: dict, register_path: str, moment: datetime, root: Path
) -> dict:
    """Resolve every entry of a parsed register and
    build its section: Decided entries' citations
    first, then Open entries against the record the
    resolutions leave standing. The state is
    defective on any defect, unverified on any
    unverifiable entry, sound otherwise — except an
    empty register, which is defective: a register
    file this grammar reads no entries from has
    drifted from the grammar, and an empty universe
    is never passed over (the family's founding
    refusal, #64)."""
    entries = register["entries"]
    for entry in entries:
        if entry["section"] == "decided":
            resolve_decided(entry, register, root)
    decided = [e for e in entries if e["section"] == "decided"]
    for entry in entries:
        if entry["section"] == "open":
            resolve_open(entry, register, decided, root)
    defects = sum(len(e["defects"]) for e in entries)
    if not entries:
        defects += 1
    unverified = sum(1 for e in entries if e.get("unverifiable"))
    cited = sum(
        1 for e in decided if e.get("citation") and not e["defects"]
    )
    counts = {
        "entries": len(entries),
        "decided": len(decided),
        "open": len(entries) - len(decided),
        "cited": cited,
        "defects": defects,
        "unverified": unverified,
    }
    if defects:
        state = "defective"
    elif unverified:
        state = "unverified"
    else:
        state = "sound"
    return {
        "state": state,
        "register": register_path,
        "provenance": CHECK_PROVENANCE.format(
            path=register_path, at=_iso(moment)
        ),
        "counts": counts,
        "entries": entries,
        "problem": "",
    }


def unverified_section(
    register_path: str, problem: str, moment: datetime
) -> dict:
    """The section for a register that could not be
    read at all: unverified, the problem named."""
    return {
        "state": "unverified",
        "register": register_path,
        "provenance": CHECK_PROVENANCE.format(
            path=register_path, at=_iso(moment)
        ),
        "counts": {
            "entries": 0,
            "decided": 0,
            "open": 0,
            "cited": 0,
            "defects": 0,
            "unverified": 0,
        },
        "entries": [],
        "problem": problem,
    }


def _entry_lines(entry: dict) -> list[str]:
    lines = [f"Decisions check: {entry['name']}"]
    if entry["section"] == "decided" and entry.get("citation"):
        if entry["citation"] == "pointer":
            lines.append(
                "Decisions check: cited — its pointer resolved "
                f"in this run: {entry.get('citation_raw', '')}."
            )
        else:
            lines.append(
                "Decisions check: cited in the register — the "
                "date and the ruling's verbatim stand on the "
                "entry; the register is the record of chat "
                "rulings, and no source outside it was fetched "
                "for it."
            )
    if entry.get("unverifiable"):
        lines.append(
            f"Decisions check: UNVERIFIED — {entry['unverifiable']}."
        )
    for defect in entry["defects"]:
        lines.append(
            f"Decisions check: DEFECT {defect['kind']} — "
            f"{defect['detail']}."
        )
    for note in entry["notes"]:
        lines.append(
            f"Decisions check: note ({note['kind']}) — "
            f"{note['detail']}."
        )
    return lines


def section_lines(section: dict) -> list[str]:
    counts = section["counts"]
    lines: list[str] = []
    if section["problem"]:
        lines.append(
            f"Decisions check: the register at "
            f"{section['register']} could not be read — "
            f"{section['problem']} — so the register is "
            "unverified: a register this check did not read "
            "is never passed over, and no deck may be built "
            "from it on this run's word."
        )
        return lines
    if not section["entries"]:
        lines.append(
            f"Decisions check: the register at "
            f"{section['register']} carries no entries in "
            "the register's shape (## Open / ## Decided "
            "sections; entries as bullets, numbered lines, "
            "or lines opening DECIDED) — the format has "
            "drifted, or this is not the register; the check "
            "cannot report a record it cannot parse."
        )
    for kind, heading in (
        ("decided", "Decided entries:"),
        ("open", "Open entries:"),
    ):
        group = [e for e in section["entries"] if e["section"] == kind]
        if not group:
            continue
        lines.append(f"Decisions check: {heading}")
        for entry in group:
            lines.extend(_entry_lines(entry))
    if section["state"] == "sound":
        lines.append(
            f"Decisions check: the register stands — "
            f"{counts['decided']} decided entries, every one "
            f"cited; {counts['open']} open entries, none of "
            "them decided on the record this run could read."
        )
    elif section["state"] == "unverified":
        lines.append(
            f"Decisions check: {counts['unverified']} of "
            f"{counts['entries']} entries rest on a source "
            "this run could not read — the register is "
            "unverified, and an entry whose citation does "
            "not resolve is neither passed nor taken as "
            "decided."
        )
    else:
        lines.append(
            "Decisions check: the defects above stand in "
            "the register — a deck built from it as it "
            "stands would present decided items as open, "
            "or decided claims no one can follow to their "
            "ruling."
        )
    return lines


# ---------------------------------------------------------------------------
# the standalone runs — no packet, no watermark: the
# register is read fresh, and the exit carries the
# verdict for the deck preparation that consults it.
# ---------------------------------------------------------------------------


def run_decisions_check(
    register_path: Path,
    *,
    now: datetime | None = None,
    root: Path | None = None,
) -> tuple[Found, dict]:
    """(Found, section) for one check over one
    register file. A register that is not a file, or
    cannot be read as UTF-8 text, is ``unverified``
    with the problem named — never an empty pass.
    ``file:`` citations resolve against ``root`` (the
    tree that holds the register, by default).
    Nothing is written; the run fails on any state
    but sound."""
    moment = now if now is not None else datetime.now(timezone.utc)
    tree = root if root is not None else register_path.parent
    register = str(register_path)
    if not register_path.is_file():
        section = unverified_section(
            register, "the path is not a file", moment
        )
    else:
        try:
            text = register_path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            section = unverified_section(
                register,
                "the file cannot be read as UTF-8 text",
                moment,
            )
        else:
            section = compute_section(
                parse_register(text), register, moment, tree
            )
    counts = section["counts"]
    lines = [
        f"decisions check over {section['register']} "
        f"({counts['entries']} entries: {counts['decided']} "
        f"decided, {counts['cited']} cited, {counts['open']} "
        f"open, {counts['defects']} defect(s), "
        f"{counts['unverified']} unverified)",
    ]
    lines.extend(section_lines(section))
    lines.append(f"provenance: {section['provenance']}.")
    status = "PASS" if section["state"] == "sound" else "FAIL"
    fields = {
        "state": section["state"],
        "entries": counts["entries"],
        "decided": counts["decided"],
        "cited": counts["cited"],
        "open": counts["open"],
        "defects": counts["defects"],
        "unverified": counts["unverified"],
        "register": section["register"],
    }
    return Found(lines=lines, status=status, fields=fields), section


def compute_card(
    subject: dict,
    register: dict | None,
    register_problem: str | None,
    root: Path,
) -> tuple[str, list[str]]:
    """One proposed card's verdict: (state, lines),
    the state one of already-decided, registered-open,
    undecided, unverified. The register is read first
    — a ruling the register records settles the card
    without a board read — then the thread: an issue
    standing closed is decided on its own face. A
    claimed ruling whose citation does not resolve
    leaves the card unverified: the re-ask gate
    exists to stop decided items being presented as
    open, and an unresolvable 'decided' is not
    licence to present them either."""
    label = f"{subject['repo']}#{subject['number']}"
    lines = [f"Decisions check: card {label}"]
    if register_problem is not None:
        lines.append(
            f"Decisions check: note — the register could not "
            f"be read ({register_problem}); the card is "
            "answered from the thread alone."
        )
    if register is not None:
        for entry in register["entries"]:
            if entry["section"] != "decided":
                continue
            targets = (
                entry["subjects"]
                if len(entry["subjects"]) == 1
                else entry["subjects"][:1]
            )
            if not any(
                _subjects_match(subject, t) for t in targets
            ):
                continue
            resolve_decided(entry, register, root)
            if entry.get("citation") and not entry["defects"]:
                basis = (
                    "its pointer resolved in this run"
                    if entry["citation"] == "pointer"
                    else "the date and the ruling's verbatim "
                    "stand on the register entry"
                )
                lines.append(
                    f"Decisions check: ALREADY DECIDED — the "
                    f"register records this as decided (the "
                    f"entry dated {entry['date'] or '—'}: "
                    f"{entry['name']}); its citation stands: "
                    f"{basis}. Presenting it as an open "
                    "decision would be the 2026-12-11 re-ask."
                )
                return "already-decided", lines
            problem = entry.get("unverifiable") or (
                "; ".join(
                    f"{d['kind']}: {d['detail']}"
                    for d in entry["defects"]
                )
                or "the entry carries no citation that resolves"
            )
            lines.append(
                f"Decisions check: UNVERIFIED — the register "
                f"claims this as decided (the entry dated "
                f"{entry['date'] or '—'}: {entry['name']}), "
                f"but the claim does not resolve: {problem}. "
                "The card is neither passed as open nor taken "
                "as decided."
            )
            return "unverified", lines
        for entry in register["entries"]:
            if entry["section"] != "open":
                continue
            if any(
                _subjects_match(subject, s)
                for s in entry["subjects"]
            ):
                lines.append(
                    "Decisions check: REGISTERED OPEN — the "
                    f"register already carries this as an open "
                    f"entry (dated {entry['date'] or '—'}: "
                    f"{entry['name']}); the card is not new, "
                    "and presenting it as a fresh decision "
                    "would duplicate the register's own line."
                )
                return "registered-open", lines
    issue, problem = _fetch_issue(subject["repo"], subject["number"])
    if problem is not None:
        lines.append(
            f"Decisions check: UNVERIFIED — the issue could "
            f"not be read ({problem}), so no ruling this run "
            "could resolve stands either way; the card is "
            "not passed as undecided on an unread thread."
        )
        return "unverified", lines
    if issue["state"] == "closed":
        lines.append(
            "Decisions check: ALREADY DECIDED — the issue "
            "stands closed; whatever its ruling was, it is "
            "not an open decision, and a deck built from "
            "titles would have missed it."
        )
        return "already-decided", lines
    if register_problem is not None:
        lines.append(
            "Decisions check: UNVERIFIED — the issue stands "
            "open, but the register could not be read, so a "
            "ruling recorded there would be missed; the "
            "card is not passed as undecided on a partial "
            "record."
        )
        return "unverified", lines
    lines.append(
        "Decisions check: UNDECIDED — the issue stands "
        "open, no ruling stands for it on the register, "
        "and nothing on the thread this run could resolve "
        "decides it; the card may be presented as an open "
        "decision."
    )
    return "undecided", lines


def run_cards(
    register_path: Path,
    issues: list[str],
    *,
    now: datetime | None = None,
    root: Path | None = None,
) -> tuple[Found, dict]:
    """(Found, summary) for the deck-preparation use:
    one verdict per proposed card. The run fails when
    any card stands already-decided or unverified —
    a deck may not present either as open."""
    moment = now if now is not None else datetime.now(timezone.utc)
    tree = root if root is not None else register_path.parent
    register: dict | None = None
    register_problem: str | None = None
    if not register_path.is_file():
        register_problem = "the path is not a file"
    else:
        try:
            text = register_path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            register_problem = "the file cannot be read as UTF-8 text"
        else:
            register = parse_register(text)
    lines = [
        f"decisions check over {len(issues)} proposed "
        f"card(s), against the register at {register_path}",
    ]
    states: list[str] = []
    for raw in issues:
        match = _ISSUE_ARG_RE.match(raw.strip())
        if not match:
            lines.append(
                f"Decisions check: card {raw} — REFUSED: a "
                "card names its issue as owner/repo#N; a "
                "bare #N names a number on no board this "
                "check will guess at."
            )
            states.append("unverified")
            continue
        subject = _subject(
            "issue",
            f"{match.group(1)}/{match.group(2)}",
            int(match.group(3)),
            raw.strip(),
        )
        state, card_lines = compute_card(
            subject, register, register_problem, tree
        )
        lines.extend(card_lines)
        states.append(state)
    worst = (
        "already-decided"
        if "already-decided" in states
        else "unverified"
        if "unverified" in states
        else "undecided"
        if "undecided" in states
        else "registered-open"
    )
    verdicts = {
        "already-decided": (
            "at least one card is already decided — the "
            "deck may not present it as open"
        ),
        "unverified": (
            "at least one card could not be verified "
            "against the record — it is not passed as "
            "undecided"
        ),
        "undecided": (
            "every card stands undecided on the record "
            "this run could read"
        ),
        "registered-open": (
            "every card already stands open on the "
            "register; none is new"
        ),
    }
    lines.append(f"Decisions check: {verdicts[worst]}.")
    lines.append(
        "provenance: "
        + CARD_PROVENANCE.format(
            path=register_path, at=_iso(moment)
        )
        + "."
    )
    status = (
        "FAIL"
        if worst in ("already-decided", "unverified")
        else "PASS"
    )
    fields = {"cards": len(issues), "worst": worst}
    return Found(lines=lines, status=status, fields=fields), fields


def _refusal(ctx, lines: list[str], error: str) -> tuple[str, dict]:
    ctx.out.extend(lines)
    return "FAIL", {"error": error}


def decisions_check(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status decisions-check``."""
    args = ctx.args
    down = github_stand_down(
        _root(ctx), "The decisions check",
        "the read of each registered issue's state on GitHub",
    )
    if down is not None:
        ctx.out.extend(down.lines)
        return down.status, dict(down.fields)
    register_arg = str(getattr(args, "register", "") or "")
    issues = [str(i) for i in (getattr(args, "issue", None) or [])]
    if register_arg:
        register_path = Path(register_arg).expanduser()
        if issues:
            found, _summary = run_cards(register_path, issues)
        else:
            found, _section = run_decisions_check(register_path)
        ctx.out.extend(found.lines)
        return found.status, dict(found.fields)
    root = _root(ctx)
    config, problems = statuspacket.load_config(root)
    if problems:
        return _refusal(
            ctx, problems + ["The check did not run."], "bad-config"
        )
    requester = str(
        getattr(args, "requester", "")
        or statuspacket.DEFAULT_REQUESTER
    )
    watch = statuspacket.resolve_watch(config, requester, None, "", "")
    declared = watch.decisions or REGISTER_REL
    register_path = _resolve(root, declared)
    if issues:
        found, _summary = run_cards(
            register_path, issues, root=root
        )
    else:
        found, _section = run_decisions_check(
            register_path, root=root
        )
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)


# ---------------------------------------------------------------------------
# the lag stamps — design §4. One stamp line per
# surface; the age read against the bound the
# surface declares for itself.
# ---------------------------------------------------------------------------

_STAMP_RE = re.compile(
    r"lag-stamp:\s*reconciled\s+(\S+)\s+against\s+(.+?)\s*;"
    r"\s*bound\s+(\d+)\s*([mhd])\b"
)


def parse_stamp(text: str) -> tuple[dict | None, str | None]:
    """(stamp, problem): the surface's one stamp —
    its reconciled instant, the source it was
    reconciled against, and its declared bound. Two
    stamp lines are a problem (which one governs is
    ambiguous); a stamp line that does not parse is
    a problem; no stamp line is no stamp, which the
    run names unstamped rather than malformed."""
    stamp_lines = [
        line for line in text.splitlines() if "lag-stamp:" in line
    ]
    if not stamp_lines:
        return None, None
    if len(stamp_lines) > 1:
        return None, (
            f"the surface carries {len(stamp_lines)} stamp "
            "lines; one stamp governs a surface, and two "
            "make its freshness ambiguous"
        )
    match = _STAMP_RE.search(stamp_lines[0])
    if match is None:
        return None, (
            "its stamp line does not parse — the grammar is "
            "<!-- lag-stamp: reconciled <ISO instant> against "
            "<source>; bound <N><m|h|d> -->"
        )
    instant = _parse_ts(match.group(1))
    if instant is None:
        return None, (
            f"its stamp's instant ({match.group(1)}) is not "
            "an ISO instant this check can read"
        )
    amount = int(match.group(3))
    unit = match.group(4)
    bound = timedelta(days=amount) if unit == "d" else timedelta(
        hours=amount
    ) if unit == "h" else timedelta(minutes=amount)
    return {
        "instant": instant,
        "source": match.group(2).strip(),
        "bound": bound,
        "bound_text": f"{amount}{unit}",
    }, None


def _age_words(delta: timedelta) -> str:
    seconds = int(delta.total_seconds())
    if seconds < 3600:
        return f"{max(seconds // 60, 0)} minutes"
    if seconds < 86400:
        return f"{seconds // 3600} hours"
    return f"{seconds // 86400} days"


def compute_lag(surfaces: list[Path], moment: datetime) -> dict:
    """The lag section for the named surfaces: each
    read, its stamp parsed, its age set against its
    own declared bound. The state is defective on any
    stale / unstamped / malformed surface, unverified
    on any unreadable one, sound when every named
    surface stands fresh."""
    rows: list[dict] = []
    defects = 0
    unverified = 0
    fresh = 0
    for path in surfaces:
        row: dict = {"surface": str(path)}
        if not path.is_file():
            row["state"] = "unverified"
            row["detail"] = (
                "the surface is not there to read; an "
                "absent surface is never fresh"
            )
            unverified += 1
            rows.append(row)
            continue
        try:
            text = path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            row["state"] = "unverified"
            row["detail"] = "the surface cannot be read as UTF-8 text"
            unverified += 1
            rows.append(row)
            continue
        stamp, problem = parse_stamp(text)
        if problem is not None:
            row["state"] = "malformed-stamp"
            row["detail"] = problem
            defects += 1
            rows.append(row)
            continue
        if stamp is None:
            row["state"] = "unstamped"
            row["detail"] = (
                "no lag stamp stands on this surface, so "
                "nothing names when it was last reconciled "
                "or against what; a hand-kept surface "
                "without its stamp is a surface whose lag "
                "is unknown by construction"
            )
            defects += 1
            rows.append(row)
            continue
        age = moment - stamp["instant"]
        row["stamp"] = stamp
        row["age"] = age
        if age.total_seconds() < 0:
            row["state"] = "malformed-stamp"
            row["detail"] = (
                f"its stamp's instant "
                f"({_iso(stamp['instant'])}) stands in the "
                "future of this run"
            )
            defects += 1
        elif age <= stamp["bound"]:
            row["state"] = "fresh"
            fresh += 1
        else:
            row["state"] = "stale"
            defects += 1
        rows.append(row)
    if defects:
        state = "defective"
    elif unverified:
        state = "unverified"
    else:
        state = "sound"
    return {
        "state": state,
        "provenance": LAG_PROVENANCE.format(at=_iso(moment)),
        "counts": {
            "surfaces": len(surfaces),
            "fresh": fresh,
            "defects": defects,
            "unverified": unverified,
        },
        "rows": rows,
    }


def lag_lines(section: dict) -> list[str]:
    lines: list[str] = []
    for row in section["rows"]:
        label = f"Lag check: {row['surface']}"
        if row["state"] == "fresh":
            stamp = row["stamp"]
            lines.append(
                f"{label} — fresh: reconciled "
                f"{_iso(stamp['instant'])} against "
                f"{stamp['source']}; age "
                f"{_age_words(row['age'])} inside its "
                f"declared bound {stamp['bound_text']}."
            )
        elif row["state"] == "stale":
            stamp = row["stamp"]
            lines.append(
                f"{label} — DEFECT stale: reconciled "
                f"{_iso(stamp['instant'])} against "
                f"{stamp['source']}; age "
                f"{_age_words(row['age'])} is past its "
                f"declared bound {stamp['bound_text']} — "
                "the surface's own word for how fresh it "
                "must stand, and it does not stand there."
            )
        elif row["state"] == "unverified":
            lines.append(f"{label} — UNVERIFIED: {row['detail']}.")
        else:
            lines.append(
                f"{label} — DEFECT {row['state']}: "
                f"{row['detail']}."
            )
    counts = section["counts"]
    if section["state"] == "sound":
        lines.append(
            f"Lag check: every named surface stands fresh — "
            f"{counts['fresh']} of {counts['surfaces']}, "
            "each inside the bound it declares for itself."
        )
    elif section["state"] == "unverified":
        lines.append(
            f"Lag check: {counts['unverified']} of "
            f"{counts['surfaces']} surfaces could not be "
            "read — the stamps are unverified, and an "
            "unread surface is never fresh."
        )
    else:
        lines.append(
            "Lag check: the defects above stand — a "
            "hand-kept surface past its own declared bound, "
            "or carrying no stamp at all, is a surface the "
            "house is reading on faith."
        )
    return lines


def run_lag_check(
    surfaces: list[Path], *, now: datetime | None = None
) -> tuple[Found, dict]:
    """(Found, section) for one lag read over the
    named surfaces. Nothing is written; the run fails
    on any state but sound."""
    moment = now if now is not None else datetime.now(timezone.utc)
    section = compute_lag(surfaces, moment)
    counts = section["counts"]
    lines = [
        f"lag check over {counts['surfaces']} surface(s) "
        f"({counts['fresh']} fresh, {counts['defects']} "
        f"defect(s), {counts['unverified']} unverified)",
    ]
    lines.extend(lag_lines(section))
    lines.append(f"provenance: {section['provenance']}.")
    status = "PASS" if section["state"] == "sound" else "FAIL"
    fields = {
        "state": section["state"],
        "surfaces": counts["surfaces"],
        "fresh": counts["fresh"],
        "defects": counts["defects"],
        "unverified": counts["unverified"],
    }
    return Found(lines=lines, status=status, fields=fields), section


def lag_check(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status lag-check``."""
    raw = [str(s) for s in (getattr(ctx.args, "surface", None) or [])]
    if not raw:
        return _refusal(
            ctx,
            [
                "REFUSED: no surface is named. A lag check "
                "names the surfaces it reads — gameright "
                "status lag-check --surface PATH "
                "(repeatable) — and a check over no surfaces "
                "would pass over an empty universe, which "
                "this family does not do.",
                "The check did not run.",
            ],
            "no-surface",
        )
    surfaces: list[Path] = []
    for item in raw:
        path = Path(item).expanduser()
        surfaces.append(
            path.resolve()
            if path.is_absolute()
            else (Path.cwd() / path).resolve()
        )
    found, _section = run_lag_check(surfaces)
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
