from milestoneskit import *  # noqa: F401,F403
import unittest
from gameright.doc import roadmap_milestones as rm_ms


class PlanTests(unittest.TestCase):
    GROUPS = [("M1", "Core"), ("M2", "Later")]

    def plan(self, board=(), claims=None, issues=None):
        return rm_ms.plan(
            self.GROUPS, "milestone",
            [rm_ms.BoardMilestone(*b) for b in board],
            claims or {}, issues or {},
        )

    def test_expected_title_carries_the_id(self):
        self.assertEqual(rm_ms.expected_title("P4", "The programme"), "P4: The programme")

    def test_agreeing_board_plans_nothing(self):
        p = self.plan(
            board=[(1, "M1: Core", "open"), (2, "M2: Later", "open")],
            claims={11: ("claimed-piece", "M1")},
            issues={11: {"state": "OPEN", "milestone": "M1: Core"}},
        )
        self.assertEqual(p.acts, 0)
        self.assertEqual(p.findings, [])
        self.assertEqual(p.counterparts, {"M1": 1, "M2": 2})

    def test_missing_milestone_is_a_create(self):
        p = self.plan(board=[(1, "M1: Core", "open")])
        self.assertEqual(p.creates, [("M2", "M2: Later")])

    def test_stale_claimant_is_a_rename(self):
        p = self.plan(board=[(7, "M1: Old core", "open"), (2, "M2: Later", "open")])
        self.assertEqual(p.renames, [(7, "M1: Old core", "M1: Core")])
        self.assertEqual(p.creates, [])

    def test_bare_id_is_a_claimant(self):
        p = self.plan(board=[(7, "M1", "open"), (2, "M2: Later", "open")])
        self.assertEqual(p.renames, [(7, "M1", "M1: Core")])

    def test_longer_id_is_not_claimed_by_its_prefix(self):
        p = self.plan(board=[(7, "M11: Other", "open"), (2, "M2: Later", "open")])
        self.assertEqual(p.renames, [])
        self.assertEqual(p.creates, [("M1", "M1: Core")])
        self.assertTrue(any("M11: Other" in f for f in p.findings))

    def test_two_claimants_are_a_finding_not_an_act(self):
        p = self.plan(board=[
            (7, "M1: Old core", "open"), (8, "M1: Older core", "open"),
            (2, "M2: Later", "open"),
        ])
        self.assertEqual(p.renames, [])
        self.assertEqual(p.creates, [])
        self.assertTrue(any("all claim roadmap milestone M1" in f for f in p.findings))

    def test_unnamed_milestone_is_a_finding(self):
        p = self.plan(board=[
            (1, "M1: Core", "open"), (2, "M2: Later", "open"),
            (9, "Random", "open"),
        ])
        self.assertTrue(any("named by no roadmap milestone" in f for f in p.findings))

    def test_open_tied_issue_unassigned_is_an_assign(self):
        p = self.plan(
            board=[(1, "M1: Core", "open"), (2, "M2: Later", "open")],
            claims={11: ("claimed-piece", "M1")},
            issues={11: {"state": "OPEN", "milestone": ""}},
        )
        self.assertEqual(p.assigns, [(11, "M1", "M1: Core")])

    def test_open_tied_issue_on_the_wrong_milestone_is_an_assign(self):
        p = self.plan(
            board=[(1, "M1: Core", "open"), (2, "M2: Later", "open")],
            claims={11: ("claimed-piece", "M1")},
            issues={11: {"state": "OPEN", "milestone": "M2: Later"}},
        )
        self.assertEqual(p.assigns, [(11, "M1", "M1: Core")])

    def test_closed_tied_issue_is_history_not_an_assign(self):
        p = self.plan(
            board=[(1, "M1: Core", "open"), (2, "M2: Later", "open")],
            claims={12: ("done-piece", "M1")},
            issues={12: {"state": "CLOSED", "milestone": ""}},
        )
        self.assertEqual(p.assigns, [])
        self.assertEqual(p.findings, [])

    def test_pen_cited_issue_with_assignment_is_a_finding(self):
        p = self.plan(
            board=[(1, "M1: Core", "open"), (2, "M2: Later", "open")],
            claims={13: ("pen-piece", "")},
            issues={13: {"state": "OPEN", "milestone": "M1: Core"}},
        )
        self.assertEqual(p.assigns, [])
        self.assertTrue(any("holding pen" in f for f in p.findings))

    def test_uncited_issue_with_assignment_is_a_finding(self):
        p = self.plan(
            board=[(1, "M1: Core", "open"), (2, "M2: Later", "open")],
            issues={14: {"state": "OPEN", "milestone": "M1: Core"}},
        )
        self.assertTrue(any("no roadmap item claims it" in f for f in p.findings))

    def test_check_lines_name_the_adoption_as_remedy(self):
        p = self.plan(
            board=[(7, "M1: Old core", "open")],
            claims={11: ("claimed-piece", "M2")},
            issues={11: {"state": "OPEN", "milestone": ""}},
        )
        lines = rm_ms.check_lines(p, "milestone")
        text = "\n".join(lines)
        self.assertIn("has no GitHub milestone", text)
        self.assertIn("does not carry its derived title", text)
        self.assertIn("roadmap milestones` to assign it from the tie", text)
