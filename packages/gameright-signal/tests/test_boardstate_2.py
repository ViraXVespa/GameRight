from __future__ import annotations
from boardstatekit import *  # noqa: F401,F403
import unittest
from gameright.signal.boardstate import (  # noqa: E402
    FLAG_BLOCKED_UNNAMED, FLAG_DEPENDENTS_UNWIRED, FLAG_FILING_NO_ACCEPTANCE,
    FLAG_FINDING_NO_DISPOSITION, FLAG_GROUPING_NO_DOOR,
    FLAG_GROUPING_NO_MILESTONE, FLAG_GROUPING_UNDECLARED_DOOR,
    FLAG_SPENT_LINK, FLAG_UNTRIAGED_FILING, FILING_FLAG_FORMS,
    GROUPING_FLAG_FORMS, BlockerRef, BoardIssue,
    DoorReading, acceptance_head, apply_plan, declared_dependents,
    declared_disposition, flag_key, flag_record, named_bars, read_board,
    reconcile_board,
)
from gameright.signal.sources import CommentRecord, FixtureGitHub, IssueRecord  # noqa: E402
from boardstatekit import DAY, FixtureHand, NOW, R, door_reading, issue


class FlagPostingTests(unittest.TestCase):
    """Every flag posts (GR #2212): the apply act carries no
    journal — the grouping and filing forms post on their
    faces like every form, and a posted flag's standing
    record is what a re-run reads to stand down."""

    def family_board(self):
        # An umbrella and its member, both bare of milestone,
        # both carrying a label/link flag beside the grouping
        # flag — the axes part cleanly on the same faces.
        return [
            issue(970, labels=("blocked",), blocked_by=(), parent=()),
            issue(971, labels=("blocked", "priority:low"),
                  blocked_by=(), parent=(970,)),
        ]

    def test_the_grouping_forms_are_the_axis_set(self):
        self.assertEqual(GROUPING_FLAG_FORMS, {
            FLAG_GROUPING_NO_MILESTONE, FLAG_GROUPING_NO_DOOR,
            FLAG_GROUPING_UNDECLARED_DOOR})

    def test_the_filing_forms_are_the_axis_set(self):
        self.assertEqual(FILING_FLAG_FORMS, {
            FLAG_FILING_NO_ACCEPTANCE, FLAG_DEPENDENTS_UNWIRED,
            FLAG_FINDING_NO_DISPOSITION})
        self.assertNotIn(FLAG_BLOCKED_UNNAMED, FILING_FLAG_FORMS)
        self.assertNotIn(FLAG_BLOCKED_UNNAMED, GROUPING_FLAG_FORMS)

    def test_grouping_flags_post_like_every_flag(self):
        hand = FixtureHand()
        plan = reconcile_board(self.family_board(), NOW)
        lines = apply_plan(plan, hand)
        # All four flags post — the two blocked-unnamed and
        # the two grouping flags alike; nothing is carried.
        self.assertEqual(len(hand.comments), 4)
        self.assertTrue(any("grouping-no-milestone" in body
                            for _r, _n, body in hand.comments))
        self.assertFalse(any("carried" in ln for ln in lines))

    def test_a_posted_flag_stands_and_a_rerun_posts_nothing(self):
        board = self.family_board()
        plan = reconcile_board(board, NOW)
        hand = FixtureHand()
        apply_plan(plan, hand)
        self.assertEqual(len(hand.comments), 4)
        # The board as the act leaves it: every posted record
        # standing on its face. A re-run reads the standing
        # records and posts nothing again.
        by_number = {i.number: i for i in board}
        for _repo, number, body in hand.comments:
            by_number[number].comments = by_number[number].comments + (body,)
        hand2 = FixtureHand()
        plan2 = reconcile_board(board, NOW + 60)
        apply_plan(plan2, hand2)
        self.assertEqual(hand2.comments, [])


class ReadBoardTests(unittest.TestCase):
    def test_assembly_from_a_fixture_source(self):
        gh = FixtureGitHub(now=NOW)
        gh.add_issue(IssueRecord(repo=R, number=700, title="open", state="open",
                                 labels=("blocked",), body="A face.",
                                 created_at=NOW - DAY))
        gh.add_issue(IssueRecord(repo=R, number=701, title="closed", state="closed"))
        gh.add_comment(R, 700, "desk", "A comment on the face.")
        links = {(R, 700): (BlockerRef(699, "closed"),)}
        board = read_board(gh, lambda repo, n: links.get((repo, n)), [R])
        self.assertEqual([i.number for i in board], [700])
        self.assertEqual(board[0].comments, ("A comment on the face.",))
        self.assertEqual(board[0].blocked_by, (BlockerRef(699, "closed"),))
        plan = reconcile_board(board, NOW)
        self.assertEqual([a.issue.number for a in plan.reconcile], [700])

    def test_assembly_carries_the_grouping_facts(self):
        gh = FixtureGitHub(now=NOW)
        gh.add_issue(IssueRecord(repo=R, number=710, title="member", state="open",
                                 labels=("task:page",), created_at=NOW - DAY,
                                 milestone="M6"))
        gh.add_issue(IssueRecord(repo=R, number=711, title="lone", state="open",
                                 created_at=NOW - DAY))
        parents = {(R, 710): (709,), (R, 711): ()}
        board = read_board(gh, lambda repo, n: (), [R],
                           parent_of=lambda repo, n: parents.get((repo, n)))
        by_number = {i.number: i for i in board}
        self.assertEqual(by_number[710].milestone, "M6")
        self.assertEqual(by_number[710].parent, (709,))
        self.assertEqual(by_number[711].parent, ())
        # Without a parent read, parentage stands unread.
        board2 = read_board(gh, lambda repo, n: (), [R])
        self.assertTrue(all(i.parent is None for i in board2))

    def test_assembly_carries_the_door_facts(self):
        gh = FixtureGitHub(now=NOW)
        gh.add_issue(IssueRecord(repo=R, number=720, title="member", state="open",
                                 created_at=NOW - DAY, milestone="M6",
                                 body="Row: none — door:page"))
        gh.add_issue(IssueRecord(repo=R, number=721, title="lone", state="open",
                                 created_at=NOW - DAY))
        readings = {(R, 720): door_reading(record=("none", "door:page"),
                                           door="page")}
        board = read_board(gh, lambda repo, n: (), [R],
                           door_of=lambda repo, rec: readings.get((repo, rec.number)))
        by_number = {i.number: i for i in board}
        self.assertEqual(by_number[720].door_read.door, "page")
        # A door read the callable does not make stands
        # unread for that issue — never a guessed empty.
        self.assertIsNone(by_number[721].door_read)
        # Without a door read at all, every door fact stands
        # unread and the door axis judges nowhere.
        board2 = read_board(gh, lambda repo, n: (), [R])
        self.assertTrue(all(i.door_read is None for i in board2))
