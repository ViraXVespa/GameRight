from __future__ import annotations
from ..ciwake import candidate_issues, resolve_holder
# vocabulary stands in github_checks.py (split at the file cap,
# GR #957); it is re-exported here, the namespace its consumers
# already read it through.
from ..sources import CommentRecord, IssueRecord, PRRecord


class CheckReads:
    def annotations_for(self, repo: str, run_id) -> list[dict] | None:
        """One check run's annotations, read live (GR
        #2864): the words the run's own job stated on its
        check run — for a housed job, the failing check's
        statement of its own failure, titled with its own
        name. The record the webhooks land carries a
        run's name, state, and conclusion and no
        annotations, so the verdict's fail reason for a
        run the record cannot explain is read here, once,
        by the serve's cure. A failed read returns None:
        the cure degrades to the record's own word, and
        no reason is ever guessed from an unread run."""
        try:
            payload = self._json(
                ["api", f"repos/{repo}/check-runs/{run_id}/annotations?per_page=100"]
            )
        except Exception:
            return None
        if not isinstance(payload, list):
            return None
        return [row for row in payload if isinstance(row, dict)]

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
