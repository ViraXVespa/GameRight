from __future__ import annotations
import json
from ..ghaccess import run_gh
from ..sources import (
    CommentRecord,
    IssueRecord,
    JobRecord,
    PRRecord,
)


def _gh_json(args: list[str]) -> list | dict:
    # Through the one access boundary (ghaccess.run_gh,
    # GR #1586): a failure on the token itself raises
    # GitHubAccessRefused naming the component; any other
    # failure raises the CalledProcessError it always did.
    text = run_gh(["gh", "api", "--paginate", *args]).strip()
    if not text:
        return []
    # --paginate concatenates page bodies; each page is one JSON value.
    decoder = json.JSONDecoder()
    values: list = []
    idx = 0
    while idx < len(text):
        while idx < len(text) and text[idx] not in "[{":
            idx += 1
        if idx >= len(text):
            break
        value, end = decoder.raw_decode(text, idx)
        values.append(value)
        idx = end
    if len(values) == 1:
        return values[0]
    merged: list = []
    for value in values:
        merged.extend(value if isinstance(value, list) else [value])
    return merged


def _ts(value: str | None) -> float:
    if not value:
        return 0.0
    from datetime import datetime

    return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()


class GhGitHubSource:
    """Board reads through ``gh api``: issues, PRs, and their
    comments, for the repos the deployment declares. Used by the
    reconciler, the census, and live resolution — never as a
    maintained copy; every call reads the board as it stands."""

    def __init__(self, repos: list[str]):
        self.repos = repos
        self._cache: dict[str, tuple[list[IssueRecord], list[PRRecord]]] = {}

    def _load(self, repo: str) -> tuple[list[IssueRecord], list[PRRecord]]:
        if repo in self._cache:
            return self._cache[repo]
        raw_issues = _gh_json([f"repos/{repo}/issues?state=all&per_page=100"])
        comments_by_issue: dict[int, list[CommentRecord]] = {}
        for raw in _gh_json([f"repos/{repo}/issues/comments?per_page=100&sort=created&direction=asc"]):
            number = int(str(raw.get("issue_url", "")).rstrip("/").split("/")[-1] or 0)
            comments_by_issue.setdefault(number, []).append(
                CommentRecord(
                    id=str(raw["id"]), author=(raw.get("user") or {}).get("login", ""),
                    body=raw.get("body") or "",
                    created_at=_ts(raw.get("created_at")), updated_at=_ts(raw.get("updated_at")),
                )
            )
        issues: list[IssueRecord] = []
        pr_numbers: set[int] = set()
        for raw in raw_issues:
            if "pull_request" in raw:
                pr_numbers.add(int(raw["number"]))
                continue
            issues.append(
                IssueRecord(
                    repo=repo, number=int(raw["number"]), title=raw.get("title", ""),
                    state=raw.get("state", "open"), author=(raw.get("user") or {}).get("login", ""),
                    labels=tuple(lbl["name"] for lbl in raw.get("labels", [])),
                    body=raw.get("body") or "",
                    comments=tuple(comments_by_issue.get(int(raw["number"]), [])),
                    created_at=_ts(raw.get("created_at")), updated_at=_ts(raw.get("updated_at")),
                    closed_at=_ts(raw.get("closed_at")) if raw.get("closed_at") else None,
                    milestone=(raw.get("milestone") or {}).get("title", "") or "",
                    assignees=tuple(
                        (u or {}).get("login", "")
                        for u in raw.get("assignees", [])
                        if (u or {}).get("login")
                    ),
                )
            )
        prs: list[PRRecord] = []
        for raw in _gh_json([f"repos/{repo}/pulls?state=all&per_page=100"]):
            prs.append(
                PRRecord(
                    repo=repo, number=int(raw["number"]), title=raw.get("title", ""),
                    state=raw.get("state", "open"), merged=bool(raw.get("merged_at")),
                    merged_at=_ts(raw.get("merged_at")) if raw.get("merged_at") else None,
                    author=(raw.get("user") or {}).get("login", ""),
                    labels=tuple(lbl["name"] for lbl in raw.get("labels", [])),
                    body=raw.get("body") or "",
                    comments=tuple(comments_by_issue.get(int(raw["number"]), [])),
                    created_at=_ts(raw.get("created_at")), updated_at=_ts(raw.get("updated_at")),
                    head_sha=(raw.get("head") or {}).get("sha", ""),
                )
            )
        self._cache[repo] = (issues, prs)
        return self._cache[repo]

    def issues(self, repo: str) -> list[IssueRecord]:
        return list(self._load(repo)[0])

    def prs(self, repo: str) -> list[PRRecord]:
        return list(self._load(repo)[1])

    def issue(self, repo: str, number: int) -> IssueRecord | None:
        return next((i for i in self._load(repo)[0] if i.number == number), None)

    def pr(self, repo: str, number: int) -> PRRecord | None:
        return next((p for p in self._load(repo)[1] if p.number == number), None)
