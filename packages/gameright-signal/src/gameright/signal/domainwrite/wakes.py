from __future__ import annotations

"""- The discharge (GR #1890) — a write that closes a
  card a staged grouping's member stands blocked by
  (the ``issues`` write landing the closed state
  against a row that stood open), or that removes the
  relation outright, discharges it in the same
  transaction: the member's ``blocked_by`` clears —
  a satisfied relation does not stand — and a
  ``grouping-discharged`` wake lands naming the
  grouping, for the draw's next occasion to read.
  A discharge with no staged grouping behind it
  lands no wake and clears nothing here.
"""
from .. import domainwake
from .payload import RECONCILED_ACTION
from .upsert import ensure_repository, upsert_issue


class WakeWrites:
    def _wake_blocker_card(self, action, issue, prior_labels,
                           repo, issue_id) -> list[str]:
        """The wake surface's blocker class, at the
        card's entry (GR #1855): a card entered carrying
        the board's priority vocabulary — at its
        opening, or at the labeling that adds the label
        to a card not already carrying it — lands its
        wake row in this write's transaction. A card
        already standing in the class enters nothing
        twice: the entry is the crossing, judged
        against the labels the row stood under before
        this delivery. The crossing is judged wherever
        the write side lands it (GR #3121): the
        definition names an event, not a delivery
        vocabulary — the platform's own first delivery
        on an opening upserts the issue and its labels
        under a word this judgment once did not watch,
        and gating on the word let that write consume
        the crossing unread. One exclusion stands, by
        name: the population's synthesized deliveries
        carry ``RECONCILED_ACTION`` — a reconciliation
        is not an event, and no card enters when a
        catch-up lands it."""
        if action == RECONCILED_ACTION:
            return []
        labels_now = {
            str(label.get("name"))
            for label in issue.get("labels") or []
            if isinstance(label, dict) and label.get("name")
        }
        entered = [label for label in domainwake.PRIORITY_LABELS
                   if label in labels_now
                   and label not in prior_labels]
        if not entered:
            return []
        number = int(issue["number"])
        wake_id = domainwake.record_wake(
            self.db, domainwake.KIND_BLOCKER_CARD,
            f"{repo}#{number} entered carrying {entered[0]}",
            issue_id=issue_id,
            refs={"repo": repo, "number": number,
                  "title": str(issue.get("title", "")),
                  "labels": sorted(labels_now),
                  "entered_by": entered,
                  "surface": f"github issues {action}"})
        self._note_wake(wake_id, f"{repo}#{number}")
        return ["wake.blocker-card"]

    def _wake_outside_pr(self, pr, repo, pr_id,
                         principal="") -> list[str]:
        """The wake surface's outside class (GR #1855),
        in its re-derived judgment (GR #2184): a pull
        request opened by an out-of-house worker lands
        its wake row in the opening's transaction. The
        judgment reads the delivery's facts together —
        the author beside the branch — where the old
        form read the branch alone and swept the
        house's own work in with the outside's (every
        one of the 133 rows standing at the
        re-derivation named the Author herself, from
        the desks' working branches). An opening is
        an outside surface's where its head stands in
        another repository; where its branch stands
        in an outside surface's namespace
        (``domainwake.OUTSIDE_BRANCH_NAMESPACES`` —
        the Grok surfaces of record, working under
        the house's shared login); or where its
        author is not the deployment's declared
        principal, a principal standing declared — a
        foreign login, outside whatever its branch
        says, the case the branch form alone could
        not see. Everything else is the house's own
        work — the principal's openings from the
        house's branch forms, the seats' ``seat/``
        form among them — and lands no row. Where no
        principal stands declared, the author fact
        states nothing and is not judged. The row's
        refs carry the author, the branch, and the
        head repository the delivery stated, for
        main's read."""
        head = pr.get("head") or {}
        branch = str(head.get("ref") or "")
        head_repo = str((head.get("repo") or {}).get("full_name") or "")
        author = str((pr.get("user") or {}).get("login") or "")
        principal = str(principal or "")
        outside = (
            head_repo != repo
            or branch.startswith(
                domainwake.OUTSIDE_BRANCH_NAMESPACES)
            or (bool(principal) and author != principal))
        if not outside:
            return []
        number = int(pr["number"])
        wake_id = domainwake.record_wake(
            self.db, domainwake.KIND_OUTSIDE_PR,
            f"{repo}#{number} opened by {author or 'an unnamed author'}"
            f" from {branch or 'an unnamed branch'}"
            " — outside the house's seats",
            pull_request_id=pr_id,
            refs={"repo": repo, "number": number,
                  "title": str(pr.get("title", "")),
                  "author": author, "branch": branch,
                  "head_repo": head_repo,
                  "surface": "github pull_request opened"})
        self._note_wake(wake_id, f"{repo}#{number}")
        return ["wake.outside-pr"]

    def _wake_principal_comment(self, config, payload, repo,
                                issue_id) -> list[str]:
        """The wake surface's principal-comment class
        (GR #2138): a comment landing by the deployment's
        declared principal — the one comment class the
        design carries as first-class (the journal
        design's §5 #19 named it beside
        ``comment.created`` itself, from the same
        ``principal_login`` the derivation reads) —
        lands its wake row in the comment write's own
        transaction. The row is a record of the landing,
        never state: this layer holds no comments table
        and the row derives no routing. Only a creation
        lands it; an edit is the landing's amendment,
        not a second landing. A redelivered creation
        finds its row standing — judged on the comment's
        own id, the landing's natural key — and lands no
        second."""
        if str(payload.get("action", "")) != "created":
            return []
        principal = str(getattr(config, "principal_login", "") or "")
        comment = payload.get("comment") or {}
        author = str((comment.get("user") or {}).get("login") or "")
        if not principal or author != principal:
            return []
        comment_id = comment.get("id")
        if comment_id is not None:
            standing = self.db.execute(
                "SELECT id FROM wake_entries WHERE kind = %s"
                " AND issue_id = %s"
                " AND refs ->> 'comment_id' = %s",
                (domainwake.KIND_PRINCIPAL_COMMENT, issue_id,
                 str(comment_id)),
            ).fetchone()
            if standing is not None:
                return []
        issue = payload.get("issue") or {}
        number = int(issue.get("number") or 0)
        wake_id = domainwake.record_wake(
            self.db, domainwake.KIND_PRINCIPAL_COMMENT,
            f"{repo}#{number} — a comment landed by {author}",
            issue_id=issue_id,
            refs={"repo": repo, "number": number,
                  "author": author,
                  "comment_id": comment_id,
                  "url": str(comment.get("html_url") or ""),
                  "surface": "github issue_comment created"})
        self._note_wake(wake_id, f"{repo}#{number}")
        return ["wake.principal-comment"]

    def _wake_claim_refused(self, repo, issue_id, number, holder,
                            standing_holder, judgment,
                            surface) -> list[str]:
        """The claim-refused record (GR #2138), retired
        as a wake class (GR #2184): a claim judgment
        the writer refuses — a take against another's
        live hold, a release by a non-holder, a take
        naming no holder — leaves its record in the
        occasioning write's transaction: the attempt
        standing in the record as the attempt it was
        (GR #1729's form, whose journal append this
        layer does not keep). The attempting seat
        knows its refusal in its own act, and no act
        of main's stands behind the row, so the record
        is written as a record — no wake notice fires
        on it, it carries no main routing, and it
        stands in no disposal queue; its readers are
        the claims census and the audit, reading the
        record where it stands. A successful movement
        writes no row: the claim columns and the
        claims-channel notice are its record, in the
        receipts rule's shape."""
        domainwake.record_wake(
            self.db, domainwake.KIND_CLAIM_REFUSED,
            f"{repo}#{number} — claim {judgment}:"
            f" {holder or 'an unnamed holder'}",
            issue_id=issue_id,
            refs={"repo": repo, "number": number,
                  "holder": holder,
                  "standing_holder": standing_holder,
                  "judgment": judgment,
                  "surface": surface})
        return ["record.claim-refused"]

    def _gh_issue_dependencies(self, config, payload,
                               observed_at) -> list[str]:
        action = str(payload.get("action", ""))
        if action not in ("blocked_by_added", "blocked_by_removed"):
            return []
        repo, repo_id = self._gh_repo_id(payload)
        blocked = payload.get("blocked_issue") or {}
        blocking = payload.get("blocking_issue") or {}
        if not blocked.get("number") or not blocking.get("number"):
            return []
        blocked_id = upsert_issue(self.db, repo_id, blocked,
                                  with_labels=False)
        blocking_repo = payload.get("blocking_issue_repo") or {}
        blocking_full = str(blocking_repo.get("full_name") or repo)
        blocking_repo_id = (repo_id if blocking_full == repo
                            else ensure_repository(self.db, blocking_full))
        blocking_id = upsert_issue(self.db, blocking_repo_id, blocking,
                                   with_labels=False)
        if action == "blocked_by_added":
            self.db.execute(
                "UPDATE issues SET blocked_by = %s WHERE id = %s",
                (blocking_id, blocked_id),
            )
            writes = ["issue.blocked_by"]
            # The wake surface's blocker class, in the
            # native form (GR #1855): a blocked-by
            # entered against standing work is the
            # filing's naming of the wait, and it lands
            # its wake row in this write's transaction.
            blocked_ref = f"{repo}#{blocked['number']}"
            blocking_ref = f"{blocking_full}#{blocking['number']}"
            wake_id = domainwake.record_wake(
                self.db, domainwake.KIND_BLOCKER_CARD,
                f"{blocked_ref} stands blocked by {blocking_ref}"
                " — entered",
                issue_id=blocked_id,
                refs={"repo": repo,
                      "number": int(blocked["number"]),
                      "blocked_by_repo": blocking_full,
                      "blocked_by_number": int(blocking["number"]),
                      "surface": "github issue_dependencies"
                                 " blocked_by_added"})
            self._note_wake(wake_id, blocked_ref)
            writes.append("wake.blocker-card")
        else:
            # The relation's removal is the discharge
            # in its own form (GR #1890): where the
            # blocked card stands as a staged grouping's
            # member, the discharge act clears it and
            # lands the grouping's wake in this same
            # transaction; the standing clear below then
            # covers every other card the relation named.
            writes = self._discharge_wakes(
                blocking_id,
                f"{blocking_full}#{int(blocking['number'])}",
                how="relation-removed",
                surface="github issue_dependencies"
                        " blocked_by_removed",
                member_ids=(blocked_id,))
            self.db.execute(
                "UPDATE issues SET blocked_by = NULL"
                " WHERE id = %s AND blocked_by = %s",
                (blocked_id, blocking_id),
            )
            writes.append("issue.blocked_by_cleared")
        self._note("issues", blocked_id, f"{repo}#{blocked['number']}")
        return writes
