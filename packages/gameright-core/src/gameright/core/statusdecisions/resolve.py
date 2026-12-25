from __future__ import annotations
from pathlib import Path
from ..statuspacket import _iso, _parse_ts
from .patterns import _BARE_REF_RE, _COMMENT_ID_RE
from .fetch import _citation_candidates, _fetch_candidate, _fetch_comments, _fetch_issue
from .register import _fold, _subjects_match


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
