"""``gameright status receipts-draft``: the receipts
batch's mechanical skeleton, drafted from the board
(issue #677).

The GameRight desk composes its hourly receipts batch
by hand: merged PR numbers, merge shas, issue closures
and check-run counts transcribed from the board into
the batch text by the desk agent, every hour. The
verification half is mechanized — ``receipts-check``
(issue #513) runs before the send and derives the
window's merges from the board — but nothing drafted
the batch, and on 2026-12-14 the check held two
batches for form errors introduced in hand composition
(non-merges and cross-repo numbers named in PR form).
The checks catch the transcription errors; the
transcription itself is the toil, and it recurs
hourly. This command is the desk-side analogue of
``bullets-gather`` (#665) for the receipts batch
itself: the tool drafts, the desk writes.

The coded form (the reads in statusdraftread, the
denomination and the skeleton's text in
statusdrafttext): the window's merges are enumerated
from the board, each merge's final check state is
read from the check-runs read for its head sha — the
payload the connector's ``get_check_runs`` returns,
never the legacy combined status — and one block per
landing carries the mechanical fields (the PR number
in the checkable form, the merge sha, the linked
issue and its state, the branch standing or deleted,
the head's check counts) with an outcome slot the
desk fills. The skeleton passes ``receipts-check`` by
construction on its mechanical fields: #513's
completeness derivation runs over the same
enumeration, so a missing merge is impossible in the
draft rather than caught after composition.

The boundary is the design's core: **the tool owns
enumeration, counts, shas and form; it writes no
claim about the work.** What each landing means —
the outcome narration, the named follow-ups, the
wording of cross-repo references — stays the desk's,
in the slots. A per-merge read that fails stands on
its block as a named gap, never as an invented field;
a board that cannot be read at all drafts nothing —
the run fails and names the problem, as the check
never calls a batch complete over an unread board.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status receipts-draft`` is a **read** — it writes
nothing; the skeleton is its printed output, and
printing is not a write to any surface the house
keeps.
"""
from __future__ import annotations

from datetime import datetime, timezone

from . import statusdraftread
from .found import Found
from .statusdrafttext import draft_lines
from .statuspacket import _iso, _parse_ts
from .statusreceipts import _in_window

PROVENANCE = (
    "the board's records, read through `gh` at {at}; "
    "the window {since} .. {until} as given, both "
    "ends inclusive"
)


def build_draft(
    repos: list[str],
    since: datetime,
    until: datetime,
    *,
    now: datetime | None = None,
    board_reader=statusdraftread.read_board,
    linked_reader=statusdraftread.read_linked,
    checks_reader=statusdraftread.read_checks,
) -> tuple[Found, dict | None]:
    """(Found, draft) for one drafting run. An empty
    repo pool refuses in plain words before any board
    is read; an unread board fails the run and drafts
    nothing — never a skeleton over a board the run
    did not read. The draft carries one entry per
    repo: its window merges in merge order, each with
    its block's fields and its named gaps."""
    moment = now if now is not None else datetime.now(timezone.utc)
    if not repos:
        return Found(
            lines=[
                "no board is named: pass --repo owner/name "
                "for the board whose window the draft "
                "answers for (repeatable). A draft over no "
                "board would say nothing, so nothing was "
                "drafted."
            ],
            status="FAIL",
            fields={"error": "no-repos"},
        ), None
    repo_entries: list[dict] = []
    problems: list[str] = []
    gaps = 0
    total = 0
    for repo in repos:
        board, problem = board_reader(repo)
        if board is None:
            problems.append(f"{repo}: {problem}")
            continue
        window = [
            entry
            for entry in board["merges"].values()
            if _in_window(entry, since, until)
        ]
        window.sort(
            key=lambda entry: (entry["merged_at"], entry["number"])
        )
        blocks: list[dict] = []
        for entry in window:
            total += 1
            linked, linked_problem = linked_reader(repo, entry["number"])
            checks, checks_problem = checks_reader(
                repo, entry["head_sha"]
            )
            gaps += bool(linked_problem) + bool(checks_problem)
            blocks.append(
                {
                    "number": entry["number"],
                    "title": entry["title"],
                    "merged_at": entry["merged_at"],
                    "merge_sha": entry["merge_sha"],
                    "head_sha": entry["head_sha"],
                    "branch": entry["head_ref"],
                    "branch_deleted": (
                        entry["head_ref"] not in board["branches"]
                        if entry["head_ref"]
                        else None
                    ),
                    "linked": linked,
                    "linked_problem": linked_problem,
                    "checks": checks,
                    "checks_problem": checks_problem,
                }
            )
        repo_entries.append({"repo": repo, "blocks": blocks})
    if problems:
        lines = [
            f"Receipts draft: {problem} — the board could "
            "not be read, so no skeleton was drafted over "
            "it."
            for problem in problems
        ]
        return Found(
            lines=lines, status="FAIL", fields={"error": "board-unread"}
        ), None
    draft = {
        "repos": repo_entries,
        "window": {"since": _iso(since), "until": _iso(until)},
        "provenance": PROVENANCE.format(
            at=_iso(moment), since=_iso(since), until=_iso(until)
        ),
        "gaps": gaps,
    }
    fields = {"repos": len(repos), "merges": total, "gaps": gaps}
    status = "PASS" if gaps == 0 else "INFO"
    return Found(
        lines=draft_lines(draft), status=status, fields=fields
    ), draft


def _refusal(ctx, lines: list[str], error: str) -> tuple[str, dict]:
    ctx.out.extend(lines)
    return "FAIL", {"error": error}


def receipts_draft(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status receipts-draft``."""
    args = ctx.args
    repos = [str(repo) for repo in (getattr(args, "repo", None) or [])]
    window_raw = str(getattr(args, "window", "") or "")
    until_raw = str(getattr(args, "until", "") or "")
    if not repos:
        return _refusal(
            ctx,
            [
                "name the board: --repo owner/name, the "
                "repo whose window the draft answers for "
                "(repeatable). The draft enumerates the "
                "window's landings from the board itself; "
                "with no board named there is nothing to "
                "enumerate from, so nothing was drafted."
            ],
            "no-repos",
        )
    since = _parse_ts(window_raw) if window_raw else None
    if since is None:
        return _refusal(
            ctx,
            [
                "name the window's opening instant: "
                "--window 2026-12-13T15:00:42-06:00 (an "
                "ISO instant; a desk's receipts cron "
                "passes its last successful send). A "
                "draft without its window is the hand-wave "
                "the receipts gate replaces, so nothing "
                "was drafted."
            ],
            "no-window",
        )
    moment = datetime.now(timezone.utc)
    until = _parse_ts(until_raw) if until_raw else moment
    if until is None:
        return _refusal(
            ctx,
            [
                f"--until ({until_raw!r}) is not an ISO "
                "instant the draft can read; name the "
                "window's closing instant or omit it for "
                "the run's instant. Nothing was drafted."
            ],
            "bad-window",
        )
    if until < since:
        return _refusal(
            ctx,
            [
                f"the window closes ({_iso(until)}) before "
                f"it opens ({_iso(since)}): name a window "
                "that runs forward. Nothing was drafted."
            ],
            "bad-window",
        )
    found, _draft = build_draft(repos, since, until, now=moment)
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
