from __future__ import annotations
from domainchainkit import *  # noqa: F401,F403
import unittest
from gameright.signal import (  # noqa: E402
    domainassign,
    domainconsume,
    domainread,
    domainschema,
    domainshadow,
)
from domainchainkit import _declares


class DomainChainPostgres_part3:
    def test_a_loose_pick_grades_shadow_unfilled(self):
        row_id, _successor = self._chain_pick_row()
        actual = domainshadow.ActualOutcome(
            seated=False, grouping_issue_id=None,
            member_issue_ids=(), job_ids=(), seat_worker_id=None,
            words="the seat stood unfilled: no grouping stands")
        _id, _e, _g, _m, _p, _l, grade, _d = self._grade(row_id, actual)
        self.assertEqual(grade, "shadow-unfilled")

    def test_a_loose_pick_grades_stale_face(self):
        row_id, successor = self._chain_pick_row()
        other = self._seat("gr-other")
        self.db.execute(
            "INSERT INTO work_records (worker_id, issue_id, desk, door)"
            " VALUES (%s, %s, 'GameRight', '')",
            (other, successor))
        self.db.commit()
        umbrella, members = self._grouping(2010, [2011])
        actual = domainshadow.ActualOutcome(
            seated=True, grouping_issue_id=umbrella,
            member_issue_ids=tuple(members), job_ids=(901,),
            seat_worker_id=None, words="a staged seating")
        _id, _e, _g, _m, _p, _l, grade, _d = self._grade(row_id, actual)
        self.assertEqual(grade, "stale-face")

    def test_a_chain_leg_grades_actual_over_leg(self):
        finisher = self._seat("gr-finisher")
        waiting = self._seat("gr-waiting")
        holder = self._seat("gr-holder")
        self._landed(finisher, 2001, body=_declares(2003))
        successor = self._issue(2003)
        self.db.execute(
            "UPDATE issues SET claimed_by = %s,"
            " claimed_at = clock_timestamp() WHERE id = %s",
            (holder, successor))
        self.db.commit()
        self._tree("wt-1")
        row_id = self._compute_chain(waiting, finisher)
        umbrella, members = self._grouping(2010, [2011])
        actual = domainshadow.ActualOutcome(
            seated=True, grouping_issue_id=umbrella,
            member_issue_ids=tuple(members), job_ids=(901,),
            seat_worker_id=None, words="a staged seating")
        _id, _e, _g, _m, _p, leg, grade, _d = self._grade(row_id, actual)
        self.assertEqual(leg, "contended")
        self.assertEqual(grade, "actual-over-leg")


if __name__ == "__main__":
    unittest.main()
