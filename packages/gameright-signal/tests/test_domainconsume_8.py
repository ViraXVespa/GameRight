from __future__ import annotations
from domainconsumekit import *  # noqa: F401,F403
from gameright.signal import (  # noqa: E402
    domainassign,
    domainconsume,
    domainread,
    domainrelay,
    domainschema,
    domainwake,
    domainwrite,
)
from domainconsumekit import REPO, _issue, _payload


class DomainRefillPostgres_part4:
    def test_a_grouping_with_a_claimed_member_is_not_the_draw(self):
        self._entry()
        holder = self._seat("gr-holder")
        _u1, taken = self._grouping(1915, [1859])
        self._working(holder, taken[0])
        worker = self._seat("gr-worker")
        done = self._issue(1860, state="closed")
        self._claimless_job(worker, done)
        waiting = self._seat("gr-waiting")
        _u2, standing = self._grouping(1916, [1861])
        self._tree("wt-1")
        consumer = self._consumer()
        self._finish("gr-worker")
        result = self._wake(consumer)
        # The first grouping stands taken by its
        # holder's live claim; the draw takes the next
        # grouping standing for the desk.
        self.assertEqual(len(result.refilled), 1)
        self.assertEqual(
            result.refilled[0].grouping_ref, "GameRight#1916")
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (standing[0],)), (waiting,))

    def test_a_blocked_member_stands_named(self):
        self._entry()
        worker = self._seat("gr-worker")
        done = self._issue(1862, state="closed")
        self._claimless_job(worker, done)
        self._seat("gr-waiting")
        _umbrella, members = self._grouping(1917, [1863])
        blocker = self._issue(1864)
        self.db.execute(
            "UPDATE issues SET blocked_by = %s WHERE id = %s",
            (blocker, members[0]))
        self.db.commit()
        self._tree("wt-1")
        consumer = self._consumer()
        self._finish("gr-worker")
        result = self._wake(consumer)
        self.assertEqual(result.refilled, [])
        self.assertEqual(len(result.unfilled), 1)
        unfilled = result.unfilled[0]
        self.assertEqual(unfilled.reason, "member-standing")
        self.assertIn("GameRight#1863", unfilled.detail)
        self.assertIn("blocked by GameRight#1864", unfilled.detail)
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (members[0],)), (None,))

    def test_the_grouping_lands_from_the_boards_own_events(self):
        # The ruling's proof: the grouping is authored
        # on the board and nowhere else — delivered as
        # the board's own events (the umbrella's issue
        # events, the sub_issues relations), it stands
        # in the derived grouping view, and the draw
        # takes it from the projection.
        self._entry()
        self.writer.github_webhook(
            "issues", _payload("opened", issue=_issue(1920)))
        self.writer.github_webhook(
            "issues", _payload("opened", issue=_issue(1921)))
        self.writer.github_webhook(
            "issues", _payload("opened", issue=_issue(1922)))
        for member in (1921, 1922):
            self.writer.github_webhook(
                "sub_issues",
                _payload("parent_issue_added",
                         sub_issue=_issue(member),
                         parent_issue=_issue(1920),
                         parent_issue_repo={"full_name": REPO}))
        row = self._one(
            "SELECT ready, members, open_members, claimed_members"
            " FROM standing_groupings WHERE number = 1920")
        self.assertEqual(row, (True, 2, 2, 0))
        # Triage's unready naming lands the same way —
        # an issue event carrying the label — and the
        # view's readiness follows the record.
        named = _issue(1920)
        named["labels"] = [{"name": "grouping:unready"}]
        self.writer.github_webhook(
            "issues", _payload("labeled", issue=named))
        row = self._one(
            "SELECT ready FROM standing_groupings WHERE number = 1920")
        self.assertEqual(row, (False,))
        named["labels"] = []
        self.writer.github_webhook(
            "issues", _payload("unlabeled", issue=named))
        row = self._one(
            "SELECT ready FROM standing_groupings WHERE number = 1920")
        self.assertEqual(row, (True,))
        # And the draw takes the grouping the events
        # authored, whole.
        worker = self._seat("gr-board-worker")
        done = self._issue(1865, state="closed")
        self._claimless_job(worker, done)
        waiting = self._seat("gr-board-waiting")
        self._tree("wt-1")
        self._tree("wt-2")
        consumer = self._consumer()
        self._finish("gr-board-worker")
        result = self._wake(consumer)
        self.assertEqual(len(result.refilled), 1)
        refill = result.refilled[0]
        self.assertEqual(refill.grouping_ref, "GameRight#1920")
        self.assertEqual(
            refill.member_refs, ("GameRight#1921", "GameRight#1922"))
        for number in (1921, 1922):
            self.assertEqual(
                self._one(
                    "SELECT claimed_by FROM issues WHERE number = %s",
                    (number,)), (waiting,))

    def test_a_finish_no_relation_names_writes_no_row(self):
        stray = self.db.execute(
            "INSERT INTO workers (name, kind, standing)"
            " VALUES ('stray-seat', 'seat', 'finished') RETURNING id"
        ).fetchone()[0]
        self.db.commit()
        consumer = self._consumer()
        payload = domainwrite.domain_payload(
            "workers", stray, "stray-seat")
        self.db.execute("SELECT pg_notify('gameright_domain', %s)",
                        (payload,))
        self.db.commit()
        result = self._wake(consumer)
        self.assertEqual(result.refilled, [])
        self.assertEqual(result.unfilled, [])
        self.assertEqual(self._outcomes(), [])
        self.assertEqual(len(result.refusals), 1)
        self.assertIn("no desk's relation names", result.refusals[0])

    def test_a_discharge_wake_disposes_acted_when_seated(self):
        self._entry()
        worker = self._seat("gr-worker")
        done = self._issue(1870, state="closed")
        self._claimless_job(worker, done)
        self._seat("gr-waiting")
        umbrella, _members = self._grouping(1920, [1871])
        self._tree("wt-1")
        wake_id = self._discharge_wake(umbrella, 1920)
        consumer = self._consumer()
        self._finish("gr-worker")
        result = self._wake(consumer)
        self.assertEqual(len(result.refilled), 1)
        self.assertEqual(len(result.discharges), 1)
        disposed = result.discharges[0]
        self.assertEqual(disposed.wake_id, wake_id)
        self.assertEqual(disposed.disposition, "acted")
        self.assertIn("seated", disposed.reason)
        self.assertEqual(self._wake_row(wake_id)[0], "acted")

    def test_a_discharge_wake_disposes_no_act_with_its_standing(self):
        self._entry()
        worker = self._seat("gr-worker")
        done = self._issue(1872, state="closed")
        self._claimless_job(worker, done)
        self._seat("gr-waiting")
        # The grouping ahead in the record's order
        # seats; the discharged grouping behind it
        # stands ready and unseated.
        self._grouping(1921, [1873])
        umbrella, _members = self._grouping(1922, [1874])
        self._tree("wt-1")
        self._tree("wt-2")
        wake_id = self._discharge_wake(umbrella, 1922)
        consumer = self._consumer()
        self._finish("gr-worker")
        result = self._wake(consumer)
        self.assertEqual(len(result.refilled), 1)
        self.assertEqual(
            result.refilled[0].grouping_ref, "GameRight#1921")
        self.assertEqual(len(result.discharges), 1)
        disposed = result.discharges[0]
        self.assertEqual(disposed.disposition, "no-act")
        self.assertIn("GameRight#1922", disposed.reason)
        self.assertIn("stands ready", disposed.reason)
        self.assertIn("GameRight#1921", disposed.reason)
        row = self._wake_row(wake_id)
        self.assertEqual(row[0], "no-act")
        self.assertEqual(row[1], disposed.reason)
