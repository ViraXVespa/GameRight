"""The closure sweep's board seam (issue #638): the
named issue's record, its cross-references, and every
linked item's state, read through `gh`.

The sweep (``statusclosure``) judges what these reads
carry; this seam is the only place that touches the
board, and every call here is a `gh` call the status
family already makes in kind — the issue's body,
comments, labels and state through `gh issue view`
(the claim board's read), the cross-references from
the issue's timeline, and one `gh api` read per linked
number for its live state (an issue, or a PR with its
merged standing). A failed read is a problem and no
record — the sweep names the unknown rather than
passing over a link it did not read.
"""
from __future__ import annotations

from .statuspacket import _gh_json


def read_issue(repo: str, number: int) -> tuple[dict | None, str]:
    """(issue record, problem): the issue's title,
    body, comments, labels and state through
    `gh issue view`."""
    record = _gh_json(
        "issue", "view", str(number), "--repo", repo,
        "--json", "title,body,comments,labels,state",
    )
    if not isinstance(record, dict):
        return None, (
            f"could not read {repo} #{number} through "
            "`gh` (no network, `gh` is not signed in, or "
            "the issue does not stand on that board)"
        )
    return record, ""


def read_cross_references(
    repo: str, number: int
) -> tuple[list[int] | None, str]:
    """(linked numbers, problem): the issue numbers
    other items cross-reference this issue with, from
    its timeline. Only the numbers are taken — every
    linked item's state is read live by
    `read_linked`, never trusted from the event's
    embedded copy. One page of a hundred events is
    the read; an issue whose timeline runs past it
    is beyond this seam's bound, named here so the
    limit stands on the record."""
    events = _gh_json(
        "api",
        f"repos/{repo}/issues/{number}/timeline?per_page=100",
    )
    if not isinstance(events, list):
        return None, (
            f"could not read the timeline of {repo} "
            f"#{number} through `gh`, so the items "
            "that cross-reference it are unknown"
        )
    numbers: list[int] = []
    for event in events:
        if not isinstance(event, dict):
            continue
        if event.get("event") != "cross-referenced":
            continue
        source = event.get("source")
        if not isinstance(source, dict):
            continue
        issue = source.get("issue")
        if not isinstance(issue, dict):
            continue
        linked = issue.get("number")
        if isinstance(linked, int) and linked != number \
                and linked not in numbers:
            numbers.append(linked)
    return numbers, ""


def read_linked(repo: str, number: int) -> tuple[dict | None, str]:
    """(linked record, problem): one linked item's
    live state through the issues API — its title,
    its state, whether it is a PR, and for a PR
    whether it stands merged."""
    record = _gh_json(
        "api", f"repos/{repo}/issues/{number}"
    )
    if not isinstance(record, dict):
        return None, (
            f"could not read {repo} #{number} through "
            "`gh`, so its standing is unknown"
        )
    pull = record.get("pull_request")
    is_pr = isinstance(pull, dict)
    merged = bool(is_pr and pull.get("merged_at"))
    return {
        "number": number,
        "title": str(record.get("title") or ""),
        "state": str(record.get("state") or "").lower(),
        "is_pr": is_pr,
        "merged": merged,
    }, ""
