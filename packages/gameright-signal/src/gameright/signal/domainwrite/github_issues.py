from __future__ import annotations

"""  labels), upserted on its natural key. Every action
  carrying the issue writes it, except ``deleted``: the
  schema holds no deletion for an issue, and the
  delivery's fact is recorded by no row act here.
- ``issue_comment`` — a comment is not state, and the
  domain schema holds no comments table: the family's
  one domain write is the claim movement its claim form
  carries, judged by the standing derivation itself
  (``github_webhook.events_from_webhook`` — one
  derivation judges both layers, so the two cannot
  disagree about what a comment claims). On a comment
  board, a claim comment takes the claim for the holder
  the signal names — the claim record's claimant where a
  record stands (``conventions.parse_claim``), else the
  comment's author — and a release comment releases the
  holder's own hold. On a label board, a ``claimed``
  label transition names no holder, and the domain row's
  claim is a named holder or nothing: the label lands
  with the issue's labels, and the claim columns do not
  move. (The journal's label form stands its hold
  unnamed; a holder slot cannot state an unnamed hold,
  so the label form's claim has no domain landing —
  claims on such boards arrive through the assignment
  act, GR #1766, which names its holder by construction.)
  Two occasion records stand beside the claim movement
  (GR #2138), neither of them state: a comment landing
  by the deployment's declared principal — the one
  comment class the design carries as first-class —
  lands a ``principal-comment`` wake row in the same
  transaction, a record of the landing that derives no
  routing; and a claim judgment the writer refuses (a
  take against another's live hold, a release by a
  non-holder, a take naming no holder) lands a
  ``claim-refused`` wake row in the occasioning
  transaction, the attempt standing in the record as
  the attempt it was.
"""
from datetime import datetime, timezone
from ..conventions import parse_claim
from ..github_webhook import events_from_webhook
from .payload import _ts
from .upsert import ensure_repository, ensure_worker, upsert_issue
from .documents import issue_id_for


class GitHubIssuesWrites:
    def _gh_issues(self, config, payload, observed_at) -> list[str]:
        action = str(payload.get("action", ""))
        if action == "deleted":
            return []  # the schema holds no deletion for
            # an issue; the delivery states none here
        repo, repo_id = self._gh_repo_id(payload)
        issue = payload["issue"]
        prior_labels: set[str] = set()
        prior_state: str | None = None
        standing = issue_id_for(self.db, repo_id,
                                int(issue["number"]))
        if standing is not None:
            row = self.db.execute(
                "SELECT state FROM issues WHERE id = %s",
                (standing,),
            ).fetchone()
            prior_state = str(row[0]) if row else None
            # The row's standing labels before this
            # delivery's upsert, read on every delivery
            # that carries the issue (GR #3121): the
            # blocker-card entry is judged on the
            # crossing wherever this write lands the
            # label, and a delivery whose word the
            # judgment does not watch — the platform's
            # own status_changed, which upserts the
            # issue and its labels like any other — must
            # not consume the crossing by landing the
            # label first, unread.
            prior_labels = {
                str(row[0]) for row in self.db.execute(
                    "SELECT label FROM issue_labels"
                    " WHERE issue_id = %s", (standing,)
                ).fetchall()
            }
        issue_id = upsert_issue(self.db, repo_id, issue)
        writes = ["issue.upsert"]
        self._note("issues", issue_id, f"{repo}#{issue['number']}")
        writes.extend(self._gh_claims(config, "issues", payload, repo,
                                      repo_id, issue_id, observed_at))
        writes.extend(self._wake_blocker_card(
            action, issue, prior_labels, repo, issue_id))
        if prior_state == "open" and str(issue.get("state")) == "closed":
            # The close's transition, judged against the
            # row's standing state rather than the
            # delivery's action word, so every write
            # that lands the closed state — the close
            # delivery, an edit carrying it, the
            # population's catch-up through this same
            # handler — occasions the discharge once.
            writes.extend(self._discharge_wakes(
                issue_id, f"{repo}#{int(issue['number'])}",
                how="blocker-closed",
                surface=f"github issues {action}"))
        return writes

    def _gh_issue_comment(self, config, payload, observed_at) -> list[str]:
        if str(payload.get("action", "")) not in ("created", "edited"):
            return []
        repo, repo_id = self._gh_repo_id(payload)
        issue = payload["issue"]
        issue_id = upsert_issue(self.db, repo_id, issue)
        writes = ["issue.upsert"]
        self._note("issues", issue_id, f"{repo}#{issue['number']}")
        writes.extend(self._gh_claims(config, "issue_comment", payload,
                                      repo, repo_id, issue_id, observed_at))
        writes.extend(self._wake_principal_comment(
            config, payload, repo, issue_id))
        return writes

    def _gh_claims(self, config, event_name, payload, repo, repo_id,
                   issue_id, observed_at) -> list[str]:
        """The claim movements one delivery carries,
        judged by the standing derivation itself — the
        same events the journal path derives — and
        landed on the issue row's claim columns. A
        comment-form movement names its holder (the claim
        record's claimant where a record stands, else the
        comment's author); a label-form movement names
        none, and writes no claim, as the module head
        states."""
        try:
            derived = events_from_webhook(
                config, event_name, payload, observed_at=observed_at)
        except Exception:
            return []  # a delivery the derivation cannot
            # read states no claim; its state write stands
        writes: list[str] = []
        comment = payload.get("comment") or {}
        body = str(comment.get("body") or "")
        record = parse_claim(body) if body else None
        for event in derived:
            if event.type not in ("claim.taken", "claim.released"):
                continue
            author = str((event.refs or {}).get("author", ""))
            number = int((event.refs or {}).get("issue", 0))
            if not author:
                # A take naming no holder moves nothing,
                # and the attempt stands in the record as
                # the attempt it was (GR #2138).
                writes.append("claim.no_holder_named")
                writes.extend(self._wake_claim_refused(
                    repo, issue_id, number, "", None,
                    "take-no-holder-named",
                    f"github {event_name}"))
                continue
            holder = record.claimant if (
                event.type == "claim.taken" and record is not None
                and record.claimant) else author
            at = float(event.occurred_at or 0.0)
            if event.type == "claim.taken":
                writes.extend(self._claim_take(
                    repo, issue_id, number, holder, at,
                    f"github {event_name}"))
            else:
                writes.extend(self._claim_release(
                    repo, issue_id, number, holder, at,
                    f"github {event_name}"))
        return writes

    def _claim_take(self, repo, issue_id, number, holder, at,
                    surface) -> list[str]:
        worker_id = ensure_worker(self.db, holder)
        stamp = _ts(at) if at else datetime.now(timezone.utc)
        changed = self.db.execute(
            "UPDATE issues SET claimed_by = %s, claimed_at = %s"
            " WHERE id = %s AND claimed_by IS NULL",
            (worker_id, stamp, issue_id),
        ).rowcount
        if changed:
            self._note("issues", issue_id, f"{repo}#{number}")
            self._note_claim(repo, number, holder, "taken", at)
            return ["claim.taken"]
        row = self.db.execute(
            "SELECT claimed_by FROM issues WHERE id = %s", (issue_id,)
        ).fetchone()
        if row is not None and int(row[0]) == worker_id:
            # The holder's own re-take refreshes its hold
            # (the standing derivation's rule).
            self.db.execute(
                "UPDATE issues SET claimed_at = %s WHERE id = %s",
                (stamp, issue_id),
            )
            self._note_claim(repo, number, holder, "taken", at)
            return ["claim.taken"]
        # A take against another's live hold changes zero
        # rows: the first live hold stands — and the
        # refusal leaves its record in this transaction
        # (GR #2138), naming the holder whose hold stood.
        standing_holder = None
        if row is not None and row[0] is not None:
            named = self.db.execute(
                "SELECT name FROM workers WHERE id = %s",
                (int(row[0]),),
            ).fetchone()
            standing_holder = str(named[0]) if named else None
        return ["claim.take_held_by_another", *self._wake_claim_refused(
            repo, issue_id, number, holder, standing_holder,
            "take-held-by-another", surface)]

    def _claim_release(self, repo, issue_id, number, holder, at,
                       surface) -> list[str]:
        worker_id = ensure_worker(self.db, holder)
        changed = self.db.execute(
            "UPDATE issues SET claimed_by = NULL, claimed_at = NULL"
            " WHERE id = %s AND claimed_by = %s",
            (issue_id, worker_id),
        ).rowcount
        if changed:
            self._note("issues", issue_id, f"{repo}#{number}")
            self._note_claim(repo, number, holder, "released", at)
            return ["claim.released"]
        # A release by a worker who does not hold the
        # issue changes nothing — and the refusal leaves
        # its record in this transaction (GR #2138),
        # naming the standing holder where one stands.
        standing_holder = None
        row = self.db.execute(
            "SELECT claimed_by FROM issues WHERE id = %s", (issue_id,)
        ).fetchone()
        if row is not None and row[0] is not None:
            named = self.db.execute(
                "SELECT name FROM workers WHERE id = %s",
                (int(row[0]),),
            ).fetchone()
            standing_holder = str(named[0]) if named else None
        return ["claim.release_not_holder", *self._wake_claim_refused(
            repo, issue_id, number, holder, standing_holder,
            "release-not-holder", surface)]

    def _gh_sub_issues(self, config, payload, observed_at) -> list[str]:
        action = str(payload.get("action", ""))
        if action not in ("parent_issue_added", "parent_issue_removed",
                          "sub_issue_added", "sub_issue_removed"):
            return []
        repo, repo_id = self._gh_repo_id(payload)
        sub = payload.get("sub_issue") or {}
        parent = payload.get("parent_issue") or {}
        if not sub.get("number") or not parent.get("number"):
            return []
        parent_repo = payload.get("parent_issue_repo") or {}
        parent_full = str(parent_repo.get("full_name") or repo)
        parent_repo_id = (repo_id if parent_full == repo
                          else ensure_repository(self.db, parent_full))
        parent_id = upsert_issue(self.db, parent_repo_id, parent,
                                 with_labels=False)
        sub_id = upsert_issue(self.db, repo_id, sub, with_labels=False)
        if action in ("parent_issue_added", "sub_issue_added"):
            self.db.execute(
                "UPDATE issues SET parent_id = %s WHERE id = %s",
                (parent_id, sub_id),
            )
            writes = ["issue.parent"]
        else:
            self.db.execute(
                "UPDATE issues SET parent_id = NULL"
                " WHERE id = %s AND parent_id = %s",
                (sub_id, parent_id),
            )
            writes = ["issue.parent_cleared"]
        self._note("issues", sub_id, f"{repo}#{sub['number']}")
        return writes
