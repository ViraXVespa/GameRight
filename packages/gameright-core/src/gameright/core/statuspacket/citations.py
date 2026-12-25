from __future__ import annotations
import re


_ALSO_CITES_RE = re.compile(r"also\s+(?:cites?|citing)\b", re.IGNORECASE)


_CITE_STEP_RE = re.compile(r"\s*(?:,|&|\band\b)?\s*#(\d+)")


def _issue_numbers(raw: str) -> list[int]:
    """The ``issue:`` field as numbers — one number or a
    comma-separated list. Mirrors gameright.doc.roadmap's
    ``Item.issues`` exactly: malformed parts are skipped here
    (naming them is the doc check's job, not a reader's)."""
    out: list[int] = []
    for part in raw.split(","):
        part = part.strip()
        if part.isdigit() and int(part) >= 1:
            out.append(int(part))
    return out


def _consume_cites(rest: str) -> list[int]:
    """The #N list an "also cites" clause names, consumed from
    the start of ``rest``: numbers joined by commas, "and" or
    "&", stopping at the first word that is not part of the
    list — so "also cites #729 and #730" collects both, while
    the #731 in "also cites #729, the related #731 work" is a
    mention, not a citation, and is left alone. Mirrors
    gameright.doc.roadmap's consumer (#268) exactly: the same
    prose must yield the same numbers in both readers. A clause
    naming no consumable number contributes nothing here —
    naming that garbled shape is the doc check's job, not a
    reader's (the doc derivation likewise reads what it can)."""
    out: list[int] = []
    pos = 0
    while True:
        m = _CITE_STEP_RE.match(rest, pos)
        if m is None:
            break
        out.append(int(m.group(1)))
        pos = m.end()
    return out


def _prose_citations(text: str) -> list[int]:
    """One prose field's citations: every "also cites" clause's
    numbers, in order — the extra citations an item's prose
    carries under DepthDriver's recorded convention for
    multi-issue items (roadmap model v3's ``issue:`` field
    named one issue; DD PR #887, GameRight #268). Any other
    issue number in prose ("carries #731") is a mention, not a
    citation, and is not collected."""
    out: list[int] = []
    for m in _ALSO_CITES_RE.finditer(text):
        out.extend(_consume_cites(text[m.end():]))
    return out


def _citations(item: dict) -> list[int]:
    """Every issue an item cites, in gameright.doc.roadmap's
    ``cited_issues`` order: the ``issue:`` field's numbers,
    then the prose citations from ``title`` and ``want`` (the
    prose fields #268 reads), each once — a repeat changes no
    derived state, and the missing-citation read names each
    number once."""
    out: list[int] = []
    nums = _issue_numbers(item["issue"])
    for key in ("title", "want"):
        nums += _prose_citations(item[key])
    for num in nums:
        if num not in out:
            out.append(num)
    return out


def _derived_status(states: list[str]) -> str:
    """One cited item's state from its issues' live states —
    gameright.doc.roadmap's rule, mirrored: done when every
    cited issue is closed, in-progress when some are closed,
    planned when none is."""
    if states and all(s == "CLOSED" for s in states):
        return "done"
    if any(s == "CLOSED" for s in states):
        return "in-progress"
    return "planned"


# The lifecycle's order, for the ahead comparison (#757) —
# gameright.doc.roadmap's _STATUS_RANK, mirrored.
_STATUS_RANK = {
    "planned": 0,
    "in-progress": 1,
    "pending-verification": 2,
    "done": 3,
}


def _stands_ahead(item: dict, board: str) -> bool:
    """Whether a cited item's stored status stands ahead of
    the board's derivation on its `ahead:` stated evidence —
    gameright.doc.roadmap's ``_derived`` (#757), mirrored: the
    item carries the mark with its evidence, the stored status
    sits further along the lifecycle than the state its issues
    derive, and the stored status is not `done` — done is the
    board's word alone, so a stored done over an open cited
    issue is never settled by the stated evidence. A stored
    status outside the lifecycle's order never stands ahead —
    the mirror's one softening: the packet degrades to the
    plain derivation on such a file rather than failing the
    run over a status the schema's own check names."""
    if not item["ahead"].strip() or item["status"] == "done":
        return False
    return _STATUS_RANK.get(item["status"], -1) > _STATUS_RANK[board]


def _stamp_head_words(head: dict) -> str:
    """A stamp's head identity in one compact clause for the
    summary line, e.g. ``github main@1a8e1eddb513`` — the same
    words the section's own provenance prints, so the stamp a
    line names is the source the section names."""
    if head.get("source") == "github":
        return _github_words(head)
    sha = head.get("head")
    if sha:
        branch = head.get("branch")
        return f"checkout {branch}@{sha}" if branch else f"checkout detached@{sha}"
    return "checkout unversioned"


def _derivation_words(derivation: dict) -> str:
    """The derivation's honesty in one clause for the summary
    line — gameright.doc.roadmap's derivation line, word for
    word where the packet's structured form carries the same
    facts, so a reader who knows one surface reads the other.
    The clause rides on the summary line itself, after the
    provenance: a ``main@<sha>`` must never silently cover a
    figure that was not derived. A derivation reused from a
    run stamp (issue #875) names the stamp — its run time and
    head — in the same clause: the figure's provenance is the
    stamp, and the line says so rather than claiming a fresh
    derivation."""
    reused = derivation.get("reused_stamp")
    reuse = ""
    if isinstance(reused, dict):
        reuse = (
            f"; the derivation is the stamp of {reused['run_at']} "
            f"at {reused['head']}, reused — its inputs are "
            "unchanged since that run"
        )
    if derivation["state"] == "live":
        parts: list[str] = []
        changed = derivation["changed"]
        if changed:
            parts.append(
                f"{len(changed)} item(s) differ from the source's "
                f"stored status ({', '.join(changed)})"
            )
        ahead = derivation.get("ahead") or []
        if ahead:
            parts.append(
                f"{len(ahead)} item(s) stand ahead of the "
                "board's derivation on their `ahead:` "
                f"stated evidence ({', '.join(ahead)}) — their "
                "stored status is the state the surfaces carry"
            )
        if parts:
            return (
                "state derived live from GitHub issues: "
                + "; ".join(parts)
            ) + reuse
        return (
            "state derived live from GitHub issues: every cited "
            "item's derived state agrees with the source"
        ) + reuse
    return (
        f"state NOT derived: {derivation['reason']}; the state "
        "shown is the source's stored status — source-state, "
        "UNMEASURED against the board"
    ) + reuse


def _provenance_words(prov: dict) -> str:
    """The provenance in one compact clause for the summary line,
    e.g. ``checkout main@5b8e61f, clean``."""
    if not prov.get("versioned"):
        return "checkout unversioned"
    head = prov.get("head")
    if not head:
        return "checkout provenance unknown"
    branch = prov.get("branch")
    words = f"checkout {branch}@{head}" if branch else f"checkout detached@{head}"
    dirty = prov.get("roadmap_dirty")
    if dirty is True:
        words += ", roadmap file has uncommitted changes"
    elif dirty is False:
        words += ", clean"
    return words


def _github_words(prov: dict) -> str:
    """The GitHub provenance in one compact clause for the summary
    line, e.g. ``github main@1a8e1eddb513`` — the ref and blob sha
    the API returned, each degrading to absent rather than
    invented."""
    ref = prov.get("ref")
    sha = prov.get("sha")
    if sha:
        return f"github {ref}@{sha[:12]}" if ref else f"github @{sha[:12]}"
    if ref:
        return f"github {ref}"
    return "github provenance unknown"


def _db_words(prov: dict) -> str:
    """The database provenance in one compact clause, e.g.
    ``db gameright_signal@2026-12-22T22:00:00Z`` — the
    database's own name and the clock it was read at."""
    database = prov.get("database")
    read_at = prov.get("read_at")
    if database and read_at:
        return f"db {database}@{read_at}"
    if database:
        return f"db {database}"
    return "db provenance unknown"
