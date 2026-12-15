"""The receipts draft's board reads (issue #677): the
window's merges enumerated from the board, each merged
PR's linked issues, and each head sha's check-runs —
all through the family's `gh` seam, the same seam
``receipts-check`` reads (statusreceipts), no new
surface. A failed read is a problem and no data: the
draft names the unknown rather than drafting over
silence.
"""
from __future__ import annotations

from .statusdrafttext import denominate_checks
from .statuspacket import _entries, _gh_json, _gh_on_path, _parse_ts


def read_board(repo: str) -> tuple[dict | None, str]:
    """(board, problem) for one repo: ``merges`` — every
    merged PR by number, with its title, merge instant,
    merge sha and head ref/sha — and ``branches``, the
    names standing on the board (a head ref absent from
    it is a deleted branch)."""
    if not _gh_on_path():
        return None, (
            "the GitHub CLI (`gh`) is not on PATH; the draft "
            "reads the board through it. Install gh from "
            "https://cli.github.com and run `gh auth login` once"
        )
    records = _gh_json(
        "pr", "list", "--repo", repo, "--state", "merged",
        "--limit", "1000", "--json",
        "number,title,mergedAt,mergeCommit,headRefName,headRefOid",
    )
    if not isinstance(records, list):
        return None, (
            f"could not read merged PRs from {repo} through "
            "`gh` (no network, or `gh` is not signed in)"
        )
    branch_records = _gh_json(
        "api", f"repos/{repo}/branches?per_page=100"
    )
    if not isinstance(branch_records, list):
        return None, (
            f"could not read the branches standing on {repo} "
            "through `gh`, so no branch's standing can be "
            "stated"
        )
    merges: dict[int, dict] = {}
    for rec in _entries(records):
        commit = rec.get("mergeCommit")
        merges[rec["number"]] = {
            "number": rec["number"],
            "title": str(rec.get("title") or ""),
            "merged_at": _parse_ts(rec.get("mergedAt")),
            "merge_sha": (
                str(commit.get("oid") or "")
                if isinstance(commit, dict)
                else ""
            ),
            "head_ref": str(rec.get("headRefName") or ""),
            "head_sha": str(rec.get("headRefOid") or ""),
        }
    branches = {
        str(rec.get("name") or "")
        for rec in branch_records
        if isinstance(rec, dict)
    }
    return {"merges": merges, "branches": branches}, ""


def read_linked(repo: str, number: int) -> tuple[list[dict] | None, str]:
    """(linked, problem) for one merged PR: the issues
    its record names as closing issues, each with the
    state the board states for it. A read that fails is
    a problem and no list — the block names the gap
    rather than guessing the link."""
    view = _gh_json(
        "pr", "view", str(number), "--repo", repo,
        "--json", "closingIssuesReferences",
    )
    if not isinstance(view, dict) or not isinstance(
        view.get("closingIssuesReferences"), list
    ):
        return None, (
            "the linked-issue read could not be read through `gh`"
        )
    linked: list[dict] = []
    for ref in _entries(view["closingIssuesReferences"]):
        issue_number = ref.get("number")
        if not isinstance(issue_number, int):
            continue
        issue = _gh_json("api", f"repos/{repo}/issues/{issue_number}")
        state = (
            str(issue.get("state") or "")
            if isinstance(issue, dict)
            else ""
        )
        linked.append({"number": issue_number, "state": state})
    return linked, ""


def read_checks(repo: str, sha: str) -> tuple[dict | None, str]:
    """(counts, problem) for one head sha: the check-runs
    read for the sha, denominated by statusdrafttext.
    The legacy combined status is never consulted — a
    merged PR's final check state is its head's check
    runs, or it is not stated."""
    if not sha:
        return None, "the board's record carries no head sha"
    payload = _gh_json(
        "api", f"repos/{repo}/commits/{sha}/check-runs?per_page=100"
    )
    counts = denominate_checks(payload)
    if counts is None:
        return None, (
            "the check-runs read could not be read through `gh`"
        )
    if counts["runs"] == 0:
        return None, (
            "the check-runs read carried no runs — an empty "
            "read is not a state, so the counts are not stated"
        )
    return counts, ""
