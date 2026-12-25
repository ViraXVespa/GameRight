from milestoneskit import *  # noqa: F401,F403
import unittest
from milestoneskit import FakeBoard, MilestonesCase, board_issue


class AdoptionTests(MilestonesCase):
    def test_dry_run_plans_and_writes_nothing(self):
        board = FakeBoard(
            issues={
                11: board_issue("OPEN", ["milestone:M1"], "Claimed"),
                12: board_issue("CLOSED", ["milestone:M1"], "Done"),
                13: board_issue("OPEN", [], "Pen"),
            },
        )
        found = self.run_action(board, dry_run=True)
        self.assertEqual(found.status, "PASS")
        text = "\n".join(found.lines)
        self.assertIn("create milestone 'M1: Core'", text)
        self.assertIn("create milestone 'M2: Later'", text)
        self.assertIn("assign issue #11 to milestone 'M1: Core'", text)
        self.assertEqual(board.writes, [])
        self.assertEqual(board.milestones, [])

    def test_apply_creates_and_assigns_then_reads_back(self):
        board = FakeBoard(
            issues={
                11: board_issue("OPEN", ["milestone:M1"], "Claimed"),
                12: board_issue("CLOSED", ["milestone:M1"], "Done"),
                13: board_issue("OPEN", [], "Pen"),
            },
        )
        found = self.run_action(board)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["created"], 2)
        self.assertEqual(found.fields["assigned"], 1)
        self.assertEqual(
            {m["title"] for m in board.milestones},
            {"M1: Core", "M2: Later"},
        )
        self.assertEqual(board.issues[11]["milestone"], "M1: Core")
        # The closed issue is history: no assignment act touched it.
        self.assertIsNone(board.issues[12]["milestone"])

    def test_second_run_is_idempotent(self):
        board = self.clean_board()
        board.issues[11]["milestone"] = "M1: Core"
        found = self.run_action(board)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["changed"], 0)
        self.assertEqual(board.writes, [])
        self.assertIn("already stands as the roadmap derives it",
                      "\n".join(found.lines))

    def test_apply_renames_a_stale_claimant(self):
        board = FakeBoard(
            issues={
                11: board_issue("OPEN", ["milestone:M1"], "Claimed"),
                12: board_issue("CLOSED", ["milestone:M1"], "Done"),
                13: board_issue("OPEN", [], "Pen"),
            },
            milestones=[
                {"number": 7, "title": "M1: Old core", "state": "open"},
                {"number": 2, "title": "M2: Later", "state": "open"},
            ],
        )
        found = self.run_action(board)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["renamed"], 1)
        self.assertEqual(found.fields["created"], 0)
        titles = {m["number"]: m["title"] for m in board.milestones}
        self.assertEqual(titles[7], "M1: Core")
        self.assertEqual(board.issues[11]["milestone"], "M1: Core")

    def test_unmatched_milestone_is_a_finding_not_an_act(self):
        board = self.clean_board()
        board.milestones.append(
            {"number": 9, "title": "Random", "state": "open"}
        )
        board.issues[11]["milestone"] = "M1: Core"
        board.issues[13]["milestone"] = "Random"
        found = self.run_action(board)
        self.assertEqual(found.status, "PASS", found.lines)
        text = "\n".join(found.lines)
        self.assertIn("named by no roadmap milestone", text)
        self.assertIn("holding pen", text)
        # Neither finding was resolved by an act.
        self.assertEqual(board.issues[13]["milestone"], "Random")
        self.assertIn(
            {"number": 9, "title": "Random", "state": "open"},
            board.milestones,
        )

    def test_milestone_read_failure_is_info_and_writes_nothing(self):
        board = FakeBoard(
            issues={11: board_issue("OPEN", ["milestone:M1"], "Claimed")},
            fail_milestone_read=True,
        )
        found = self.run_action(board)
        self.assertEqual(found.status, "INFO")
        self.assertIn("nothing was written", "\n".join(found.lines))
        self.assertEqual(board.writes, [])


class DriftAxisTests(MilestonesCase):
    def test_issues_read_names_milestone_drift(self):
        board = FakeBoard(
            issues={
                11: board_issue("OPEN", ["milestone:M1"], "Claimed"),
                12: board_issue("CLOSED", ["milestone:M1"], "Done"),
                13: board_issue("OPEN", [], "Pen"),
            },
        )
        found = self.run_action(board, action="issues")
        self.assertEqual(found.status, "FAIL")
        text = "\n".join(found.lines)
        self.assertIn("roadmap milestone M1 has no GitHub milestone", text)
        self.assertIn("to assign it from the tie", text)

    def test_issues_read_degrades_when_milestones_unreadable(self):
        board = FakeBoard(
            issues={
                11: board_issue(
                    "OPEN", ["milestone:M1"], "Claimed",
                    milestone="M1: Core",
                ),
                12: board_issue("CLOSED", ["milestone:M1"], "Done"),
                13: board_issue("OPEN", [], "Pen"),
            },
            fail_milestone_read=True,
        )
        found = self.run_action(board, action="issues")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn(
            "the milestone field's agreement is not covered",
            "\n".join(found.lines),
        )


if __name__ == "__main__":
    unittest.main()
