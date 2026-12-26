from __future__ import annotations
from domainwakekit import *  # noqa: F401,F403
import unittest
from domainwakekit import REPO, _issue, _payload


class DomainWakePostgres_part3:
    def test_discharge_lands_on_the_blockers_close(self):
        self._stage_grouping()
        self.assertIsNotNone(self._blocked_by(1901))
        closed = dict(_issue(1700), state="closed",
                      closed_at="2026-12-22T09:00:00Z")
        writes = self.writer.github_webhook(
            "issues", _payload("closed", issue=closed))
        self.assertIn("wake.grouping-discharged", writes)
        rows = self._wakes("grouping-discharged")
        self.assertEqual(len(rows), 1)
        kind, subject, issue_id, pr_id, worker_id, relay_id, refs, disp = (
            rows[0])
        # The row names the grouping: its subject is the
        # umbrella, its text the discharged relation.
        self.assertEqual(issue_id, self._issue_id(1900))
        self.assertIsNone(pr_id)
        self.assertIsNone(worker_id)
        self.assertIsNone(disp)
        self.assertIn(f"{REPO}#1900", subject)
        self.assertIn(f"{REPO}#1901", subject)
        self.assertIn(f"{REPO}#1700", subject)
        self.assertEqual(refs["discharged_by"], "blocker-closed")
        self.assertEqual(refs["blocker_issue_id"], self._issue_id(1700))
        self.assertEqual(refs["member_refs"], [f"{REPO}#1901"])
        # The discharge is real in the record: the
        # satisfied relation no longer stands.
        self.assertIsNone(self._blocked_by(1901))
        # The close carried again — a redelivery, an
        # edit on the closed card — discharges nothing
        # twice: the row already stands closed, so no
        # transition stands to occasion a second wake.
        self.writer.github_webhook(
            "issues", _payload("closed", issue=closed))
        self.writer.github_webhook(
            "issues", _payload("edited", issue=closed))
        self.assertEqual(len(self._wakes("grouping-discharged")), 1)

    def test_discharge_lands_on_the_relations_removal(self):
        self._stage_grouping()
        writes = self.writer.github_webhook(
            "issue_dependencies", _payload(
                "blocked_by_removed",
                blocked_issue=_issue(1901),
                blocking_issue=_issue(1700),
                blocking_issue_repo={"full_name": REPO}))
        self.assertIn("wake.grouping-discharged", writes)
        rows = self._wakes("grouping-discharged")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][6]["discharged_by"],
                         "relation-removed")
        self.assertEqual(rows[0][2], self._issue_id(1900))
        self.assertIsNone(self._blocked_by(1901))

    def test_a_discharge_with_no_grouping_lands_no_wake(self):
        # The negative specimen: a loose card blocked
        # by the closing card — no staged grouping
        # behind the discharge, no wake, and the
        # relation stands as it stood (the discharge
        # class is the grouping's).
        self.writer.github_webhook(
            "issues", _payload("opened", issue=_issue(1901)))
        self.writer.github_webhook(
            "issues", _payload("opened", issue=_issue(1700)))
        self.writer.github_webhook(
            "issue_dependencies", _payload(
                "blocked_by_added",
                blocked_issue=_issue(1901),
                blocking_issue=_issue(1700),
                blocked_issue_id=111, blocking_issue_id=222,
                blocking_issue_repo={"full_name": REPO}))
        closed = dict(_issue(1700), state="closed",
                      closed_at="2026-12-22T09:00:00Z")
        writes = self.writer.github_webhook(
            "issues", _payload("closed", issue=closed))
        self.assertNotIn("wake.grouping-discharged", writes)
        self.assertEqual(self._wakes("grouping-discharged"), [])
        self.assertIsNotNone(self._blocked_by(1901))


if __name__ == "__main__":
    unittest.main()
