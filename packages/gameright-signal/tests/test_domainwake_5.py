from __future__ import annotations
from domainwakekit import *  # noqa: F401,F403
import unittest
from domainwakekit import REPO, _field, _issue, _payload
from gameright.signal import domainwake  # noqa: E402


class DomainWakePostgres_part4:
    # -- GR #2134: the beginning's disposal, and the
    # named aging of an unclaimed entry --

    def _beginning_wake(self):
        rows = [row for row in self._wakes("blocker-card")
                if row[6].get("surface") ==
                "github issue_dependencies blocked_by_added"]
        self.assertEqual(len(rows), 1)
        return rows[0]

    def test_the_beginning_is_disposed_on_the_blockers_close(self):
        self._stage_grouping()
        beginning = self._beginning_wake()
        self.assertIsNone(beginning[7])
        closed = dict(_issue(1700), state="closed",
                      closed_at="2026-12-22T09:00:00Z")
        writes = self.writer.github_webhook(
            "issues", _payload("closed", issue=closed))
        self.assertIn("wake.blocker-card.disposed", writes)
        # The beginning's row ends acted, its reason the
        # discharge itself; the grouping's discharge row
        # is a different row, standing open for its own
        # consumer (the draw).
        self.assertEqual(self._beginning_wake()[7], "acted")
        reason = self.db.execute(
            "SELECT disposition_reason FROM wake_entries"
            " WHERE kind = 'blocker-card'").fetchone()[0]
        self.assertIn(f"{REPO}#1700", reason)
        self.assertIn("closed", reason)
        discharged = self._wakes("grouping-discharged")
        self.assertEqual(len(discharged), 1)
        self.assertIsNone(discharged[0][7])

    def test_the_beginning_is_disposed_on_the_relations_removal(self):
        self._stage_grouping()
        writes = self.writer.github_webhook(
            "issue_dependencies", _payload(
                "blocked_by_removed",
                blocked_issue=_issue(1901),
                blocking_issue=_issue(1700),
                blocking_issue_repo={"full_name": REPO}))
        self.assertIn("wake.blocker-card.disposed", writes)
        self.assertEqual(self._beginning_wake()[7], "acted")
        reason = self.db.execute(
            "SELECT disposition_reason FROM wake_entries"
            " WHERE kind = 'blocker-card'").fetchone()[0]
        self.assertIn("was removed", reason)

    def test_a_loose_beginning_is_disposed_on_the_blockers_close(self):
        # No staged grouping behind the member: the
        # grouping class lands no wake (its standing
        # negative), and the beginning's own row still
        # ends at the discharge — the disposal is the
        # beginning's, not the grouping's.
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
        self.assertEqual(self._beginning_wake()[7], "acted")
        self.assertNotIn("delivery.block-cleared", writes)

    def test_a_recorded_wait_delivers_when_the_blocker_closes(self):
        # The desk recorded the wait. The blocker's close
        # writes that desk a delivery; the beginning's
        # row still ends at the discharge.
        self.writer.github_webhook(
            "issues", _payload("opened", issue=_issue(1901)))
        self.writer.github_webhook(
            "issues", _payload("opened", issue=_issue(1700)))
        from gameright.signal.domainwrite.blocked import (
            record_blocked_wait)
        record_blocked_wait(
            self.db, f"{REPO}#1901", f"{REPO}#1700", "Grok Build")
        self.db.commit()
        closed = dict(_issue(1700), state="closed",
                      closed_at="2026-12-22T09:00:00Z")
        writes = self.writer.github_webhook(
            "issues", _payload("closed", issue=closed))
        self.assertIn("delivery.block-cleared", writes)
        self.assertNotIn("wake.grouping-discharged", writes)
        row = self.db.execute(
            "SELECT desk, summary FROM deliveries"
            " WHERE desk = %s",
            ("Grok Build",),
        ).fetchone()
        self.assertIsNotNone(row)
        self.assertIn(f"{REPO}#1901", row[1])
        self.assertIn(f"{REPO}#1700", row[1])
        self.assertEqual(self._beginning_wake()[7], "acted")

    def test_a_priority_entry_on_the_same_card_stands_untouched(self):
        # The discharge disposes the beginning's rows,
        # known by their surface; a field entry's
        # blocker-card row on the same card is main's
        # class and stands open for main's act.
        self.writer.github_webhook(
            "issues", _payload("opened", issue=_issue(1901)))
        self.writer.github_webhook(
            "issues", _payload("opened", issue=_issue(1902)))
        self.writer.github_webhook(
            "issues", _field("field_added", number=1902,
                             value="high"))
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
        self.writer.github_webhook(
            "issues", _payload("closed", issue=closed))
        rows = {row[6].get("surface"): row[7]
                for row in self._wakes("blocker-card")}
        self.assertEqual(
            rows["github issue_dependencies blocked_by_added"],
            "acted")
        self.assertIsNone(rows["github issues field_added"])

    # -- the named aging: standing_conditions --

    def _aged_beginning(self, hours=2):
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
        self.db.execute(
            "UPDATE wake_entries SET entered_at ="
            " clock_timestamp() - (%s || ' hours')::interval",
            (str(hours),))
        self.db.commit()
        return self.db.execute(
            "SELECT id FROM wake_entries").fetchone()[0]

    def _wake_conditions(self):
        return self.db.execute(
            "SELECT condition, \"table\", row_id, key, ground"
            " FROM standing_conditions"
            " WHERE condition = 'wake-undisposed'"
        ).fetchall()

    def test_an_unclaimed_entry_ages_into_a_standing_condition(self):
        wake_id = self._aged_beginning()
        rows = self._wake_conditions()
        self.assertEqual(len(rows), 1)
        condition, table, row_id, key, ground = rows[0]
        self.assertEqual(table, "wake_entries")
        self.assertEqual(row_id, wake_id)
        self.assertIn("blocker-card", key)
        self.assertIn("blocker-card", ground)
        self.assertIn(f"{REPO}#1901", ground)

    def test_a_fresh_entry_stands_inside_its_hour(self):
        self._aged_beginning(hours=0)
        self.assertEqual(self._wake_conditions(), [])

    def test_a_disposed_entry_ages_into_nothing(self):
        wake_id = self._aged_beginning()
        domainwake.dispose_wake(self.db, wake_id, "acted")
        self.assertEqual(self._wake_conditions(), [])


if __name__ == "__main__":
    unittest.main()
