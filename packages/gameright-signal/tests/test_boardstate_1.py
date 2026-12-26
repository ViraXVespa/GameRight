from __future__ import annotations
from boardstatekit import *  # noqa: F401,F403
import unittest
from gameright.signal.boardstate import (  # noqa: E402
    FLAG_BLOCKED_UNNAMED, FLAG_DEPENDENTS_UNWIRED, FLAG_FILING_NO_ACCEPTANCE,
    FLAG_FINDING_NO_DISPOSITION, FLAG_GROUPING_NO_DOOR,
    FLAG_GROUPING_NO_MILESTONE, FLAG_GROUPING_UNDECLARED_DOOR,
    FLAG_SPENT_LINK, FLAG_UNTRIAGED_FILING, FILING_FLAG_FORMS,
    GROUPING_FLAG_FORMS, JOURNAL_FLAG_FORMS, BlockerRef, BoardIssue,
    DoorReading, acceptance_head, apply_plan, declared_dependents,
    declared_disposition, flag_key, flag_record, named_bars, read_board,
    reconcile_board,
)
from boardstatekit import DAY, FixtureHand, HEADED, NOW, R, audit_board, issue


class AuditBoardTests(unittest.TestCase):
    def test_the_audit_set_exactly(self):
        plan = reconcile_board(audit_board(), NOW)
        self.assertEqual([a.issue.number for a in plan.reconcile], [1052])
        flags = {f.issue.number: f.form for f in plan.flags}
        self.assertEqual(flags, {941: FLAG_SPENT_LINK, 1135: FLAG_BLOCKED_UNNAMED})
        self.assertEqual(
            sorted(i.number for i in plan.standing), [1053, 1065, 1136, 1141, 1200])
        self.assertEqual(plan.skipped, [])

    def test_the_1052_form_reconciles(self):
        plan = reconcile_board(audit_board(), NOW)
        act = plan.reconcile[0]
        self.assertEqual([b.number for b in act.blockers], [1051])

    def test_a_persons_word_is_a_bar_not_a_discharge(self):
        board = [issue(300, labels=("blocked",),
                       body="Held for the Author's word until the release publishes." + HEADED,
                       blocked_by=(BlockerRef(299, "closed"),))]
        plan = reconcile_board(board, NOW)
        self.assertEqual(plan.reconcile, [])
        self.assertEqual([f.form for f in plan.flags], [FLAG_SPENT_LINK])

    def test_a_calendar_bar_flags_spent_link(self):
        board = [issue(301, labels=("blocked",),
                       body="Waiting for the 2026-12-24 window to close." + HEADED,
                       blocked_by=(BlockerRef(299, "closed"),))]
        plan = reconcile_board(board, NOW)
        self.assertEqual([f.form for f in plan.flags], [FLAG_SPENT_LINK])

    def test_another_wait_label_flags_spent_link(self):
        board = [issue(302, labels=("blocked", "awaiting-verdict"),
                       body="A rename, fully stated." + HEADED,
                       blocked_by=(BlockerRef(299, "closed"),))]
        plan = reconcile_board(board, NOW)
        self.assertEqual([f.form for f in plan.flags], [FLAG_SPENT_LINK])
        self.assertIn("awaiting-verdict", plan.flags[0].detail)

    def test_a_mixed_blocker_set_stands(self):
        board = [issue(303, labels=("blocked",),
                       blocked_by=(BlockerRef(299, "closed"), BlockerRef(298, "open")))]
        plan = reconcile_board(board, NOW)
        self.assertEqual([i.number for i in plan.standing], [303])
        self.assertEqual(plan.flags, [])

    def test_unread_links_are_skipped_never_judged(self):
        board = [issue(304, labels=("blocked",), blocked_by=None),
                 issue(305, labels=(), blocked_by=None)]
        plan = reconcile_board(board, NOW)
        self.assertEqual(sorted(i.number for i in plan.skipped), [304, 305])
        self.assertEqual(plan.reconcile, [])
        self.assertEqual(plan.flags, [])

    def test_untriaged_filing_past_grace_flags(self):
        board = [issue(306, labels=(), created_at=NOW - 3 * DAY, blocked_by=())]
        plan = reconcile_board(board, NOW)
        self.assertEqual([f.form for f in plan.flags], [FLAG_UNTRIAGED_FILING])

    def test_a_filing_with_a_link_is_triaged(self):
        board = [issue(307, labels=(), created_at=NOW - 3 * DAY,
                       blocked_by=(BlockerRef(298, "open"),))]
        plan = reconcile_board(board, NOW)
        self.assertEqual([i.number for i in plan.standing], [307])

    def test_staged_discharge_specimen(self):
        # The staged specimen: close the blocker, and the
        # dependent's stale label reconciles on the next run.
        board = [issue(400, labels=("blocked",),
                       body="A rename, fully stated." + HEADED,
                       blocked_by=(BlockerRef(399, "open"),))]
        first = reconcile_board(board, NOW)
        self.assertEqual(first.reconcile, [])
        board[0].blocked_by = (BlockerRef(399, "closed"),)
        second = reconcile_board(board, NOW + 60)
        self.assertEqual([a.issue.number for a in second.reconcile], [400])

    def test_a_wait_declared_about_another_issue_is_not_a_bar(self):
        board = [
            issue(500, labels=("blocked",), body="A rename, fully stated." + HEADED,
                  comments=("#501 is blocked by #499.",),
                  blocked_by=(BlockerRef(499, "closed"),)),
            issue(501, labels=("priority:low",), blocked_by=()),
        ]
        plan = reconcile_board(board, NOW)
        self.assertEqual([a.issue.number for a in plan.reconcile], [500])


class NamedBarsTests(unittest.TestCase):
    def test_the_blockers_own_declaration_is_not_another_bar(self):
        bars, other = named_bars(
            issue(600, body="Blocked by #599, as staged."), {599, 600})
        self.assertEqual(bars, {599})
        self.assertFalse(other)

    def test_a_non_issue_object_is_another_bar(self):
        bars, other = named_bars(
            issue(601, body="Waiting on the vendor's reply."), {601})
        self.assertEqual(bars, set())
        self.assertTrue(other)

    def test_a_bare_reference_is_not_a_bar(self):
        bars, other = named_bars(
            issue(602, body="Stands on the record of #951 and #1018."), {602, 951, 1018})
        self.assertEqual(bars, set())
        self.assertFalse(other)


class ApplyTests(unittest.TestCase):
    def test_apply_acts_and_posts_once(self):
        board = audit_board()
        hand = FixtureHand()
        plan = reconcile_board(board, NOW)
        lines = apply_plan(plan, hand)
        self.assertEqual(hand.removed, [(R, 1052, "blocked")])
        posted = {number: body for _repo, number, body in hand.comments}
        self.assertEqual(sorted(posted), [941, 1052, 1135])
        self.assertIn("label is removed", posted[1052])
        self.assertIn("spent-link", posted[941])
        self.assertTrue(any("applied:" in ln for ln in lines))

        # The board as the acts leave it: the label gone, the
        # records standing on the faces. A re-run reconciles
        # nothing and re-posts no flag.
        by_number = {i.number: i for i in board}
        by_number[1052].labels = ("priority:medium",)
        for _repo, number, body in hand.comments:
            by_number[number].comments = by_number[number].comments + (body,)
        hand2 = FixtureHand()
        plan2 = reconcile_board(board, NOW + 60)
        lines2 = apply_plan(plan2, hand2)
        self.assertEqual(plan2.reconcile, [])
        self.assertEqual(hand2.removed, [])
        self.assertEqual(hand2.comments, [])
        self.assertTrue(any("already standing" in ln for ln in lines2))

    def test_flag_record_carries_its_marker(self):
        plan = reconcile_board(audit_board(), NOW)
        for flag in plan.flags:
            self.assertIn(f"board-state-flag:{flag.form}:{flag.fingerprint}",
                          flag_record(flag))
