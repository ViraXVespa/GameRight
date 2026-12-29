from __future__ import annotations
from ..githubadapter import parse_ts
from ..github_checks import checks_state  # noqa: F401 - the rollup
# vocabulary stands in github_checks.py (split at the file cap,
# GR #957); it is re-exported here, the namespace its consumers
# already read it through.
from ..sources import CommentRecord, IssueRecord, PRRecord


#: How long after a merge a PR's record still earns the per-PR
#: enrichment read (its closing refs are the ones the router
#: reads when resolving the closures that merge caused). Seven
#: days states the reconciliation fallback's plausible
#: catch window: a desk act runs oftener than that, or the
#: movement is older than the window the fallback exists for.
MERGED_ENRICH_WINDOW_SECONDS = 7 * 24 * 3600


class PullReads:
    def pull_for(self, repo: str, number: int) -> dict | None:
        """One PR's record, read live (GR #2535): the
        REST single-pull form — the record the write
        side's upsert consumes whole (its head, its
        state, the merge moment, the draft and arming
        standings, its own stamps) — read for exactly
        the PR whose verdict the layer's record could
        not settle. The verdict lag's cure is its
        caller: it re-reads the one PR the composition
        named, never a board. A failed read returns
        None: the cure degrades to the record's own
        word, and no verdict is ever composed over an
        unread PR."""
        try:
            row = self._json(
                ["api", f"repos/{repo}/pulls/{number}"]
            )
        except Exception:
            return None
        return row if isinstance(row, dict) else None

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
