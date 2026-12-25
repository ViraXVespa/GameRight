from diagnosekit import *  # noqa: F401,F403
import unittest
from unittest import mock
import gameright.core.found as found_mod
from gameright.doc.roadmap import board_read as board_read_mod
from diagnosekit import AHEAD_SOURCE, DERIVED_ONLY_SOURCE, DiagnoseCase, ahead_gh


class DerivedDiagnoseTests(DiagnoseCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", AHEAD_SOURCE)

    def run_board(self, action, **opts):
        opts.setdefault("repo", "Owner/Repo")
        with mock.patch.object(
            found_mod, "_gh", ahead_gh()
        ), mock.patch.object(board_read_mod, "_gh_on_path", lambda: True):
            return self.roadmap(action, **opts)

    def test_the_two_classes_are_named_distinctly(self):
        self.run_board("render")
        found = self.run_board("diagnose")
        # The unmarked twin's divergence still fails the
        # diagnosis, in the board-moved class's own words.
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["divergence"], 1)
        self.assertEqual(found.fields["derived"], 1)
        self.assertEqual(found.fields["problems"], 0)
        joined = "\n".join(found.lines)
        self.assertIn(
            "stored-vs-derived divergence — 1 item(s) store "
            "a status the board has moved past:",
            joined,
        )
        self.assertIn(
            "- item twin-piece: stored 'in-progress' -> "
            "derived 'planned'",
            joined,
        )
        # The stated item stands in its own section,
        # with its evidence printed — and never in the
        # divergence's.
        self.assertIn(
            "stated divergence — 1 item(s) stand ahead "
            "of the board on their stated evidence (standing, "
            "named, not a defect):",
            joined,
        )
        self.assertIn(
            "- item programme-piece: stored 'in-progress' "
            "stands ahead of the board's derived 'planned' "
            "on its stated evidence: two of the three batches "
            "stand landed; the issue closes when the last "
            "batch lands",
            joined,
        )
        self.assertNotIn(
            "- item programme-piece: stored 'in-progress' -> "
            "derived",
            joined,
        )

    def test_a_derived_tree_passes_and_fix_leaves_it(self):
        self.write("design/roadmap.yaml", DERIVED_ONLY_SOURCE)
        self.run_board("render")
        found = self.run_board("diagnose")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["divergence"], 0)
        self.assertEqual(found.fields["derived"], 1)
        joined = "\n".join(found.lines)
        self.assertIn(
            "diagnosis: stated divergence — 1 item(s) "
            "stand ahead of the board on their stated evidence "
            "(standing, named, not a defect)",
            joined,
        )
        self.assertNotIn("the board has moved past", joined)
        # No remedy this command performs is owed for a
        # stated state: --fix applies nothing and the
        # stored status stands.
        fixed = self.run_board("diagnose", fix=True)
        self.assertEqual(fixed.status, "PASS")
        self.assertIn(
            "fix: nothing to apply", "\n".join(fixed.lines)
        )
        self.assertEqual(
            self.stored_status("programme-piece"), "in-progress"
        )


if __name__ == "__main__":
    unittest.main()
