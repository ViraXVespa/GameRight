from __future__ import annotations
from readonlykit import *  # noqa: F401,F403
import unittest
from pathlib import Path
from gameright.core import cli, mcp, readonly, scenarioprofile
from readonlykit import requires_full_surface, run_cli, write_notes


class WitnessTests(unittest.TestCase):
    """The face's witnesses, on specimen trees through the CLI."""

    def setUp(self) -> None:
        import tempfile

        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "design").mkdir()
        write_notes(
            self.root, scenarioprofile.Posture("github", True)
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_read_runs_untouched(self) -> None:
        code, out = run_cli(self.root, "doc", "changelog", "check")
        self.assertEqual(code, 0, out)
        self.assertIn("RESULT PASS", out)
        self.assertNotIn("read-only posture is on", out)
        self.assertNotIn("stands down", out)

    def test_read_form_runs_and_says_so(self) -> None:
        # setup ci is core's own: its read form is the drift
        # check, so a lay-down call under the posture runs the
        # check, says so, and writes no workflow.
        code, out = run_cli(self.root, "setup", "ci")
        self.assertIn("takes its read form (the drift check)", out)
        self.assertFalse((self.root / ".github").exists())

    @requires_full_surface
    def test_read_form_dry_run_witness(self) -> None:
        target = self.root / "blanks.md"
        target.write_text("a\n\n\nb\n", encoding="utf-8")
        code, out = run_cli(
            self.root, "lint", "blanks", "--path", "blanks.md"
        )
        self.assertEqual(code, 0, out)
        self.assertIn("takes its read form (a dry run)", out)
        self.assertIn("dry_run=True", out)
        self.assertEqual(target.read_text(encoding="utf-8"), "a\n\n\nb\n")

    def test_stand_down_names_the_posture(self) -> None:
        code, out = run_cli(
            self.root,
            "status",
            "record-append",
            "--file",
            "record.md",
            "--title",
            "T",
            "--entry",
            "x",
        )
        self.assertEqual(code, 0, out)
        self.assertIn("stands down", out)
        self.assertIn("read_only: true", out)
        self.assertIn("stood_down=True", out)
        self.assertFalse((self.root / "record.md").exists())

    def test_handler_wired_surface_keeps_its_own_words(self) -> None:
        # The packet is wired in its handler (issue #944): its
        # own dry-run words stand, and the gate's read-form
        # line never appears — the gate defers.
        (self.root / "design" / "status.yaml").write_text(
            "requesters:\n  me:\n    read: checkout\n"
            "repos:\n  - acme/widgets\n"
            "checkouts:\n  acme/widgets: .\n",
            encoding="utf-8",
        )
        _code, out = run_cli(
            self.root, "status", "packet", "--requester", "me"
        )
        self.assertIn("this packet run is a dry run", out)
        self.assertNotIn("takes its read form", out)

    @requires_full_surface
    def test_roadmap_diagnose_fix_stands_down(self) -> None:
        # The roadmap's wiring stands in its handler: diagnose
        # is its read form, but the --fix form applies its
        # remedies, so under the posture it stands down by
        # name in the handler's own dispatch.
        code, out = run_cli(
            self.root, "doc", "roadmap", "diagnose", "--fix"
        )
        self.assertEqual(code, 0, out)
        self.assertIn("The roadmap diagnose action stands down", out)
        self.assertIn("stood_down=True", out)

    def test_acting_tree_unaffected(self) -> None:
        write_notes(
            self.root, scenarioprofile.Posture("github", False)
        )
        code, out = run_cli(
            self.root,
            "status",
            "record-append",
            "--file",
            "record.md",
            "--title",
            "T",
            "--entry",
            "x",
        )
        self.assertEqual(code, 0, out)
        self.assertIn("RESULT PASS", out)
        self.assertTrue((self.root / "record.md").exists())

    @requires_full_surface
    def test_acting_tree_dry_run_witness(self) -> None:
        write_notes(
            self.root, scenarioprofile.Posture("github", False)
        )
        target = self.root / "blanks.md"
        target.write_text("a\n\n\nb\n", encoding="utf-8")
        code, out = run_cli(
            self.root, "lint", "blanks", "--path", "blanks.md"
        )
        self.assertEqual(code, 0, out)
        self.assertIn("dry_run=False", out)
        self.assertEqual(target.read_text(encoding="utf-8"), "a\n\nb\n")


class StarterTests(unittest.TestCase):
    """The starter's stated form: a lay-down stands down on a
    read-only tree; its classify form reads; a run naming a
    posture state is the change act and proceeds."""

    def setUp(self) -> None:
        import tempfile

        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "design").mkdir()
        write_notes(
            self.root, scenarioprofile.Posture("github", True)
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_lay_down_stands_down(self) -> None:
        before = sorted(
            p.relative_to(self.root)
            for p in self.root.rglob("*")
            if p.is_file()
        )
        code, out = run_cli(self.root, "setup", "starter")
        self.assertEqual(code, 0, out)
        self.assertIn("The starter stands down", out)
        self.assertIn("stood_down=True", out)
        after = sorted(
            p.relative_to(self.root)
            for p in self.root.rglob("*")
            if p.is_file()
        )
        self.assertEqual(before, after)

    def test_classify_reads(self) -> None:
        code, out = run_cli(self.root, "setup", "starter", "--classify")
        self.assertEqual(code, 0, out)
        self.assertNotIn("stands down", out)

    @requires_full_surface
    def test_posture_naming_run_is_the_change_act(self) -> None:
        code, out = run_cli(
            self.root, "setup", "starter", "--read-only", "false"
        )
        self.assertEqual(code, 0, out)
        self.assertIn("RESULT PASS", out)
        posture, problem = scenarioprofile.recorded_posture(self.root)
        self.assertIsNone(problem)
        self.assertFalse(posture.read_only)


if __name__ == "__main__":
    unittest.main()
