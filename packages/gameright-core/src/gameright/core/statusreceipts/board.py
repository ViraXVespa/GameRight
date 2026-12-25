from __future__ import annotations
from datetime import datetime, timezone
from ..statuspacket import _entries, _gh_json, _gh_on_path, _iso, _parse_ts


_UNCONFIRMED_REASONS = {
    "open-pr": (
        "the board shows it still open — a merge that "
        "has not happened"
    ),
    "unmerged-pr": (
        "the board shows it closed without merging — a "
        "merge that did not happen"
    ),
    "issue": (
        "the board shows that number is an issue, not a "
        "pull request — no merge stands under it"
    ),
    "absent": (
        "the board carries no pull request and no issue "
        "under that number"
    ),
}


def _read_board(repo: str) -> tuple[dict | None, str]:
    """(board, problem) for one repo: ``merges`` — every
    merged PR by number, with its title and merge instant
    (None when gh's record carries none, an unplaced
    merge: it confirms a naming but cannot be owed to a
    window). A failed read is a problem and no board —
    the check names the unknown rather than reading
    silence as no merges."""
    if not _gh_on_path():
        return None, (
            "the GitHub CLI (`gh`) is not on PATH; the check "
            "reads merged PRs through it. Install gh from "
            "https://cli.github.com and run `gh auth login` once"
        )
    records = _gh_json(
        "pr", "list", "--repo", repo, "--state", "merged",
        "--limit", "1000", "--json", "number,title,mergedAt",
    )
    if not isinstance(records, list):
        return None, (
            f"could not read merged PRs from {repo} through "
            "`gh` (no network, or `gh` is not signed in)"
        )
    merges: dict[int, dict] = {}
    for rec in _entries(records):
        merges[rec["number"]] = {
            "number": rec["number"],
            "title": str(rec.get("title") or ""),
            "merged_at": _parse_ts(rec.get("mergedAt")),
        }
    return {"merges": merges}, ""


def _probe(repo: str, number: int) -> tuple[str, dict | None]:
    """What the board says about a number its merged list
    does not carry: (kind, entry) — ``merged`` with the
    PR's record (a merged PR past the list's limit still
    confirms), ``open-pr``, ``unmerged-pr``, ``issue`` or
    ``absent``. The board read already answered, so `gh`
    is live; a number neither probe finds is absent, not
    unknown."""
    pull = _gh_json("api", f"repos/{repo}/pulls/{number}")
    if isinstance(pull, dict):
        merged_at = _parse_ts(pull.get("merged_at"))
        if merged_at is not None:
            return "merged", {
                "number": number,
                "title": str(pull.get("title") or ""),
                "merged_at": merged_at,
            }
        if pull.get("state") == "open":
            return "open-pr", None
        return "unmerged-pr", None
    issue = _gh_json("api", f"repos/{repo}/issues/{number}")
    if isinstance(issue, dict):
        return "issue", None
    return "absent", None


def _in_window(entry: dict, since: datetime, until: datetime) -> bool:
    merged_at = entry["merged_at"]
    return merged_at is not None and since <= merged_at <= until


def repo_verdict(
    repo: str,
    board: dict | None,
    problem: str,
    batch: dict,
    since: datetime,
    until: datetime,
    probe,
) -> dict:
    """One repo's receipts verdict: the window's merges
    against the batch's namings, and the batch's namings
    against the board. An unread board is ``unverified``
    — never a silent complete."""
    if board is None:
        return {"repo": repo, "verdict": "unverified", "problem": problem}
    merges = board["merges"]
    covered: list[dict] = []
    missing: list[dict] = []
    ambiguous: list[dict] = []
    unconfirmed: list[dict] = []
    outside: list[dict] = []
    for entry in sorted(
        merges.values(), key=lambda item: item["number"]
    ):
        if not _in_window(entry, since, until):
            continue
        number = entry["number"]
        if number in batch["named"]:
            covered.append(entry)
        elif number in batch["bare"]:
            ambiguous.append(entry)
        else:
            missing.append(entry)
    for number in sorted(batch["named"]):
        if number in merges:
            entry = merges[number]
            if entry["merged_at"] is not None and not _in_window(
                entry, since, until
            ):
                outside.append(entry)
            continue
        kind, found = probe(repo, number)
        if kind == "merged" and found is not None:
            if _in_window(found, since, until):
                covered.append(found)
            else:
                outside.append(found)
            continue
        unconfirmed.append(
            {"number": number, "reason": _UNCONFIRMED_REASONS[kind]}
        )
    verdict = (
        "incomplete"
        if (missing or ambiguous or unconfirmed)
        else "complete"
    )
    return {
        "repo": repo,
        "verdict": verdict,
        "covered": covered,
        "missing": missing,
        "ambiguous": ambiguous,
        "unconfirmed": unconfirmed,
        "outside": outside,
        "unplaced": sum(
            1 for entry in merges.values() if entry["merged_at"] is None
        ),
    }
