from __future__ import annotations
from .. import statusactive, statusclaimboard, statusclaimjournal
from .. import statusclaims, statuspacket
from .config import is_bot


class ClaimsSweepEvents:
    def _ensure_board_label(
        self, dry_run: bool, label: str | None = None
    ) -> str:
        """Ensure the board carries a claim label
        before it is applied anywhere (the claim label
        by default, its active companion when named);
        "" when it stands, else the reason it could
        not be made to stand. The board's labels are
        read once per pass."""
        label = label or self.label
        if self._board_labels is None:
            self._board_labels = self.gh.board_labels()
            if self._board_labels is None:
                return (
                    "the board's labels could not be read, "
                    f"so the {label} label could not be ensured"
                )
        if label in self._board_labels:
            return ""
        if dry_run:
            return ""
        if not self.gh.create_label(label):
            return f"creating the {label} label on the board failed"
        self._board_labels.append(label)
        return ""

    def sweep(self, dry_run: bool = False) -> list[tuple[int, str]]:
        prs = self.gh.open_prs()
        if self.form == "assignment":
            # The journal leg reads once for the whole
            # pass; a journal that cannot answer refuses
            # the pass before any act (never blind).
            self._claims()
        results: list[tuple[int, str]] = []
        seen: set[int] = set()
        for record in self.gh.open_issues():
            number = record["number"]
            entry = self._entry_for(record, prs)
            labels = record.get("labels") or []
            assigned = bool(
                statusclaimboard.assignee_logins(record)
            )
            if entry is None and not (
                self.label in labels
                or self.active_label in labels
                or assigned
            ):
                continue
            seen.add(number)
            if self.form == "assignment":
                outcome = self.evaluate_issue_assignment(
                    record, entry, dry_run
                )
            else:
                outcome = self.evaluate_issue(record, entry, dry_run)
            results.append((number, outcome))
        for label in (self.label, self.active_label):
            self._walk_labelled(label, prs, seen, results, dry_run)
        if self.form == "assignment":
            self._walk_assigned(prs, seen, results, dry_run)
        results.sort(key=lambda pair: pair[0])
        return results

    def _walk_assigned(
        self,
        prs: list[dict],
        seen: set[int],
        results: list[tuple[int, str]],
        dry_run: bool,
    ) -> None:
        """The assignment's standing set, in any state:
        the issues the other passes did not reach — a
        closed issue still carrying an assignment, the
        fossil the open-issue pass cannot see. A client
        that cannot list the set leaves the walk undone;
        the event handler still covers closes as they
        happen."""
        walker = getattr(self.gh, "assigned_issues", None)
        if walker is None:
            return
        for record in walker():
            number = record["number"]
            if number in seen:
                continue
            seen.add(number)
            if record.get("state") != "open":
                results.append(
                    (number, self.evaluate_closed(record, dry_run))
                )
            else:
                entry = self._entry_for(record, prs)
                results.append(
                    (
                        number,
                        self.evaluate_issue_assignment(
                            record, entry, dry_run
                        ),
                    )
                )

    def _walk_labelled(
        self,
        label: str,
        prs: list[dict],
        seen: set[int],
        results: list[tuple[int, str]],
        dry_run: bool,
    ) -> None:
        """One label's standing set, in any state: the
        issues the main pass did not reach — a closed
        issue still wearing the label, or an open one
        its read raced."""
        for record in self.gh.labelled_issues(label):
            number = record["number"]
            if number in seen:
                continue
            seen.add(number)
            if record.get("state") != "open":
                results.append(
                    (number, self.evaluate_closed(record, dry_run))
                )
            else:
                # An open labelled issue the main pass
                # did not reach (its read raced the
                # label's): judge it by the same pass.
                entry = self._entry_for(record, prs)
                if self.form == "assignment":
                    outcome = self.evaluate_issue_assignment(
                        record, entry, dry_run
                    )
                else:
                    outcome = self.evaluate_issue(record, entry, dry_run)
                results.append((number, outcome))

    def handle_event(self, event_name: str, event: dict) -> tuple[int | None, str]:
        """One event's handling: (issue number, outcome
        words). Only events that can change claim state
        reach an evaluation; the rest are ignored with
        their reason, without a board read."""
        issue = event.get("issue") or {}
        number = issue.get("number")
        if not number:
            return None, "ignored"
        if self.form == "assignment":
            # An assignment-form board's claim state
            # changes with its assignment and its close
            # (issue #1460): comment grammar is not read
            # there at all, and no comment is posted.
            if event_name != "issues" or event.get("action") not in (
                "assigned", "unassigned", "closed",
            ):
                return number, "ignored"
            if "pull_request" in issue:
                return number, "ignored (pull request)"
            record = self.gh.issue(number)
            if record is None:
                return number, "unread"
            if event.get("action") == "closed":
                return number, self.evaluate_closed(record)
            prs = self.gh.open_prs()
            entry = self._entry_for(record, prs)
            outcome = self.evaluate_issue_assignment(record, entry)
            return number, (
                "no-act" if outcome in ("held", "clean") else outcome
            )
        if event_name == "issues":
            if event.get("action") == "closed" and "pull_request" not in issue:
                record = self.gh.issue(number)
                if record is None:
                    return number, "unread"
                return number, self.evaluate_closed(record)
            return number, "ignored"
        if event_name != "issue_comment" or event.get("action") != "created":
            return None, "ignored"
        comment = event.get("comment") or {}
        if is_bot(comment.get("user")):
            return number, "ignored (bot)"
        if "pull_request" in issue:
            return number, "ignored (pull request)"
        body = comment.get("body") or ""
        claim = statusclaims.parse_claim_record(body)
        release = (
            None if claim is not None
            else statusclaims.parse_release_record(body)
        )
        if claim is None and release is None:
            return number, "ignored"
        parsed = claim if claim is not None else release
        if "malformed" in parsed:
            return number, "ignored (malformed)"
        record = self.gh.issue(number)
        if record is None:
            return number, "unread"
        if str(record.get("state", "")).upper() != "OPEN":
            return number, "ignored (closed)"
        prs = self.gh.open_prs()
        comments = record.get("comments")
        if not isinstance(comments, list):
            comments = []
        entry = statusclaims.issue_ledger(number, comments, prs, self.now)
        outcome = self.evaluate_issue(record, entry)
        return number, ("no-act" if outcome in ("held", "clean") else outcome)
