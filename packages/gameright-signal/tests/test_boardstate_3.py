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
from boardstatekit import NOW, door_reading, issue
from test_boardstate_4 import Grouping_part2


class GroupingTests(unittest.TestCase, Grouping_part2):
    """The grouping axis (issue #1181), narrowed (issue
    #1230): family standing is parentage alone, and the
    grouping rule's second half is judged against the
    board's carried map — the signal family's occasion in
    miniature, and the map forms that bound the judgment."""

    def forms(self, board):
        plan = reconcile_board(board, NOW)
        return {f.issue.number: f.form for f in plan.flags}, plan

    def test_family_member_and_its_umbrella_without_milestone_flag(self):
        board = [
            issue(900, labels=("priority:high",), parent=()),
            issue(901, labels=("priority:low",), parent=(900,)),
        ]
        flags, plan = self.forms(board)
        self.assertEqual(flags, {900: FLAG_GROUPING_NO_MILESTONE,
                                 901: FLAG_GROUPING_NO_MILESTONE})
        self.assertEqual(plan.standing, [])

    def test_a_label_alone_is_no_longer_family_evidence(self):
        # The retired vocabulary: a `task:` label (and
        # DepthDriver's `row:` form) once made an issue stand
        # in a family on its own. Under the narrowing it is
        # evidence of nothing — no parentage, no flag.
        board = [
            issue(902, labels=("task:page",), parent=()),
            issue(903, repo="ViraXVespa/DepthDriver",
                  labels=("row:mesh",), parent=()),
        ]
        flags, plan = self.forms(board)
        self.assertEqual(flags, {})
        self.assertEqual(sorted(i.number for i in plan.standing), [902, 903])

    def test_the_retired_task_form_judges_nothing(self):
        # The #1181 specimen under the retired form: a member
        # carrying its milestone but no grouping label, where
        # a sibling carries one. grouping-no-task is retired;
        # with no door read standing, nothing judges here.
        board = [
            issue(910, labels=("priority:high",), milestone="M6", parent=()),
            issue(911, labels=("task:page",), milestone="M6", parent=(910,)),
            issue(912, labels=("priority:low",), milestone="M6", parent=(910,)),
        ]
        flags, plan = self.forms(board)
        self.assertEqual(flags, {})
        self.assertEqual(sorted(i.number for i in plan.standing), [910, 911, 912])

    def test_a_family_carrying_no_grouping_anywhere_is_not_imposed_on(self):
        board = [
            issue(920, labels=("priority:low",), milestone="M7", parent=()),
            issue(921, labels=("priority:medium",), milestone="M7", parent=()),
        ]
        flags, plan = self.forms(board)
        self.assertEqual(flags, {})
        self.assertEqual(sorted(i.number for i in plan.standing), [920, 921])

    def test_the_grace_window_covers_an_in_flight_filing(self):
        board = [
            issue(930, labels=("priority:high",), created_at=NOW - 3600.0, parent=()),
            issue(931, labels=("priority:low",), created_at=NOW - 3600.0, parent=(930,)),
        ]
        flags, _plan = self.forms(board)
        self.assertEqual(flags, {})

    def test_a_closed_umbrella_lends_no_membership(self):
        board = [
            # #940 stands closed — it is not in the read.
            issue(941, labels=("priority:low",), milestone="M8", parent=(940,)),
            issue(942, labels=("priority:low",), parent=(940,)),
        ]
        flags, plan = self.forms(board)
        # Both are judged on their own records alone: no
        # parent stands open, so no family stands, and a
        # milestone-carrying record with no door read draws
        # no door judgment.
        self.assertEqual(flags, {})
        self.assertEqual(sorted(i.number for i in plan.standing), [941, 942])

    def test_an_unread_parent_claims_no_parentage(self):
        board = [
            issue(960, labels=("priority:low",), parent=None),
            issue(961, labels=("priority:low",), parent=None),
        ]
        flags, plan = self.forms(board)
        # Neither record shows a family — no flag on a guess.
        self.assertEqual(flags, {})
        self.assertEqual(sorted(i.number for i in plan.standing), [960, 961])

    def test_a_grouping_flag_stands_beside_a_blocked_flag(self):
        board = [
            issue(970, labels=("blocked",), blocked_by=(), parent=()),
            issue(971, labels=("blocked", "priority:low"),
                  blocked_by=(), parent=(970,)),
        ]
        plan = reconcile_board(board, NOW)
        by_issue: dict[int, list[str]] = {}
        for f in plan.flags:
            by_issue.setdefault(f.issue.number, []).append(f.form)
        # Each axis its own episode: the blocked member
        # carries its label/link flag and its grouping flag
        # beside it.
        self.assertEqual(sorted(by_issue[971]),
                         [FLAG_BLOCKED_UNNAMED, FLAG_GROUPING_NO_MILESTONE])
        self.assertEqual(sorted(by_issue[970]),
                         [FLAG_BLOCKED_UNNAMED, FLAG_GROUPING_NO_MILESTONE])

    def test_the_cure_clears_and_the_fingerprint_follows_the_state(self):
        board = [
            issue(980, labels=("priority:high",), parent=()),
            issue(981, labels=("priority:low",), parent=(980,)),
        ]
        first = reconcile_board(board, NOW)
        member = [f for f in first.flags if f.issue.number == 981]
        self.assertEqual([f.form for f in member], [FLAG_GROUPING_NO_MILESTONE])
        board[1].milestone = "M6"
        cured = reconcile_board(board, NOW + 60)
        self.assertEqual([f for f in cured.flags if f.issue.number == 981], [])
        # A changed grouping state under the same form is a
        # new fingerprint: the face's standing flag does not
        # suppress the new state's flag. The door read is
        # part of the grouping state now.
        board[1].milestone = ""
        board[1].door_read = door_reading(record=("none", "door:page"), door="page")
        recurred = reconcile_board(board, NOW + 120)
        member = [f for f in recurred.flags if f.issue.number == 981]
        self.assertEqual([f.form for f in member], [FLAG_GROUPING_NO_MILESTONE])
        self.assertNotEqual(member[0].fingerprint,
                            [f for f in first.flags
                             if f.issue.number == 981][0].fingerprint)

    # -- The door forms (issue #1230) --

    def test_a_recordless_member_of_a_door_carrying_family_flags_no_door(self):
        board = [
            issue(900, labels=("priority:high",), milestone="M6", parent=()),
            issue(901, labels=("priority:low",), milestone="M6", parent=(900,),
                  door_read=door_reading(record=("none", "door:page"), door="page")),
            issue(902, labels=("priority:low",), milestone="M6", parent=(900,),
                  door_read=door_reading()),
        ]
        flags, plan = self.forms(board)
        self.assertEqual(flags, {902: FLAG_GROUPING_NO_DOOR})
        self.assertEqual(sorted(i.number for i in plan.standing), [900, 901])

    def test_no_door_is_not_imposed_where_no_member_resolves_one(self):
        board = [
            issue(900, labels=("priority:high",), milestone="M6", parent=()),
            issue(901, labels=("priority:low",), milestone="M6", parent=(900,),
                  door_read=door_reading()),
            issue(902, labels=("priority:low",), milestone="M6", parent=(900,),
                  door_read=door_reading()),
        ]
        flags, plan = self.forms(board)
        self.assertEqual(flags, {})
        self.assertEqual(sorted(i.number for i in plan.standing), [900, 901, 902])

    def test_the_umbrella_stands_exempt_from_no_door(self):
        board = [
            issue(900, labels=("priority:high",), milestone="M6", parent=(),
                  door_read=door_reading()),
            issue(901, labels=("priority:low",), milestone="M6", parent=(900,),
                  door_read=door_reading(record=("row", "signal-state"),
                                         door="page")),
        ]
        flags, _plan = self.forms(board)
        self.assertEqual(flags, {})
