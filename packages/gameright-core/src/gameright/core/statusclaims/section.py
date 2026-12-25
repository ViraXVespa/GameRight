from __future__ import annotations
from datetime import datetime, timezone
from ..statuspacket import _entries, _gh_json, _gh_on_path, _iso, _parse_ts
from .board import _read_board


PROVENANCE = (
    "boards read through `gh` at {at}: open issues with "
    "their comments from `gh issue list --state open "
    "--json number,comments`, parsed in the contributor "
    "protocol §3 grammar (a comment opening /claim, with "
    "Agent: and Date: lines and either an Address: line or "
    "a Row: line; a comment opening /release, "
    "with Agent:/Date: lines, ending its agent's hold); open PRs from `gh pr list "
    "--state open --json number,title,body,createdAt,"
    "updatedAt`, a PR referencing an issue by its #number "
    "in title or body; a claim live while its last activity "
    "— the claim, a later non-claim comment, or its "
    "referencing PR — stands within 2 hours (protocol §3 "
    "expiry, boundary included)"
)


def compute_section(boards: list[dict], moment: datetime) -> dict:
    """The packet's ``claims`` section, from one board
    record per watched repo: ``{"repo", "issues", "problem"}``,
    a None ``issues`` marking the board that could not be
    read, a ``"mode": "off"`` marking the board the config
    declares off (issue #680) — not read, not gated, named
    off in the section and standing outside the counts and
    the state entirely. A board record may carry a
    ``"form"`` (issue #1460): an assignment-form board's
    entries stand computed from its assignment fields and
    the journal's standing claims, and its
    ``"journal_span"`` states the derivation its holder
    read stands through (GR #1729) — an assignment board
    whose journal could not be read stands unverified,
    never zero. The section's state is ``collision`` when
    any issue stands under two live claims, ``partial``
    when nothing collided but a board went unread,
    ``flagged`` when lapsed, released, malformed or
    unrecorded claims stand and nothing collided, and
    ``clean`` otherwise."""
    repos: list[dict] = []
    counts = {
        "claims": 0, "collisions": 0, "lapsed": 0,
        "released": 0, "malformed": 0, "unrecorded": 0,
    }
    any_unread = False
    journal_clauses: list[str] = []
    for board in boards:
        repo = board["repo"]
        if board.get("mode") == "off":
            # A board declared off is not read and not
            # gated: it stands in the section named off,
            # contributing nothing to the counts or the
            # state — a declaration, not an unknown.
            repos.append({"repo": repo, "verdict": "off", "issues": []})
            continue
        issues = board.get("issues")
        problem = board.get("problem") or ""
        if issues is None:
            any_unread = True
            entry = {
                "repo": repo,
                "verdict": "unverified",
                "issues": [],
            }
            if problem:
                entry["problem"] = problem
            repos.append(entry)
            continue
        for item in issues:
            counts["claims"] += len(item["claims"])
            counts["malformed"] += len(item["malformed"])
            if item["verdict"] == "collision":
                counts["collisions"] += 1
            for claim in item["claims"]:
                if claim["state"] == "lapsed":
                    counts["lapsed"] += 1
                elif claim["state"] == "released":
                    counts["released"] += 1
                elif claim["state"] == "unrecorded":
                    counts["unrecorded"] += 1
        repo_entry: dict = {
            "repo": repo, "verdict": "read", "issues": issues,
        }
        if board.get("form") == "assignment":
            repo_entry["form"] = "assignment"
            span = board.get("journal_span") or {}
            if span:
                repo_entry["journal_span"] = span
                journal_clauses.append(
                    f"{repo}'s standing claims composed by "
                    f"the serve from the journal's claim "
                    f"derivation in one request at "
                    f"{_iso(moment)}: derivation through seq "
                    f"{span.get('derived_through')}, "
                    f"{span.get('standing_claims')} claims "
                    "standing (the derived read's stated "
                    "span, GR #1729)"
                )
        repos.append(repo_entry)
    if counts["collisions"]:
        state = "collision"
    elif any_unread:
        state = "partial"
    elif (
        counts["lapsed"] or counts["released"]
        or counts["malformed"] or counts["unrecorded"]
    ):
        state = "flagged"
    else:
        state = "clean"
    provenance = PROVENANCE.format(at=_iso(moment))
    if journal_clauses:
        provenance += "; " + "; ".join(journal_clauses)
    return {
        "state": state,
        "repos": repos,
        "counts": counts,
        "provenance": provenance,
    }


def _journal_read(
    journal_cfg: dict | None,
) -> tuple[list[dict] | None, dict | None, str]:
    """(standing claims, span, problem): the journal
    leg's one read for a run, shared by every
    assignment-form board in it. A run with no journal
    declared, or a declared journal that cannot run or
    answer, returns no claims and the problem in plain
    words — the caller judges an assignment board on an
    unread journal unverified, never zero."""
    from .. import statusclaimjournal

    if not statusclaimjournal.configured(journal_cfg):
        return None, None, (
            "no claims journal is declared "
            "(`claims_journal:` in design/status.yaml), so "
            "an assignment-form board's holders cannot be "
            "read — the journal's claim derivation is the "
            "holder record (GR #1729)"
        )
    try:
        journal = statusclaimjournal.open_journal(journal_cfg)
        if journal is None:
            return None, None, "the claims journal did not open"
        claims, span = journal.standing_claims()
    except statusclaimjournal.JournalProblem as exc:
        return None, None, str(exc)
    return claims, span, ""


def section_for_packet(
    sections: list[dict],
    moment: datetime,
    claims_modes: dict[str, str] | None = None,
    claims_forms: dict[str, str] | None = None,
    journal_cfg: dict | None = None,
) -> dict:
    """The claims ledger's section for one packet build: one
    claims read per repo whose packet read succeeded. A repo
    whose packet read failed carries its problem into the
    ledger — the ledger judges it unknown, never zero. A
    repo whose claims mode is ``off`` (issue #680) is not
    read at all: its entry names it off, whatever its packet
    read did — the ledger does not read there. An
    assignment-form repo (issue #1460) is read in its form:
    its board's assignment fields joined with the journal
    leg's standing claims, read once for the run."""
    modes = claims_modes or {}
    forms = claims_forms or {}
    journal_claims: list[dict] | None = None
    journal_span: dict | None = None
    journal_problem = ""
    journal_tried = False
    boards: list[dict] = []
    for section in sections:
        repo = section["repo"]
        if modes.get(repo) == "off":
            boards.append(
                {"repo": repo, "issues": [], "problem": "", "mode": "off"}
            )
            continue
        if section.get("read") != "ok":
            boards.append(
                {
                    "repo": repo,
                    "issues": None,
                    "problem": section.get("problem", ""),
                }
            )
            continue
        form = forms.get(repo, "comment")
        if form == "assignment":
            if not journal_tried:
                journal_tried = True
                journal_claims, journal_span, journal_problem = (
                    _journal_read(journal_cfg)
                )
            if journal_claims is None:
                boards.append(
                    {
                        "repo": repo,
                        "issues": None,
                        "problem": journal_problem,
                        "form": "assignment",
                    }
                )
                continue
            own = [
                claim
                for claim in journal_claims
                if claim["repo"] in (repo, repo.rsplit("/", 1)[-1])
            ]
            entries, problem = _read_board(
                repo, moment, "assignment", own
            )
            boards.append(
                {
                    "repo": repo,
                    "issues": entries,
                    "problem": problem,
                    "form": "assignment",
                    "journal_span": journal_span,
                }
            )
            continue
        entries, problem = _read_board(repo, moment)
        boards.append(
            {"repo": repo, "issues": entries, "problem": problem}
        )
    return compute_section(boards, moment)
