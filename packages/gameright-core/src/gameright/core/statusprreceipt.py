"""``gameright status landing-receipt``: the landing
receipt, assembled from live reads (issue #1041).

Every desk reports a landing in the same shape —
the PR's link, its verification, its CI state, what
still needs confirming — and until now gathered
each fact by hand, per receipt, at agent prices.
The gathering is determined entirely by the PR's
record, so it is mechanized here, beside
``pr-verify`` (issue #729), whose verdict is the
receipt's verification half: this command takes the
reads itself, through ``gh`` — the fallback
``pr-verify`` always named for what the connector's
surface does not cover — and composes the receipt
from them (the composition stands in
``statusprcompose``). It judges nothing of its own
and writes nothing: merging, closing and reporting
stay the caller's acts, and the residue the facts
do not cover (a blocker, a collision, the prose)
stays the caller's too.

The reads, per PR: the pull request itself (``gh
api repos/<repo>/pulls/<n>``, the same REST shape
the connector's ``pull_request_read`` returns);
its head's check runs (``.../commits/<head>/
check-runs``, the canonical ``get_check_runs``
shape, paged whole); one read per issue the PR's
record links; and the head branch's standing on
its home repo. A PR whose own read cannot be
taken earns no receipt — a plain-words refusal
stands in its place, and the run fails on it.

MCP classification (see ``gameright.core.mcp``):
``status landing-receipt`` is a **read** — it
reads through ``gh`` and writes nothing.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

from .found import Found, _gh_json
from .statusprcompose import assemble, referenced_issues

_SPEC = re.compile(r"^(?:([^/\s]+/[^/#\s]+)#)?(\d+)$")


def _read_checks(repo: str, head_sha: str) -> tuple[dict | None, str | None]:
    """(payload, note): the head's whole check-runs
    read, paged at 100 a page. A page that cannot
    be read loses the read whole (None); a read
    that stops short of its own total count keeps
    what it gathered and names the shortfall."""
    runs: list = []
    total: object = None
    for page in range(1, 11):
        payload = _gh_json(
            "api",
            f"repos/{repo}/commits/{head_sha}/check-runs"
            f"?per_page=100&page={page}",
        )
        if not isinstance(payload, dict) or not isinstance(
            payload.get("check_runs"), list
        ):
            return None, None
        if total is None:
            total = payload.get("total_count")
        runs.extend(payload["check_runs"])
        if not isinstance(total, int) or len(runs) >= total:
            break
        if not payload["check_runs"]:
            break
    note = None
    if isinstance(total, int) and len(runs) < total:
        note = (
            f"the check-runs read stands short: {len(runs)} of "
            f"{total} runs read, so the runs beyond the read are "
            "unsettled"
        )
    return {"total_count": len(runs), "check_runs": runs}, note


def _branch_state(repo: str, ref: str) -> tuple[str, str]:
    """(state, detail): the head branch's standing
    on its home repo — standing (the read answers),
    deleted (the read answers 404), or unsettled
    (the read answers neither, and the reason
    stands as the detail)."""
    try:
        proc = subprocess.run(
            ["gh", "api", f"repos/{repo}/branches/{ref}"],
            capture_output=True, text=True, errors="replace",
            timeout=60,
        )
    except (OSError, subprocess.SubprocessError):
        return "unsettled", "the branch read could not be run"
    if proc.returncode == 0:
        return "standing", repo
    if "HTTP 404" in proc.stderr:
        return "deleted", repo
    return (
        "unsettled",
        "the branch read failed without a 404 "
        f"({proc.stderr.strip()[:80]})",
    )


def _receipt_for(repo: str, number: int) -> Found:
    """One named PR's receipt, from its live reads;
    a PR read that cannot be taken is a refusal
    standing in the receipt's place."""
    pr_payload = _gh_json("api", f"repos/{repo}/pulls/{number}")
    if not isinstance(pr_payload, dict) or not isinstance(
        pr_payload.get("state"), str
    ):
        return Found(
            lines=[
                f"Landing receipt refused for PR #{number} in "
                f"{repo}: the PR read could not be taken through "
                "gh — no receipt is assembled over a read that "
                "was never made."
            ],
            status="FAIL",
            fields={"repo": repo, "pr": number, "state": "refused"},
        )
    head = pr_payload.get("head") if isinstance(pr_payload.get("head"), dict) else {}
    head_sha = head.get("sha")
    checks_payload, checks_note = (None, None)
    if isinstance(head_sha, str) and head_sha:
        checks_payload, checks_note = _read_checks(repo, head_sha)
    issue_reads: dict = {}
    for issue_number in referenced_issues(pr_payload):
        issue_reads[issue_number] = _gh_json(
            "api", f"repos/{repo}/issues/{issue_number}"
        )
    head_repo = head.get("repo")
    ref = head.get("ref")
    if head_repo is None and pr_payload.get("state") != "open":
        branch = ("gone-with-repo", repo)
    elif isinstance(ref, str) and ref and isinstance(head_repo, dict) \
            and isinstance(head_repo.get("full_name"), str):
        branch = _branch_state(head_repo["full_name"], ref)
    else:
        branch = ("unsettled", "the PR read names no head branch to read")
    return assemble(
        repo, number, pr_payload, checks_payload, checks_note,
        issue_reads, branch,
    )


def landing_receipt(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status landing-receipt``.

    Each named PR (``--pr NNN`` or ``--pr
    OWNER/REPO#NNN``, repeatable; a bare number
    takes ``--repo``'s repo) is read live through
    gh and its receipt printed. The command writes
    nothing; the run fails when any named PR's own
    read could not be taken."""
    from . import scenarioprofile

    specs = [str(v) for v in (getattr(ctx.args, "pr", None) or [])]
    default_repo = str(getattr(ctx.args, "repo", "") or "")
    if not specs:
        ctx.out.line(
            "Landing receipt refused: no PR is named — pass "
            "--pr NNN (with --repo OWNER/REPO) or --pr "
            "OWNER/REPO#NNN, repeatable for a set."
        )
        return "FAIL", {"state": "refused", "error": "no-pr-named"}
    posture, posture_problem = scenarioprofile.recorded_posture(Path.cwd())
    if posture_problem is None and posture.source_control != "github":
        ctx.out.line(
            "posture: this tree's source-control posture is "
            f"{posture.source_control} (recorded in SETUP_NOTES.md); "
            "the receipt assembles the reads gh returns for the "
            "repos named on the command line — the naming is the "
            "caller's act (issue #944)."
        )
    receipts: list[dict] = []
    refused: list[str] = []
    for spec in specs:
        match = _SPEC.match(spec.strip())
        repo = (match.group(1) or default_repo) if match else ""
        if match is None or not repo:
            ctx.out.line(
                f"Landing receipt refused for {spec!r}: name the "
                "PR as NNN with --repo OWNER/REPO, or as "
                "OWNER/REPO#NNN. No receipt was assembled for it."
            )
            refused.append(spec)
            continue
        found = _receipt_for(repo, int(match.group(2)))
        for line in found.lines:
            ctx.out.line(line)
        if found.fields.get("state") == "refused":
            refused.append(spec)
        else:
            receipts.append(found.fields)
    status = "FAIL" if refused else "PASS"
    return status, {"receipts": receipts, "refused": refused}
