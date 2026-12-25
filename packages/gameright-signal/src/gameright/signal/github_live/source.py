from __future__ import annotations
import json
import time
from typing import Callable
from ..ghaccess import run_gh
from ..githubadapter import parse_ts
# vocabulary stands in github_checks.py (split at the file cap,
# GR #957); it is re-exported here, the namespace its consumers
# already read it through.
from ..sources import CommentRecord, IssueRecord, PRRecord
from .pulls import PullReads
from .checks import CheckReads


def _subprocess_runner(argv: list[str]) -> str:
    # The package's live reads derive their access through
    # the one boundary (ghaccess.run_gh, GR #1586): a failure
    # on the token itself raises GitHubAccessRefused naming
    # the component, never a raw subprocess error.
    return run_gh(argv)


class GhCliSource(PullReads, CheckReads):
    """``GitHubSource`` over the `gh` CLI (§3.1: GitHub read via
    gh — issues with labels, state, timestamps; PRs with mergeable
    state and the check rollup, the PR-watcher route's own source
    for CI). The runner is injectable so the mapping is testable
    without a network.

    Transport (GR #957, cured on that issue's face): the board
    reads are the REST list endpoints through ``gh api
    --paginate`` — complete at any board size. The windowed
    GraphQL list form this source first shipped with both timed
    out on the house's real boards (the full field set over
    hundreds of PRs) and silently truncated the board at its
    limit, so a pass diffed a window and called it the board.
    The fields the REST lists do not carry — mergeable, the
    merge-state word, the check rollup, closing refs — are read
    per PR (``gh pr view``) for exactly the PRs whose derivations
    can read them: open PRs (the poll differ reads mergeable and
    checks only under an open new record) and PRs merged inside
    ``MERGED_ENRICH_WINDOW_SECONDS``. Every other closed PR
    carries mergeable=None, checks="none", closing_refs=() —
    the boundary stands in the record rather than fabricating
    reads for dead heads. A failed enrichment degrades that one
    PR's derivation fields for the pass and the pass continues;
    a failed board read raises — no board, no pass."""

    def __init__(
        self,
        runner: Callable[[list[str]], str] = _subprocess_runner,
        *,
        now: Callable[[], float] = time.time,
    ) -> None:
        self.runner = runner
        self._now = now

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
            ["api", f"repos/{repo}/issues?state=all&per_page=100", "--paginate"]
        ) or []
        comments = self._comments_by_number(repo)
        records = []
        for row in rows:
            if "pull_request" in row:
                # The issues endpoint carries PRs too; they are
                # read as PRs (prs()), never as issues.
                continue
            number = int(row["number"])
            records.append(
                IssueRecord(
                    repo=repo,
                    number=number,
                    title=row.get("title", ""),
                    state=str(row.get("state", "open")).lower(),
                    author=(row.get("user") or {}).get("login", ""),
                    labels=tuple(label["name"] for label in row.get("labels", [])),
                    body=row.get("body") or "",
                    comments=tuple(self._comment_record(c) for c in comments.get(number, [])),
                    created_at=parse_ts(row.get("created_at")),
                    updated_at=parse_ts(row.get("updated_at")),
                    closed_at=parse_ts(row.get("closed_at")) if row.get("closed_at") else None,
                    assignees=tuple(
                        (u or {}).get("login", "")
                        for u in row.get("assignees", [])
                        if (u or {}).get("login")
                    ),
                )
            )
        return records
