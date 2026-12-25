from __future__ import annotations
from gameright.core.statusprjudge import check_facts, judge, pr_facts
from gameright.core.statusprverdict import _MERGEABLE_STATES
from .gather import PR_RECORD_TYPES, SETTLEMENT_TYPES, gather, gather_issue_state, lift_checks_payload, lift_pr_payload


def _mergeability_half(pr: dict | None) -> tuple[str, list[str]]:
    """(the mergeability word, its lines) for the
    unsettled form: ``statusprverdict.merge_verdict``'s
    mergeability half, branch for branch. The unknown
    branch's remedy differs by door — the file form
    re-reads the PR; the journal door's record is the
    read, so its line names the record instead. Every
    other line stands as the judge's own."""
    if pr is None:
        return "unread", [
            "PR verify: no PR read was handed — mergeability "
            "stands unread, and an unread half certifies nothing."
        ]
    if pr["draft"]:
        return "draft", [
            "PR verify: the PR stands as a draft — the author's "
            "own hold, named rather than passed."
        ]
    if pr["mergeable_state"] == "dirty" or pr["mergeable"] is False:
        return "conflicting", [
            "PR verify: the PR read stands conflicting "
            "(mergeable_state: dirty) — the obstacle is the "
            "branch, not the queue; zero CI runs beside a "
            "conflict is the conflict's own shape, not a quiet "
            "queue."
        ]
    if pr["mergeable_state"] in _MERGEABLE_STATES:
        return "mergeable", [
            f"PR verify: the PR read stands mergeable "
            f"(mergeable_state: {pr['mergeable_state']})."
        ]
    return "unknown", [
        "PR verify: the journal's latest record of the PR "
        f"carries mergeable_state {pr['mergeable_state']!r} — "
        "not a state this verdict can certify, and the record "
        "names nothing cleaner."
    ]


def _framing(repo: str, number: int) -> str:
    return (
        f"PR verify: this verdict derives from the journal's "
        f"record for {repo}#{number} — the serve's composition "
        "of the PR's own movements, judged by the one judge; "
        "no GitHub read stands behind it."
    )


def _answer(repo, number, issue, head, status, state, lines, table, fields):
    return {
        "repo": repo,
        "pr": number,
        "issue": issue,
        "head_sha": head,
        "status": status,
        "state": state,
        "lines": lines,
        "table": table,
        "fields": {**fields, "source": "journal"},
    }


def _judged_table(checks_payload, head) -> list[str]:
    """Kept runs, one row each — the file form's judged
    table (issue #1236), over the composed payload."""
    kept, _contests, _losses, problem = check_facts(checks_payload, head)
    if problem or not kept:
        return []
    rows = ["PR verify: judged checks: name, status, conclusion"]
    for fact in kept:
        conclusion = fact["conclusion"]
        if conclusion is None:
            conclusion = "none"
        rows.append(f"{fact['name']}\t{fact['status']}\t{conclusion}")
    return rows


def _unknown(repo: str, number: int, issue: int | None) -> dict:
    lines = [
        _framing(repo, number),
        f"PR verify: the journal carries no record of "
        f"{repo}#{number} — no pull-request movement for it "
        "stands in the record, so no verdict is derived. A PR "
        "whose events never arrived reads as unknown, never "
        "as a silent green.",
    ]
    return _answer(
        repo, number, issue, None, "FAIL", "unknown", lines, [],
        {"state": "unknown", "checks": "unknown",
         "mergeability": "unread", "runs": 0, "settled": 0,
         "outstanding": 0, "failing": [], "judged_runs": [],
         "contested": [], "losses": [], "lost_runs": 0},
    )


def _unsettled(repo: str, number: int, issue: int | None,
               pr: dict, head: str | None) -> dict:
    mergeable, merge_lines = _mergeability_half(pr)
    lines = [
        _framing(repo, number),
        f"PR verify: no settlement stands in the journal for "
        f"this head ({(head or '')[:7]}) — CI has not settled "
        "on it in the record; a run in progress is a wait, "
        "not a colour, and only settled runs count as "
        "verdicts.",
        *merge_lines,
    ]
    fields = {
        "runs": 0, "settled": 0, "outstanding": 0, "failing": [],
        "judged_runs": [], "contested": [], "losses": [],
        "lost_runs": 0, "checks": "unsettled",
        "mergeability": mergeable,
    }
    if pr.get("mergeable_state") is not None:
        fields["mergeable_state"] = pr["mergeable_state"]
    if mergeable == "conflicting":
        state = "conflicting"
        lines.append(
            "PR verify: NOT MERGEABLE — the branch conflicts; "
            "resolve on the branch (merge the base in, regenerate "
            "what the tree generates, re-verify on fresh reads), "
            "never merge around it."
        )
    elif mergeable == "draft":
        state = "draft"
        lines.append("PR verify: NOT MERGEABLE — the PR is a draft.")
    else:
        state = "unsettled"
        lines.append(
            "PR verify: NOT MERGEABLE YET — no settlement stands "
            "in the journal for this head; the wait is the verdict."
        )
    fields["state"] = state
    return _answer(repo, number, issue, head, "FAIL", state, lines, [], fields)
