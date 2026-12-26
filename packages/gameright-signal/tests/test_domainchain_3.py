from __future__ import annotations
from domainchainkit import *  # noqa: F401,F403
from gameright.signal import (  # noqa: E402
    domainassign,
    domainconsume,
    domainread,
    domainschema,
    domainshadow,
)
from domainchainkit import _declares


class DomainChainPostgres_part2:
    def test_a_held_successor_stands_on_the_contended_leg(self):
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
        _id, _e, _g, member, pick, leg, _gr, _d = self._row(row_id)
        self.assertIsNone(pick)
        self.assertEqual(leg, "contended")
        self.assertEqual(member, successor)

    def test_a_blocked_successor_stands_on_member_standing(self):
        finisher = self._seat("gr-finisher")
        waiting = self._seat("gr-waiting")
        self._landed(finisher, 2001, body=_declares(2003))
        blocker = self._issue(2009)
        successor = self._issue(2003)
        self.db.execute(
            "UPDATE issues SET blocked_by = %s WHERE id = %s",
            (blocker, successor))
        self.db.commit()
        self._tree("wt-1")
        row_id = self._compute_chain(waiting, finisher)
        _id, _e, _g, member, pick, leg, _gr, _d = self._row(row_id)
        self.assertIsNone(pick)
        self.assertEqual(leg, "member-standing")
        self.assertEqual(member, successor)

    def test_an_unprepared_successor_stands_on_head_unprepared(self):
        finisher = self._seat("gr-finisher")
        waiting = self._seat("gr-waiting")
        self._landed(finisher, 2001, body=_declares(2003))
        successor = self._issue(2003)
        row_id = self._compute_chain(waiting, finisher)
        _id, _e, _g, member, pick, leg, _gr, _d = self._row(row_id)
        self.assertIsNone(pick)
        self.assertEqual(leg, "head-unprepared")
        self.assertEqual(member, successor)
        # The claim the draw took on the way stands
        # rolled back with the rest of the act.
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (successor,)), (None,))

    def test_a_successor_the_record_does_not_hold_stands_on_no_work(self):
        finisher = self._seat("gr-finisher")
        waiting = self._seat("gr-waiting")
        self._landed(finisher, 2001, body=_declares(2999))
        self._tree("wt-1")
        row_id = self._compute_chain(waiting, finisher)
        _id, _e, _g, member, pick, leg, _gr, _d = self._row(row_id)
        self.assertIsNone(pick)
        self.assertIsNone(member)
        self.assertEqual(leg, "no-work")

    def test_no_declaration_falls_back_to_the_grouping_draw(self):
        finisher = self._seat("gr-finisher")
        waiting = self._seat("gr-waiting")
        self._landed(finisher, 2001, body="The landed work, no declaration.")
        umbrella, members = self._grouping(2002, [2004])
        self._tree("wt-1")
        row_id = self._compute_chain(waiting, finisher)
        _id, _e, grouping_id, _m, pick, leg, _g, _d = self._row(row_id)
        self.assertIsNone(leg)
        self.assertEqual(grouping_id, umbrella)
        self.assertNotIn("form", pick)
        self.assertEqual(
            [m["issue_id"] for m in pick["members"]], members)

    def test_a_terminal_declaration_falls_back(self):
        finisher = self._seat("gr-finisher")
        waiting = self._seat("gr-waiting")
        self._landed(
            finisher, 2001,
            body="The landed work.\n\n"
                 "**Successor declaration (§4.2):** none\n")
        umbrella, members = self._grouping(2002, [2004])
        self._tree("wt-1")
        row_id = self._compute_chain(waiting, finisher)
        _id, _e, grouping_id, _m, pick, leg, _g, _d = self._row(row_id)
        self.assertIsNone(leg)
        self.assertEqual(grouping_id, umbrella)
        self.assertEqual(
            [m["issue_id"] for m in pick["members"]], members)

    def test_an_action_declaration_falls_back(self):
        finisher = self._seat("gr-finisher")
        waiting = self._seat("gr-waiting")
        self._landed(
            finisher, 2001,
            body="The landed work.\n\n"
                 "**Successor declaration (§4.2):** file the audit"
                 " card (owner: GameRight, trigger: on-finish)\n")
        umbrella, members = self._grouping(2002, [2004])
        self._tree("wt-1")
        row_id = self._compute_chain(waiting, finisher)
        _id, _e, grouping_id, _m, pick, leg, _g, _d = self._row(row_id)
        self.assertIsNone(leg)
        self.assertEqual(grouping_id, umbrella)
        self.assertEqual(
            [m["issue_id"] for m in pick["members"]], members)

    def test_another_occasions_declaration_falls_back(self):
        finisher = self._seat("gr-finisher")
        waiting = self._seat("gr-waiting")
        self._landed(
            finisher, 2001,
            body="The landed work.\n\n"
                 "**Successor declaration (§4.2):** #2003 "
                 "(owner: GameRight, trigger: on-merge)\n")
        self._issue(2003)
        umbrella, members = self._grouping(2002, [2004])
        self._tree("wt-1")
        row_id = self._compute_chain(waiting, finisher)
        _id, _e, grouping_id, _m, pick, leg, _g, _d = self._row(row_id)
        self.assertIsNone(leg)
        self.assertEqual(grouping_id, umbrella)
        self.assertEqual(
            [m["issue_id"] for m in pick["members"]], members)

    def test_the_narrowed_draw_takes_the_named_card(self):
        waiting = self._seat("gr-waiting")
        first = self._issue(2010)
        named = self._issue(2011)
        self._tree("wt-1")
        self._tree("wt-2")
        whole = domainassign.assign_next_in(self.db, waiting)
        self.assertEqual(whole.assignment.issue_id, first)
        self.db.rollback()
        narrowed = domainassign.assign_next_in(
            self.db, waiting, issue_id=named)
        self.assertIsNotNone(narrowed.assignment)
        self.assertEqual(narrowed.assignment.issue_id, named)
        self.db.rollback()
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (named,)), (None,))

    def test_the_narrowed_draw_refuses_a_finished_worker_by_name(self):
        finisher = self._seat("gr-finisher")
        named = self._issue(2011)
        self.db.execute(
            "UPDATE workers SET standing = 'finished' WHERE id = %s",
            (finisher,))
        self.db.commit()
        with self.assertRaises(domainassign.AssignmentRefusal):
            domainassign.assign_next_in(
                self.db, finisher, issue_id=named)
        self.db.rollback()

    def test_a_loose_pick_grades_agreement_when_the_seating_takes_it(self):
        row_id, successor = self._chain_pick_row()
        umbrella, members = self._grouping(2010, [2011])
        self.db.execute(
            "UPDATE issues SET parent_id = %s WHERE id = %s",
            (umbrella, successor))
        self.db.commit()
        actual = domainshadow.ActualOutcome(
            seated=True, grouping_issue_id=umbrella,
            member_issue_ids=(members[0], successor),
            job_ids=(901,), seat_worker_id=None,
            words="a staged seating")
        _id, _e, _g, _m, _p, _l, grade, detail = self._grade(row_id, actual)
        self.assertEqual(grade, "agreement")
        self.assertIn(f"issue {successor}", detail)

    def test_a_loose_pick_grades_chose_differently(self):
        row_id, _successor = self._chain_pick_row()
        umbrella, members = self._grouping(2010, [2011])
        actual = domainshadow.ActualOutcome(
            seated=True, grouping_issue_id=umbrella,
            member_issue_ids=tuple(members), job_ids=(901,),
            seat_worker_id=None, words="a staged seating")
        _id, _e, _g, _m, _p, _l, grade, _d = self._grade(row_id, actual)
        self.assertEqual(grade, "chose-differently")
