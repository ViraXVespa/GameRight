"""The closure sweep (issue #638): what a close
would leave outstanding, enumerated from the same
run's reads.

A close is a two-key act (the waste audit's R3):
the landing evidence is one key, and this sweep is
the second — the outstanding-items enumeration a
close must turn before it counts as a close rather
than a waiver. The failure record behind it is the
issue's own: a programme closed with ten instances
carved out as "documented limitations", re-opened
on the Author's order, then closed again with a
28-subject ingest outstanding; and builds that
landed while their issues never auto-closed,
lingering as false open work. Closes were
hand-verified, and the hand kept missing what the
record already carried.

`gameright status closure-sweep --repo OWNER/NAME
--issue N` reads, in one run, the named issue's
record, the items that cross-reference it, and the
live state of every number its record links (the
board seam is ``statusclosureboard``; the record
grammar and the plain-words lines are
``statusclosuretext``) — and enumerates the open
linked issues and PRs, the declared un-ingested
sets and un-presented cases, and the carved-out
limitations. A merged PR is landing evidence, not
outstanding; a closed item is a disposition that
stands, not outstanding.

The verdict gates the close the way gates-check
gates the registry: ``clean`` when nothing stands
outstanding and every source was read — the second
key turns; ``outstanding`` when any item stands —
a close from there is a **waiver**, named as such
on the run's face, never a silent pass;
``unverified`` when a needed source could not be
read and nothing else stands outstanding — a close
must not stand on a sweep the run did not finish.
The run fails on any state but clean.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status closure-sweep`` is a **read** — it writes
nothing and closes nothing; the gate is consulted
at close time, like the registry's.
"""
from __future__ import annotations

from datetime import datetime, timezone

from . import statusclosureboard as board
from . import statusclosuretext as text
from .found import Found
from .statuspacket import REPO_RE, _iso

MAX_LINKED = 50

PROVENANCE = (
    "the issue's record, its cross-references and "
    "every linked item's state read from {repo} "
    "#{number} through `gh` at {at} — the sweep is "
    "computed from this run's reads, never a stored "
    "copy"
)


def _counts(gaps: int) -> dict:
    return {
        "linked_issues": 0, "linked_prs": 0,
        "un_ingested": 0, "un_presented": 0,
        "limitations": 0, "landed": 0, "settled": 0,
        "gaps": gaps, "outstanding": 0,
    }


def compute_sweep(
    repo: str,
    number: int,
    record: dict,
    linked: dict[int, dict | None],
    gaps: list[str],
    moment: datetime,
) -> dict:
    """The sweep's section over one run's reads.
    Pure: the board reads stand behind it in
    `run_closure_sweep`."""
    items: list[dict] = []
    counts = _counts(len(gaps))
    for num in sorted(linked):
        entry = linked[num]
        if entry is None:
            continue
        if entry["is_pr"]:
            if entry["state"] == "open":
                items.append({"kind": "linked-pr", **entry})
                counts["linked_prs"] += 1
            elif entry["merged"]:
                counts["landed"] += 1
            else:
                counts["settled"] += 1
        elif entry["state"] == "open":
            items.append({"kind": "linked-issue", **entry})
            counts["linked_issues"] += 1
        else:
            counts["settled"] += 1
    declared = text.scan_declarations(record)
    items.extend(declared)
    count_keys = {
        "un-ingested": "un_ingested",
        "un-presented": "un_presented",
        "limitation": "limitations",
    }
    for item in declared:
        counts[count_keys[item["kind"]]] += 1
    counts["outstanding"] = len(items)
    if items:
        state = "outstanding"
    elif gaps:
        state = "unverified"
    else:
        state = "clean"
    return {
        "state": state,
        "repo": repo,
        "issue": number,
        "issue_state": str(record.get("state") or "").upper(),
        "items": items,
        "counts": counts,
        "gaps": list(gaps),
        "provenance": PROVENANCE.format(
            repo=repo, number=number, at=_iso(moment)
        ),
    }


def unverified_section(
    repo: str, number: int, problem: str, moment: datetime
) -> dict:
    """The section for an issue that could not be
    read at all: unverified, the problem named."""
    return {
        "state": "unverified",
        "repo": repo,
        "issue": number,
        "issue_state": "",
        "items": [],
        "counts": _counts(1),
        "gaps": [problem],
        "provenance": PROVENANCE.format(
            repo=repo, number=number, at=_iso(moment)
        ),
    }


def run_closure_sweep(
    repo: str, number: int, *, now: datetime | None = None
) -> Found:
    """One sweep over one issue: its record, its
    cross-references and every linked item's state,
    read in this run through the board seam. Nothing
    is written; the run fails on any state but
    clean."""
    moment = now if now is not None else datetime.now(timezone.utc)
    record, problem = board.read_issue(repo, number)
    if record is None:
        section = unverified_section(repo, number, problem, moment)
    else:
        numbers = text.extract_references(str(record.get("body") or ""))
        comments = record.get("comments")
        if isinstance(comments, list):
            for comment in comments:
                if isinstance(comment, dict):
                    for num in text.extract_references(
                        str(comment.get("body") or "")
                    ):
                        if num not in numbers:
                            numbers.append(num)
        gaps: list[str] = []
        cross, problem = board.read_cross_references(repo, number)
        if cross is None:
            gaps.append(problem)
        else:
            for num in cross:
                if num not in numbers:
                    numbers.append(num)
        numbers = [n for n in numbers if n != number]
        linked: dict[int, dict | None] = {}
        for num in numbers[:MAX_LINKED]:
            entry, problem = board.read_linked(repo, num)
            linked[num] = entry
            if entry is None:
                gaps.append(problem)
        if len(numbers) > MAX_LINKED:
            gaps.append(
                f"the record links {len(numbers)} items and "
                f"the sweep reads at most {MAX_LINKED} linked "
                "states in one run, so the rest stand unread"
            )
        section = compute_sweep(
            repo, number, record, linked, gaps, moment
        )
    counts = section["counts"]
    lines = [
        f"closure sweep over {repo} #{number} "
        f"({counts['outstanding']} outstanding: "
        f"{counts['linked_issues']} linked issue(s), "
        f"{counts['linked_prs']} linked PR(s), "
        f"{counts['un_ingested']} un-ingested, "
        f"{counts['un_presented']} un-presented, "
        f"{counts['limitations']} limitation(s); "
        f"{counts['landed']} landed, {counts['settled']} "
        f"settled, {counts['gaps']} gap(s))",
    ]
    lines.extend(text.section_lines(section))
    lines.append(f"provenance: {section['provenance']}.")
    status = "PASS" if section["state"] == "clean" else "FAIL"
    fields = {
        "state": section["state"],
        "repo": repo,
        "issue": number,
        "outstanding": counts["outstanding"],
        "linked_issues": counts["linked_issues"],
        "linked_prs": counts["linked_prs"],
        "un_ingested": counts["un_ingested"],
        "un_presented": counts["un_presented"],
        "limitations": counts["limitations"],
        "landed": counts["landed"],
        "gaps": counts["gaps"],
    }
    return Found(lines=lines, status=status, fields=fields)


def closure_sweep(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status closure-sweep``."""
    args = ctx.args
    repo = str(getattr(args, "repo", "") or "")
    issue = getattr(args, "issue", 0) or 0
    if not REPO_RE.fullmatch(repo):
        ctx.out.line(
            "closure-sweep needs its board named as "
            "--repo owner/name: a sweep's target is "
            "never guessed from the configured pool. "
            "Nothing was read."
        )
        return "FAIL", {"error": "bad-repo"}
    if not isinstance(issue, int) or issue <= 0:
        ctx.out.line(
            "closure-sweep needs the issue named as "
            "--issue N. Nothing was read."
        )
        return "FAIL", {"error": "bad-issue"}
    found = run_closure_sweep(repo, issue)
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
