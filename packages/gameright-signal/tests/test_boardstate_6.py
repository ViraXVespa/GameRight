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
from boardstatekit import FixtureHand, HEADED, NOW, issue


class DeclarationsTests(unittest.TestCase):
    """The declarations read (issues #1517, #1564): the
    filing axis reads the two declared records a face can
    carry — a filing's `Dependents:` declaration and an
    audit finding's `Disposition:` record — and flags the
    unwired block and the missing disposition. Both forms
    ride the journal in the #1368 form."""

    def test_the_declared_records_read_in_the_field_grammar(self):
        gap = issue(900, body="A gap.\n\nDependents: #901, #902" + HEADED,
                    blocked_by=())
        self.assertEqual(declared_dependents(gap), (901, 902))
        self.assertIsNone(declared_dependents(
            issue(903, body="No declaration." + HEADED, blocked_by=())))
        self.assertEqual(declared_dependents(
            issue(904, body="Dependents: none" + HEADED, blocked_by=())), ())
        finding = issue(905, labels=("audit",),
                        body="A finding.\n\nDisposition: acted — GR #999's "
                             "landing cured it." + HEADED,
                        blocked_by=())
        self.assertEqual(declared_disposition(finding), "acted")
        self.assertEqual(declared_disposition(
            issue(906, body="Disposition: filed as #907." + HEADED,
                  blocked_by=())), "")
        self.assertIsNone(declared_disposition(
            issue(907, body="No record." + HEADED, blocked_by=())))

    def test_an_unwired_declared_dependent_flags(self):
        board = [
            issue(900, labels=("priority:high",),
                  body="A gap found alongside staged work.\n\n"
                       "Dependents: #901" + HEADED,
                  blocked_by=()),
            issue(901, labels=("priority:low",), blocked_by=()),
        ]
        plan = reconcile_board(board, NOW)
        self.assertEqual([f.form for f in plan.flags],
                         [FLAG_DEPENDENTS_UNWIRED])
        self.assertEqual(plan.flags[0].issue.number, 900)
        self.assertIn("#901", plan.flags[0].detail)
        self.assertEqual([i.number for i in plan.standing], [901])

    def test_a_wired_declared_dependent_stands(self):
        board = [
            issue(900, labels=("priority:high",),
                  body="A gap.\n\nDependents: #901" + HEADED,
                  blocked_by=()),
            issue(901, labels=("blocked",),
                  blocked_by=(BlockerRef(900, "open"),)),
        ]
        plan = reconcile_board(board, NOW)
        self.assertEqual(plan.flags, [])
        self.assertEqual(sorted(i.number for i in plan.standing), [900, 901])

    def test_a_dependent_not_open_in_the_read_is_not_judged(self):
        board = [issue(900, labels=("priority:high",),
                       body="A gap.\n\nDependents: #901" + HEADED,
                       blocked_by=())]
        plan = reconcile_board(board, NOW)
        self.assertEqual(plan.flags, [])
        self.assertEqual([i.number for i in plan.standing], [900])

    def test_a_dependent_whose_links_were_not_read_is_skipped(self):
        board = [
            issue(900, labels=("priority:high",),
                  body="A gap.\n\nDependents: #901" + HEADED,
                  blocked_by=()),
            issue(901, labels=("priority:low",), blocked_by=None),
        ]
        plan = reconcile_board(board, NOW)
        self.assertEqual(plan.flags, [])

    def test_only_the_unwired_declared_dependents_flag(self):
        board = [
            issue(900, labels=("priority:high",),
                  body="A gap.\n\nDependents: #901, #902" + HEADED,
                  blocked_by=()),
            issue(901, labels=("blocked",),
                  blocked_by=(BlockerRef(900, "open"),)),
            issue(902, labels=("priority:low",), blocked_by=()),
        ]
        plan = reconcile_board(board, NOW)
        self.assertEqual([f.form for f in plan.flags],
                         [FLAG_DEPENDENTS_UNWIRED])
        self.assertIn("#902", plan.flags[0].detail)
        self.assertNotIn("#901", plan.flags[0].detail)

    def test_a_finding_with_no_disposition_flags_past_grace(self):
        board = [issue(910, labels=("audit", "priority:medium"),
                       body="## The finding\n\nA drift stands." + HEADED,
                       blocked_by=())]
        plan = reconcile_board(board, NOW)
        self.assertEqual([f.form for f in plan.flags],
                         [FLAG_FINDING_NO_DISPOSITION])
        self.assertIn("filed is not a disposition", plan.flags[0].detail)
        self.assertEqual(plan.standing, [])

    def test_a_finding_inside_grace_is_in_flight(self):
        board = [issue(911, labels=("audit",),
                       body="## The finding\n\nJust filed." + HEADED,
                       created_at=NOW - 3600.0, blocked_by=())]
        plan = reconcile_board(board, NOW)
        self.assertEqual(plan.flags, [])
        self.assertEqual([i.number for i in plan.standing], [911])

    def test_a_dispositioned_finding_stands_in_each_kind(self):
        for kind in ("acted", "deferred", "dead"):
            board = [issue(912, labels=("audit",),
                           body=(f"## The finding\n\nA drift.\n\n"
                                 f"Disposition: {kind} — its ground stated."
                                 + HEADED),
                           blocked_by=())]
            plan = reconcile_board(board, NOW)
            self.assertEqual(plan.flags, [], kind)
            self.assertEqual([i.number for i in plan.standing], [912], kind)

    def test_an_unkinded_disposition_flags_and_differs(self):
        absent = reconcile_board(
            [issue(913, labels=("audit",), body="## The finding\n\nA drift."
                   + HEADED, blocked_by=())], NOW)
        unkinded = reconcile_board(
            [issue(913, labels=("audit",),
                   body=("## The finding\n\nA drift.\n\n"
                         "Disposition: filed as #914, routing complete."
                         + HEADED),
                   blocked_by=())], NOW)
        self.assertEqual([f.form for f in unkinded.flags],
                         [FLAG_FINDING_NO_DISPOSITION])
        self.assertIn("names none of the disposition kinds",
                      unkinded.flags[0].detail)
        # The failure's shape is the fingerprint's basis.
        self.assertNotEqual(absent.flags[0].fingerprint,
                            unkinded.flags[0].fingerprint)

    def test_a_disposition_is_judged_only_on_audit_findings(self):
        board = [issue(915, labels=("priority:low",),
                       body="Ordinary work, no disposition owed." + HEADED,
                       blocked_by=())]
        plan = reconcile_board(board, NOW)
        self.assertEqual(plan.flags, [])
        self.assertEqual([i.number for i in plan.standing], [915])

    def test_the_declarations_forms_post_on_their_faces(self):
        board = [
            issue(920, labels=("audit",),
                  body="## The finding\n\nA drift.\n\nDependents: #921"
                       + HEADED,
                  blocked_by=()),
            issue(921, labels=("priority:low",), blocked_by=()),
        ]
        hand = FixtureHand()
        plan = reconcile_board(board, NOW)
        self.assertEqual(sorted(f.form for f in plan.flags),
                         [FLAG_DEPENDENTS_UNWIRED,
                          FLAG_FINDING_NO_DISPOSITION])
        lines = apply_plan(plan, hand)
        # Both declarations flags post on the face (GR #2212):
        # no journal carries them anywhere.
        self.assertEqual(len(hand.comments), 2)
        self.assertFalse(any("carried" in ln for ln in lines))


if __name__ == "__main__":
    unittest.main()
