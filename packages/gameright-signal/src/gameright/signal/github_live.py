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
import time
from typing import Callable

from .ciwake import candidate_issues, resolve_holder
from .ghaccess import run_gh
from .githubadapter import parse_ts
from .github_checks import checks_state  # noqa: F401 - the rollup
# vocabulary stands in github_checks.py (split at the file cap,
# GR #957); it is re-exported here, the namespace its consumers
# already read it through.
from .sources import CommentRecord, IssueRecord, PRRecord



def _subprocess_runner(argv: list[str]) -> str:
    # The package's live reads derive their access through
    # the one boundary (ghaccess.run_gh, GR #1586): a failure
    # on the token itself raises GitHubAccessRefused naming
    # the component, never a raw subprocess error.
    return run_gh(argv)


#: How long after a merge a PR's record still earns the per-PR
#: enrichment read (its closing refs are the ones the router
#: reads when resolving the closures that merge caused). Seven
#: days states the reconciliation fallback's plausible
#: catch window: a desk act runs oftener than that, or the
#: movement is older than the window the fallback exists for.
MERGED_ENRICH_WINDOW_SECONDS = 7 * 24 * 3600


class GhCliSource:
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

    def _pr_view(self, repo: str, number: int) -> dict | None:
        """One PR's enrichment read — the fields the REST list
        does not carry. A failed read returns None: the PR's
        derivation fields degrade for this pass (see the class
        docstring), the pass itself does not die with it."""
        try:
            view = self._json(
                [
                    "pr", "view", str(number), "--repo", repo, "--json",
                    "mergeable,mergeStateStatus,statusCheckRollup,closingIssuesReferences",
                ]
            )
        except Exception:
            return None
        return view if isinstance(view, dict) else None

    @staticmethod
    def _view_fields(view: dict) -> tuple[bool | None, str, tuple[int, ...]]:
        """(mergeable, checks word, closing refs) from one
        enrichment payload, in the record's vocabulary."""
        if view.get("mergeStateStatus") == "DIRTY" or view.get("mergeable") == "CONFLICTING":
            mergeable: bool | None = False
        elif view.get("mergeable") == "MERGEABLE":
            mergeable = True
        else:
            mergeable = None
        checks_word, _count = checks_state(view.get("statusCheckRollup") or [])
        closing_refs = tuple(
            int(ref["number"]) for ref in view.get("closingIssuesReferences", [])
        )
        return mergeable, checks_word, closing_refs

    def prs(self, repo: str) -> list[PRRecord]:
        rows = self._json(
            ["api", f"repos/{repo}/pulls?state=all&per_page=100", "--paginate"]
        ) or []
        comments = self._comments_by_number(repo)
        now = self._now()
        records = []
        for row in rows:
            number = int(row["number"])
            merged_at = parse_ts(row.get("merged_at")) if row.get("merged_at") else None
            state = str(row.get("state", "open")).lower()
            mergeable: bool | None = None
            checks_word = "none"
            closing_refs: tuple[int, ...] = ()
            if state == "open" or (
                merged_at is not None and now - merged_at <= MERGED_ENRICH_WINDOW_SECONDS
            ):
                view = self._pr_view(repo, number)
                if view is not None:
                    mergeable, checks_word, closing_refs = self._view_fields(view)
            records.append(
                PRRecord(
                    repo=repo,
                    number=number,
                    title=row.get("title", ""),
                    state=state,
                    merged=merged_at is not None,
                    merged_at=merged_at,
                    author=(row.get("user") or {}).get("login", ""),
                    labels=tuple(label["name"] for label in row.get("labels", [])),
                    body=row.get("body") or "",
                    comments=tuple(self._comment_record(c) for c in comments.get(number, [])),
                    created_at=parse_ts(row.get("created_at")),
                    updated_at=parse_ts(row.get("updated_at")),
                    head_sha=(row.get("head") or {}).get("sha", ""),
                    mergeable=mergeable,
                    checks=checks_word,
                    closing_refs=closing_refs,
                )
            )
        return records

    def checks_for(self, repo: str, sha: str) -> tuple[list[dict], list[dict]] | None:
        """One head's check facts (GR #1479): the runs and
        suites the watcher's verdict core judges, in its REST
        words — the ``get_check_runs`` read and its suites
        sibling, read live for exactly the head a check-run
        delivery names. A failed read returns None: the
        derivation degrades to silence for that delivery, and
        no settlement is ever judged over an unread head. The
        reads are single pages of 100 — a head carrying more
        runs than that stands beyond the house's scale, and
        the bound stands here rather than in a paginate the
        object-shaped answers do not survive."""
        try:
            runs_payload = self._json(
                ["api", f"repos/{repo}/commits/{sha}/check-runs?per_page=100"]
            )
            suites_payload = self._json(
                ["api", f"repos/{repo}/commits/{sha}/check-suites?per_page=100"]
            )
        except Exception:
            return None
        if not isinstance(runs_payload, dict) or not isinstance(suites_payload, dict):
            return None
        runs = [
            {
                "name": row.get("name") or "",
                "status": row.get("status") or "",
                "conclusion": row.get("conclusion"),
                "suite": (row.get("check_suite") or {}).get("id"),
            }
            for row in runs_payload.get("check_runs") or []
        ]
        suites = [
            {
                "id": row.get("id"),
                "status": row.get("status") or "",
                "expected": row.get("latest_check_runs_count"),
            }
            for row in suites_payload.get("check_suites") or []
        ]
        return runs, suites

    def holder_for(self, repo: str, pr_number: int) -> dict | None:
        """The standing holder of the work a PR carries
        (GR #1538): the claims record's answer, read live —
        the PR's own record for the issues it names, each
        named issue's comments for the claim standing on
        it, judged by ``ciwake``. A failed read returns
        None: the wake degrades to silence for that
        settlement, and no holder is ever guessed from an
        unread record."""
        try:
            pr_payload = self._json(
                ["api", f"repos/{repo}/pulls/{pr_number}"]
            )
            if not isinstance(pr_payload, dict):
                return None
            comments_by_issue: dict[int, list[str]] = {}
            for number in candidate_issues(pr_payload):
                rows = self._json(
                    ["api", f"repos/{repo}/issues/{number}/comments",
                     "--paginate"]
                )
                if not isinstance(rows, list):
                    return None
                comments_by_issue[number] = [
                    (row or {}).get("body") or "" for row in rows
                ]
        except Exception:
            return None
        return resolve_holder(pr_payload, comments_by_issue)

    def issue(self, repo: str, number: int) -> IssueRecord | None:
        return next((r for r in self.issues(repo) if r.number == number), None)

    def pr(self, repo: str, number: int) -> PRRecord | None:
        return next((r for r in self.prs(repo) if r.number == number), None)
