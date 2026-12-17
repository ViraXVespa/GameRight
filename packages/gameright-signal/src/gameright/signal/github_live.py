"""The GitHub adapter's live source (plan §3.1): GitHub read
through the ``gh`` CLI, in ``sources.py`` records — populating
the fields the derivations read (mergeable, the checks rollup
word, review comments), re-reading the board on every call: a
poll source that caches would diff against its own memory, not
the board.

Split from githubadapter.py at the file cap: the live source is
the joint its module docstring already names as separable (it
retires into the reconciler's live source when that source
populates the same fields; the overlap is named on #952).
"""

from __future__ import annotations

import json
import subprocess
from typing import Callable

from .githubadapter import parse_ts
from .sources import CommentRecord, IssueRecord, PRRecord


RED_CONCLUSIONS = frozenset(
    {"FAILURE", "TIMED_OUT", "ACTION_REQUIRED", "STARTUP_FAILURE", "STALE"}
)


def checks_state(rollup: list[dict]) -> tuple[str, int]:
    """A PR head's CI state from its check rollup, in
    ``sources.py``'s rollup vocabulary: (word, count).

    The word is one of "failure", "success", "pending", "none"
    (``PRRecord.checks``). The count is the number of runs on the
    head — the fact §5 #6 needs to name a zero-CI conflict as a
    conflict, not a CI failure.
    """
    count = len(rollup)
    if count == 0:
        return "none", 0
    if any((run.get("conclusion") or "") in RED_CONCLUSIONS for run in rollup):
        return "failure", count
    if all((run.get("status") or "") == "COMPLETED" for run in rollup):
        return "success", count
    return "pending", count



# ----------------------------------------------------------------
# Production source: GitHub read through `gh`, in sources.py
# records. Populates the fields the derivations read — mergeable,
# the checks rollup word, review comments — and re-reads the
# board on every call: a poll source that caches would diff
# against its own memory, not the board.
# ----------------------------------------------------------------


def _subprocess_runner(argv: list[str]) -> str:
    return subprocess.run(argv, capture_output=True, text=True, check=True).stdout


class GhCliSource:
    """``GitHubSource`` over the `gh` CLI (§3.1: GitHub read via
    gh — issues with labels, state, timestamps; PRs with mergeable
    state and the check rollup, the PR-watcher route's own source
    for CI). The runner is injectable so the mapping is testable
    without a network."""

    def __init__(self, runner: Callable[[list[str]], str] = _subprocess_runner) -> None:
        self.runner = runner

    def _json(self, args: list[str]) -> object:
        return json.loads(self.runner(["gh", *args]))

    def _comments_by_number(self, repo: str) -> dict[int, list[dict]]:
        """All comments on the repo's issues and PRs — conversation
        comments from the issues endpoint (which carries PR
        conversation comments too) and review comments from the
        pulls endpoint — grouped by the owner's number, oldest
        first. The two endpoints' ids share one sequence."""
        grouped: dict[int, list[dict]] = {}
        for endpoint, url_field in (
            (f"repos/{repo}/issues/comments", "issue_url"),
            (f"repos/{repo}/pulls/comments", "pull_request_url"),
        ):
            rows = self._json(["api", endpoint, "--paginate"]) or []
            for row in rows:
                owner_url = row.get(url_field) or ""
                try:
                    number = int(owner_url.rstrip("/").rsplit("/", 1)[-1])
                except ValueError:
                    continue
                grouped.setdefault(number, []).append(row)
        for rows in grouped.values():
            rows.sort(key=lambda r: (r.get("created_at") or "", r.get("id") or 0))
        return grouped

    @staticmethod
    def _comment_record(row: dict) -> CommentRecord:
        return CommentRecord(
            id=str(row["id"]),
            author=(row.get("user") or {}).get("login", ""),
            body=row.get("body") or "",
            created_at=parse_ts(row.get("created_at")),
            updated_at=parse_ts(row.get("updated_at")),
        )

    def issues(self, repo: str) -> list[IssueRecord]:
        rows = self._json(
            [
                "issue", "list", "--repo", repo, "--state", "all", "--limit", "500",
                "--json", "number,title,state,labels,author,body,createdAt,updatedAt,closedAt,url",
            ]
        )
        comments = self._comments_by_number(repo)
        records = []
        for row in rows:
            number = int(row["number"])
            records.append(
                IssueRecord(
                    repo=repo,
                    number=number,
                    title=row.get("title", ""),
                    state=str(row.get("state", "open")).lower(),
                    author=(row.get("author") or {}).get("login", ""),
                    labels=tuple(label["name"] for label in row.get("labels", [])),
                    body=row.get("body") or "",
                    comments=tuple(self._comment_record(c) for c in comments.get(number, [])),
                    created_at=parse_ts(row.get("createdAt")),
                    updated_at=parse_ts(row.get("updatedAt")),
                    closed_at=parse_ts(row.get("closedAt")) if row.get("closedAt") else None,
                )
            )
        return records

    def prs(self, repo: str) -> list[PRRecord]:
        rows = self._json(
            [
                "pr", "list", "--repo", repo, "--state", "all", "--limit", "500",
                "--json",
                "number,title,state,labels,author,body,createdAt,updatedAt,mergedAt,"
                "headRefOid,mergeable,mergeStateStatus,statusCheckRollup,closingIssuesReferences,url",
            ]
        )
        comments = self._comments_by_number(repo)
        records = []
        for row in rows:
            number = int(row["number"])
            gh_state = str(row.get("state", "OPEN")).upper()
            if row.get("mergeStateStatus") == "DIRTY" or row.get("mergeable") == "CONFLICTING":
                mergeable: bool | None = False
            elif row.get("mergeable") == "MERGEABLE":
                mergeable = True
            else:
                mergeable = None
            checks_word, _count = checks_state(row.get("statusCheckRollup") or [])
            records.append(
                PRRecord(
                    repo=repo,
                    number=number,
                    title=row.get("title", ""),
                    state="open" if gh_state == "OPEN" else "closed",
                    merged=bool(row.get("mergedAt")) or gh_state == "MERGED",
                    merged_at=parse_ts(row.get("mergedAt")) if row.get("mergedAt") else None,
                    author=(row.get("author") or {}).get("login", ""),
                    labels=tuple(label["name"] for label in row.get("labels", [])),
                    body=row.get("body") or "",
                    comments=tuple(self._comment_record(c) for c in comments.get(number, [])),
                    created_at=parse_ts(row.get("createdAt")),
                    updated_at=parse_ts(row.get("updatedAt")),
                    head_sha=row.get("headRefOid", ""),
                    mergeable=mergeable,
                    checks=checks_word,
                    closing_refs=tuple(
                        int(ref["number"]) for ref in row.get("closingIssuesReferences", [])
                    ),
                )
            )
        return records

    def issue(self, repo: str, number: int) -> IssueRecord | None:
        return next((r for r in self.issues(repo) if r.number == number), None)

    def pr(self, repo: str, number: int) -> PRRecord | None:
        return next((r for r in self.prs(repo) if r.number == number), None)
