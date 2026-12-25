from __future__ import annotations

"""- ``pull_request`` — the pull request row (title, state
  — ``merged`` where the delivery states the merge —
  and head), upserted on its natural key.
- ``check_run`` — the run's fact merged onto each
  standing pull request's ``checks`` jsonb, keyed by the
  run's name: check name -> state, conclusion,
  updated_at, and the head the run ran on (GR #1899 —
  the verdict judges the set against the row's standing
  head, and a delivery moving that head turns the set
  over in the pull-request upsert), updated in place by
  the delivery. Its
  targets are derived from the delivery's own facts in
  two forms (GR #1852): the delivery's named targets,
  and the standing rows in its repository whose head
  is the run's ``head_sha`` — the named form is
  GitHub's association, computed against the PRs
  standing open, so it ends at a PR's close and a
  carriage keyed on it alone froze at the merge
  instant; the head form survives the merge, and a run
  settling after it lands on the row it belongs to.
  (The settlement derivation — a head's whole check set
  judged — is the journal path's; the domain row carries
  the per-run facts the verdict composition reads, and
  judging them is the read layer's act, GR #1767.)
- ``issue_dependencies`` — the blocked-by relation,
  written from the event itself: ``blocked_by_added``
  sets the blocked issue's ``blocked_by`` to the
  blocking issue's row (each upserted under its own
  repository — the blocking issue may stand in another),
  ``blocked_by_removed`` clears it where it names that
  blocker. No outbound query stands on this path: the
  relation arrives as a signal, which is the cure for
  the reconciler's per-issue polling — that polling was
  a subscription gap, not a platform limit (recorded on
  GR #1760's face).
"""
import json
from ..githubadapter import (
    CLAIM_LABEL,
    CLAIM_VIA_LABEL,
    AdapterConfig,
    parse_ts,
)
from .documents import design_paths_changed, ensure_pull_request, remove_repo_document, upsert_repo_document
from .upsert import ensure_repository, upsert_pull_request


class GitHubPullWrites:
    def github_webhook(self, event_name: str, payload: dict, *,
                       config: AdapterConfig | None = None,
                       observed_at: float = 0.0) -> list[str]:
        """One webhook delivery, written: the domain rows
        the delivery's facts state, in one transaction.
        Returns the writes performed, by name — the
        caller's record of what the delivery moved.
        Deliveries outside the written families, and
        facts a delivery does not carry, write nothing
        and name that in the return."""
        config = config or AdapterConfig()
        handler = {
            "issues": self._gh_issues,
            "issue_comment": self._gh_issue_comment,
            "pull_request": self._gh_pull_request,
            "pull_request_review_comment": self._gh_review_comment,
            "check_run": self._gh_check_run,
            "issue_dependencies": self._gh_issue_dependencies,
            "sub_issues": self._gh_sub_issues,
            "push": self._gh_push,
        }.get(event_name)
        if handler is None:
            return []
        return self._transact(lambda: handler(config, payload, observed_at))

    def _gh_repo_id(self, payload: dict) -> tuple[str, int]:
        full = str((payload.get("repository") or {}).get("full_name", ""))
        return full, ensure_repository(self.db, full)

    def _gh_review_comment(self, config, payload, observed_at) -> list[str]:
        # No domain write, as the module head states: a
        # review comment is not state, and its claim form
        # would stand against a pull request, whose claim
        # is the assignment act's terrain.
        return []

    def _gh_pull_request(self, config, payload, observed_at) -> list[str]:
        repo, repo_id = self._gh_repo_id(payload)
        pr = payload["pull_request"]
        pr_id = upsert_pull_request(self.db, repo_id, pr)
        self._note("pull_requests", pr_id, f"{repo}#{pr['number']}")
        writes = ["pull_request.upsert"]
        if str(payload.get("action", "")) == "opened":
            writes.extend(self._wake_outside_pr(pr, repo, pr_id))
        return writes

    def _gh_check_run(self, config, payload, observed_at) -> list[str]:
        run = payload.get("check_run") or {}
        name = str(run.get("name", ""))
        if not name:
            return []
        repo, repo_id = self._gh_repo_id(payload)
        head_sha = str(run.get("head_sha") or "")
        fact = {name: {
            "state": str(run.get("status", "")),
            "conclusion": run.get("conclusion"),
            "updated_at": str(run.get("completed_at")
                              or run.get("started_at") or ""),
            # The run's own head, carried on the fact
            # (GR #1899): the verdict judges a row's
            # checks against the row's standing head,
            # and a fact that cannot name its head
            # cannot be told from another head's run.
            "head_sha": head_sha,
        }}
        # The targets are derived from the delivery's
        # own facts, in two forms (GR #1852): the
        # delivery's named targets, and the standing
        # rows in this repository whose head is the
        # run's own head_sha. The named form is
        # GitHub's association, computed against the
        # PRs standing open — it ends at a PR's close,
        # so a carriage keyed on it alone freezes at
        # the merge instant (PR #1824's row: eight runs
        # standing queued forever, their completions
        # arriving named to no one). The head form
        # survives the merge: the run's head_sha is the
        # fact every delivery carries, and the row
        # carries its head — so a run settling after
        # its PR merged lands its fact on the row it
        # belongs to, in the delivery's own transaction,
        # with no outbound read and no poll. A delivery
        # deriving no target writes nothing, as before.
        targets: dict[int, int] = {}
        for target in run.get("pull_requests") or []:
            number = target.get("number")
            if number is not None:
                targets[int(number)] = ensure_pull_request(
                    self.db, repo_id, int(number))
        if head_sha:
            for pr_id, number in self.db.execute(
                    "SELECT id, number FROM pull_requests"
                    " WHERE repository_id = %s AND head = %s",
                    (repo_id, head_sha)).fetchall():
                targets.setdefault(int(number), int(pr_id))
        writes = []
        for number in sorted(targets):
            pr_id = targets[number]
            self.db.execute(
                "UPDATE pull_requests SET checks = checks || %s::jsonb"
                " WHERE id = %s",
                (json.dumps(fact), pr_id),
            )
            self._note("pull_requests", pr_id, f"{repo}#{number}")
            writes.append("pull_request.checks")
        return writes

    def _gh_push(self, config, payload, observed_at) -> list[str]:
        """A push delivery's design documents (GR #1883):
        the standing trigger for the documents' currency.
        The delivery names the documents it moved (the
        paths and the head — a push payload carries no
        file body, for any file); their new forms ride
        the payload under ``documents``, read by the
        serve through the house's standing GitHub access
        in the delivery's own handling, and land here
        through the documents writer in this delivery's
        transaction. A moved document handed no form is a
        refusal in plain words — a sha never lands
        without the body it names — and the transaction
        rolls the whole delivery back with it. A removed
        document's row leaves the table, the read's
        absent form. A push moving no design document,
        or to a ref other than the default branch, writes
        nothing."""
        landed, removed = design_paths_changed(payload)
        if not landed and not removed:
            return []
        repo, repo_id = self._gh_repo_id(payload)
        handed = payload.get("documents") or {}
        writes: list[str] = []
        for path in landed:
            form = handed.get(path)
            if isinstance(form, dict) and form.get("removed"):
                # The serve's read answered the platform's
                # positive absence for a path the delivery
                # named as moved — the document does not
                # stand at the pushed head, so its row's
                # removal is the write this path carries.
                removed = [*removed, path]
                continue
            if not isinstance(form, dict) or "body" not in form:
                raise ValueError(
                    f"the push to {repo} moved {path} but handed "
                    "no form for it — the document's new text is "
                    "the write's whole content, and a sha never "
                    "lands without the body it names")
            doc_id = upsert_repo_document(
                self.db, repo_id, path, str(form["body"]),
                sha=str(form.get("sha") or ""))
            self._note("repo_documents", doc_id, f"{repo}:{path}")
            writes.append("document.upsert")
        for path in removed:
            removed_id = remove_repo_document(self.db, repo_id, path)
            if removed_id is not None:
                self._note("repo_documents", removed_id,
                           f"{repo}:{path}")
                writes.append("document.removed")
        return writes
