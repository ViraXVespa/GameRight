"""The landing receipt's composition (issue
#1041): one PR's receipt, composed purely from its
reads — the pure half of ``status
landing-receipt``, whose reads and handler stand
in ``statusprreceipt``.

The issues a PR links are the ones its own record
names, in the two forms the record carries: a
closing keyword beside a reference (the phrases
GitHub's parser acts on, read by
``statusprscan``'s grammar) and the standalone
``Refs`` line (the house convention that carries
a reference without closing it). The verdict half
is ``statusprjudge``'s own derivation over the
same payloads, printed in its own words — a
contested cluster and a projection loss stand in
the receipt exactly as the verdict names them.
Every other line states one read's fact; a fact
no read could settle is named unsettled on the
receipt, never smoothed over.
"""
from __future__ import annotations

import re

from .found import Found
from .statusprjudge import judge
from .statusprscan import scan_text

_REFS_LINE = re.compile(r"^Refs\s+((?:#\d+[\s,]*)+)$")
_REF = re.compile(r"#(\d+)")


def referenced_issues(pr_payload: object) -> list[int]:
    """The issues a PR's record links, in the
    record's own two forms: closing-keyword
    references (``statusprscan``'s grammar) and
    standalone ``Refs`` lines, deduplicated in
    first-named order. A read carrying no body
    links none that this command can see."""
    if not isinstance(pr_payload, dict):
        return []
    body = pr_payload.get("body")
    if not isinstance(body, str):
        return []
    numbers: list[int] = []

    def add(number: int) -> None:
        if number not in numbers:
            numbers.append(number)

    for hit in scan_text(body):
        add(hit["issue"])
    for line in body.splitlines():
        match = _REFS_LINE.match(line.strip())
        if match:
            for digits in _REF.findall(match.group(1)):
                add(int(digits))
    return numbers


def _pr_state_line(pr: dict) -> str:
    head = pr.get("head") if isinstance(pr.get("head"), dict) else {}
    ref = head.get("ref")
    where = f" — head {ref} at {head.get('sha')}" if ref else ""
    if pr.get("state") == "open":
        words = "open, standing as a draft" if pr.get("draft") else "open"
        return f"PR state: {words}{where}."
    if pr.get("merged_at"):
        return (
            f"PR state: merged — merge commit "
            f"{pr.get('merge_commit_sha')} at {pr['merged_at']}{where}."
        )
    return f"PR state: closed unmerged{where}."


def _issue_line(
    repo: str, pr: dict, issue_reads: dict
) -> tuple[str, list[str]]:
    """(line, unsettled facts) for the linked
    issues' closure states, from their own reads."""
    if not issue_reads:
        return (
            "Issues: the PR's record references no issue — no "
            "closure state stands to read.",
            [],
        )
    parts: list[str] = []
    unsettled: list[str] = []
    open_numbers: list[int] = []
    for number, payload in issue_reads.items():
        if not isinstance(payload, dict) or not isinstance(
            payload.get("state"), str
        ):
            parts.append(f"#{number} unsettled")
            unsettled.append(
                f"the read of issue #{number} in {repo} could not "
                "be taken, so its closure state is unsettled"
            )
            continue
        state = payload["state"].lower()
        parts.append(f"#{number} {state}")
        if state != "closed":
            open_numbers.append(number)
    line = "Issues: " + "; ".join(parts) + "."
    if open_numbers and pr.get("merged_at"):
        named = ", ".join(f"#{n}" for n in open_numbers)
        line += (
            f" The PR stands merged and {named} stand(s) open — "
            "auto-close can miss; close by hand, with the landing "
            "note, before this landing is called verified."
        )
    return line, unsettled


def _branch_line(pr: dict, branch: tuple[str, str]) -> str:
    state, detail = branch
    head = pr.get("head") if isinstance(pr.get("head"), dict) else {}
    ref = head.get("ref") or "the head branch"
    if state == "standing":
        return f"Branch: {ref} still stands on {detail}."
    if state == "deleted":
        return f"Branch: {ref} stands deleted on {detail}."
    if state == "gone-with-repo":
        return (
            "Branch: the PR read carries no head repository — "
            "the head repository itself stands deleted, and the "
            "branch went with it."
        )
    return f"Branch: unsettled — {detail}."


def assemble(
    repo: str,
    number: int,
    pr_payload: dict,
    checks_payload: dict | None,
    checks_note: str | None,
    issue_reads: dict,
    branch: tuple[str, str],
) -> Found:
    """One PR's receipt, composed from its reads.

    Pure over the payloads handed in: the verdict
    half is pr-verify's own judge over the same
    reads (the first linked issue's read rides as
    the landing's issue half when the PR stands
    merged), and every other line states one read's
    fact or names it unsettled. ``branch`` is the
    branch read's (state, detail): standing,
    deleted, gone-with-repo, or unsettled with its
    reason as the detail."""
    unsettled: list[str] = []
    if checks_payload is None:
        checks_payload = {"total_count": 0, "check_runs": []}
        unsettled.append(
            "the check-runs read for the PR's head could not be "
            "taken, so the verdict's check half rests on an empty "
            "read, which concludes nothing"
        )
    elif checks_note:
        unsettled.append(checks_note)
    first_issue = None
    if issue_reads:
        candidate = issue_reads[next(iter(issue_reads))]
        if isinstance(candidate, dict):
            first_issue = candidate
    verdict = judge(checks_payload, pr_payload, first_issue)
    title = pr_payload.get("title")
    url = pr_payload.get("html_url") or (
        f"https://github.com/{repo}/pull/{number}"
    )
    head_line = f"Landing receipt: PR #{number} in {repo} — {url}"
    if isinstance(title, str) and title:
        head_line += f" — {title!r}"
    lines = [head_line, _pr_state_line(pr_payload)]
    lines.extend(verdict.lines)
    issue_line, issue_unsettled = _issue_line(repo, pr_payload, issue_reads)
    lines.append(issue_line)
    unsettled.extend(issue_unsettled)
    lines.append(_branch_line(pr_payload, branch))
    if branch[0] == "unsettled":
        unsettled.append(f"the head branch's standing: {branch[1]}")
    for fact in unsettled:
        lines.append(f"Unsettled: {fact}.")
    fields = {
        "repo": repo,
        "pr": number,
        "url": url,
        "verdict": verdict.fields.get("state"),
        "checks": verdict.fields.get("checks"),
        "mergeability": verdict.fields.get("mergeability"),
        "failing": verdict.fields.get("failing", []),
        "contested": verdict.fields.get("contested", []),
        "losses": verdict.fields.get("losses", []),
        "issues": {
            n: (
                payload["state"].lower()
                if isinstance(payload, dict)
                and isinstance(payload.get("state"), str)
                else "unsettled"
            )
            for n, payload in issue_reads.items()
        },
        "branch": branch[0],
        "unsettled": unsettled,
        **{
            key: pr_payload.get(key)
            for key in ("state", "merged_at", "merge_commit_sha")
        },
    }
    return Found(lines=lines, status=verdict.status, fields=fields)
