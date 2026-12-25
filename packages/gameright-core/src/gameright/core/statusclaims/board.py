from __future__ import annotations
from datetime import datetime, timezone
from ..statuspacket import _entries, _gh_json, _gh_on_path, _iso, _parse_ts
from .ledger import issue_ledger
from .assignment import issue_ledger_assignment


def _read_board(
    repo: str,
    moment: datetime,
    form: str = "comment",
    journal_claims: list[dict] | None = None,
) -> tuple[list[dict] | None, str]:
    """(ledger entries, problem) for one repo's open issues:
    one entry per open issue carrying claims, in the
    board's declared form. Under the assignment form the
    read also carries each issue's assignment field, and
    ``journal_claims`` is the journal leg's standing
    claims for the repo (an empty list is a read that
    found none; the caller never passes None for a board
    it judged read). A failed read is a problem and no
    list — the check names the unknown rather than
    reading silence as no claims."""
    if not _gh_on_path():
        return None, (
            "the GitHub CLI (`gh`) is not on PATH; the check "
            "reads issue comments through it. Install gh from "
            "https://cli.github.com and run `gh auth login` once"
        )
    fields = (
        "number,comments,assignees"
        if form == "assignment"
        else "number,comments"
    )
    issue_records = _gh_json(
        "issue", "list", "--repo", repo, "--state", "open",
        "--limit", "1000", "--json", fields,
    )
    if not isinstance(issue_records, list):
        return None, (
            f"could not read issue comments from {repo} "
            "through `gh` (no network, or `gh` is not signed in)"
        )
    pr_records = _gh_json(
        "pr", "list", "--repo", repo, "--state", "open",
        "--limit", "1000", "--json",
        "number,title,body,createdAt,updatedAt",
    )
    if not isinstance(pr_records, list):
        return None, (
            f"could not read open PRs from {repo} through "
            "`gh` (no network, or `gh` is not signed in)"
        )
    prs = _entries(pr_records)
    entries: list[dict] = []
    for rec in _entries(issue_records):
        if form == "assignment":
            own = [
                claim
                for claim in (journal_claims or [])
                if claim["issue"] == rec["number"]
            ]
            entry = issue_ledger_assignment(
                rec["number"],
                rec.get("comments"),
                rec.get("assignees"),
                own,
                prs,
                moment,
            )
        else:
            entry = issue_ledger(
                rec["number"], rec.get("comments"), prs, moment
            )
        if entry is not None:
            entries.append(entry)
    entries.sort(key=lambda entry: entry["issue"])
    return entries, ""
