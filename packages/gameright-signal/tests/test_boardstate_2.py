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
from gameright.signal.sources import CommentRecord, FixtureGitHub, IssueRecord  # noqa: E402
from boardstatekit import DAY, FixtureHand, NOW, R, door_reading, issue


class JournalCarryTests(unittest.TestCase):
    """The grouping axis's flags are journal-carried (issue
    #1368): the apply act posts them nowhere — the journal
    episode is their standing state. The named human
    exception posts once and stands; a run that journals
    nothing states so, and the faces carry them as before."""

    def family_board(self):
        # An umbrella and its member, both bare of milestone,
        # both carrying a label/link flag beside the grouping
        # flag — the axes part cleanly on the same faces.
        return [
            issue(970, labels=("blocked",), blocked_by=(), parent=()),
            issue(971, labels=("blocked", "priority:low"),
                  blocked_by=(), parent=(970,)),
        ]

    def test_the_grouping_forms_are_the_carried_set(self):
        self.assertEqual(GROUPING_FLAG_FORMS, {
            FLAG_GROUPING_NO_MILESTONE, FLAG_GROUPING_NO_DOOR,
            FLAG_GROUPING_UNDECLARED_DOOR})

    def test_the_journal_set_carries_the_grouping_and_filing_forms(self):
        # Issue #1413: the filing form rides the #1368
        # carriage beside the grouping forms; the label/link
        # forms stand outside it — their posts stand. The
        # declarations forms (issues #1517, #1564) ride the
        # same carriage on the filing axis.
        self.assertEqual(FILING_FLAG_FORMS, {
            FLAG_FILING_NO_ACCEPTANCE, FLAG_DEPENDENTS_UNWIRED,
            FLAG_FINDING_NO_DISPOSITION})
        self.assertEqual(JOURNAL_FLAG_FORMS,
                         GROUPING_FLAG_FORMS | FILING_FLAG_FORMS)
        self.assertNotIn(FLAG_BLOCKED_UNNAMED, JOURNAL_FLAG_FORMS)

    def test_grouping_flags_are_carried_not_posted(self):
        hand = FixtureHand()
        plan = reconcile_board(self.family_board(), NOW)
        lines = apply_plan(plan, hand)
        # The two blocked-unnamed flags post; neither grouping
        # flag does — the journal carries those.
        self.assertEqual(len(hand.comments), 2)
        self.assertTrue(all("blocked-unnamed" in body
                            for _r, _n, body in hand.comments))
        self.assertEqual(
            sum("carried by the journal" in ln for ln in lines), 2)

    def test_a_run_that_journals_nothing_posts_grouping_flags(self):
        hand = FixtureHand()
        plan = reconcile_board(self.family_board(), NOW)
        apply_plan(plan, hand, journal_forms=frozenset())
        self.assertEqual(len(hand.comments), 4)
        self.assertTrue(any("grouping-no-milestone" in body
                            for _r, _n, body in hand.comments))

    def test_the_human_exception_posts_once_and_stands(self):
        board = self.family_board()
        plan = reconcile_board(board, NOW)
        member_flag = next(f for f in plan.flags
                           if f.issue.number == 971
                           and f.form == FLAG_GROUPING_NO_MILESTONE)
        key = flag_key(member_flag)
        hand = FixtureHand()
        lines = apply_plan(plan, hand, face_exceptions=frozenset({key}))
        posted = [n for _r, n, body in hand.comments
                  if "grouping-no-milestone" in body]
        self.assertEqual(posted, [971])
        self.assertTrue(any("human exception" in ln for ln in lines))
        # The board as the act leaves it: every posted record
        # standing on its face. A re-run naming the same
        # exception posts nothing again — the exception stood
        # once, and the journal episode carries the rest.
        by_number = {i.number: i for i in board}
        for _repo, number, body in hand.comments:
            by_number[number].comments = by_number[number].comments + (body,)
        hand2 = FixtureHand()
        plan2 = reconcile_board(board, NOW + 60)
        apply_plan(plan2, hand2, face_exceptions=frozenset({key}))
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
