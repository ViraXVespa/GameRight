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
from boardstatekit import FixtureHand, HEADED, NOW, issue


class AcceptanceBirthCheckTests(unittest.TestCase):
    """The filing axis — the Acceptance birth check (issue
    #1413): a filing past the grace window whose body
    carries no `## Acceptance` head, or an empty one, draws
    `filing-no-acceptance`; the head standing clears it;
    the flag rides the journal in the #1368 form and posts
    nowhere."""

    def test_a_filing_with_no_head_flags_past_grace(self):
        board = [issue(800, labels=("priority:low",), blocked_by=(),
                       body="## The ask\n\nA filing with no done-when.")]
        plan = reconcile_board(board, NOW)
        self.assertEqual([f.form for f in plan.flags],
                         [FLAG_FILING_NO_ACCEPTANCE])
        self.assertIn("no `## Acceptance` head", plan.flags[0].detail)
        self.assertEqual(plan.standing, [])

    def test_a_filing_inside_grace_is_in_flight_not_unfinished(self):
        board = [issue(801, labels=("priority:low",), blocked_by=(),
                       created_at=NOW - 3600.0,
                       body="## The ask\n\nFiled an hour ago, head to come.")]
        plan = reconcile_board(board, NOW)
        self.assertEqual(plan.flags, [])
        self.assertEqual([i.number for i in plan.standing], [801])

    def test_an_empty_head_flags_and_differs_from_an_absent_one(self):
        absent = reconcile_board(
            [issue(802, labels=("priority:low",), blocked_by=(),
                   body="## The ask\n\nNo head at all.")], NOW)
        empty = reconcile_board(
            [issue(802, labels=("priority:low",), blocked_by=(),
                   body=("## The ask\n\nStated.\n\n## Acceptance\n\n"
                         "## Provenance\n\nFiled by the desk."))], NOW)
        self.assertEqual([f.form for f in empty.flags],
                         [FLAG_FILING_NO_ACCEPTANCE])
        self.assertIn("stands in its body but carries no statement",
                      empty.flags[0].detail)
        # The failure's shape is the fingerprint's basis: an
        # absent head and an empty one are different states.
        self.assertNotEqual(absent.flags[0].fingerprint,
                            empty.flags[0].fingerprint)

    def test_the_head_reading_itself(self):
        self.assertIsNone(acceptance_head("## The ask\n\nNo head."))
        self.assertEqual(acceptance_head("## Acceptance\n\n"), "")
        self.assertEqual(
            acceptance_head("## Acceptance\n\nDone when the read "
                            "stands.\n\n## Next\n\nMore."),
            "Done when the read stands.")
        # A sub-heading is part of the head's own section.
        self.assertEqual(
            acceptance_head("## Acceptance\n\n### The bar\n\n"
                            "0.5s, read back."),
            "### The bar\n\n0.5s, read back.")

    def test_the_head_standing_clears_the_flag(self):
        board = [issue(803, labels=("priority:low",), blocked_by=(),
                       body="## The ask\n\nNo head yet.")]
        first = reconcile_board(board, NOW)
        self.assertEqual([f.form for f in first.flags],
                         [FLAG_FILING_NO_ACCEPTANCE])
        board[0].body += HEADED
        cured = reconcile_board(board, NOW + 60)
        self.assertEqual(cured.flags, [])
        self.assertEqual([i.number for i in cured.standing], [803])

    def test_a_head_in_a_comment_is_not_the_filing_standing_whole(self):
        # The head is read in the body alone: the filing act
        # is the body's act, and a comment-supplied head is a
        # cure recorded, not the filing itself.
        board = [issue(804, labels=("priority:low",), blocked_by=(),
                       body="## The ask\n\nNo head in the body.",
                       comments=("## Acceptance\n\nSupplied later.",))]
        plan = reconcile_board(board, NOW)
        self.assertEqual([f.form for f in plan.flags],
                         [FLAG_FILING_NO_ACCEPTANCE])

    def test_the_flag_stands_beside_a_label_link_flag(self):
        board = [issue(805, labels=("blocked",), blocked_by=(),
                       body="## The ask\n\nBlocked, unnamed, headless.")]
        plan = reconcile_board(board, NOW)
        self.assertEqual([f.form for f in plan.flags],
                         [FLAG_BLOCKED_UNNAMED, FLAG_FILING_NO_ACCEPTANCE])

    def test_the_reconcile_set_is_exempt_this_run(self):
        # The #1052 form with no head: the run's business is
        # the discharge; the filing axis judges on the next
        # read, once the label stands removed.
        board = [issue(806, labels=("blocked",), body="No head here.",
                       blocked_by=(BlockerRef(805, "closed"),))]
        first = reconcile_board(board, NOW)
        self.assertEqual([a.issue.number for a in first.reconcile], [806])
        self.assertEqual(first.flags, [])
        board[0].labels = ()
        second = reconcile_board(board, NOW + 60)
        self.assertEqual([f.form for f in second.flags],
                         [FLAG_FILING_NO_ACCEPTANCE])

    def test_the_flag_is_journal_carried_and_posts_nowhere(self):
        board = [issue(807, labels=("priority:low",), blocked_by=(),
                       body="## The ask\n\nNo head.")]
        hand = FixtureHand()
        plan = reconcile_board(board, NOW)
        lines = apply_plan(plan, hand)
        # The specimen face's comment count is unchanged:
        # the journal carries the flag, in the #1368 form.
        self.assertEqual(hand.comments, [])
        self.assertEqual(
            sum("carried by the journal" in ln for ln in lines), 1)
        self.assertTrue(any(FLAG_FILING_NO_ACCEPTANCE in ln for ln in lines))

    def test_a_run_that_journals_nothing_posts_the_filing_flag(self):
        board = [issue(808, labels=("priority:low",), blocked_by=(),
                       body="## The ask\n\nNo head.")]
        hand = FixtureHand()
        plan = reconcile_board(board, NOW)
        apply_plan(plan, hand, journal_forms=frozenset())
        self.assertEqual(len(hand.comments), 1)
        self.assertIn(FLAG_FILING_NO_ACCEPTANCE, hand.comments[0][2])
