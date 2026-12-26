from posturekit import *  # noqa: F401,F403
import tempfile
import unittest
from gameright.core.starter import build_starter
from posturekit import make_tree, requires_full_surface, run_cli


@requires_full_surface
class NoneTreeEndToEndTests(unittest.TestCase):
    """The issue's named witness: a tree with the toggle
    off runs its local surfaces end to end with every
    governed surface stood down by name."""

    def setUp(self):
        self._logs = tempfile.TemporaryDirectory()
        self.addCleanup(self._logs.cleanup)
        tmp, root = make_tree({})
        self.addCleanup(tmp.cleanup)
        self.root = root
        found = build_starter(root, source_control="none")
        self.assertEqual(found.status, "PASS")

    def test_the_laydown_rendered_no_ci_workflows(self):
        # Issue #1124: the generation phase stands down
        # with the rest — a none tree laid down by the
        # starter carries no GitHub-shaped workflow files.
        for rel in (
            ".github/workflows/gameright.yml",
            ".github/workflows/gameright-autorender.yml",
        ):
            self.assertFalse((self.root / rel).exists(), rel)

    def test_local_surfaces_run(self):
        _code, lines = run_cli(
            ["doc", "changelog", "check"], self.root, self._logs.name)
        self.assertIn("RESULT", "\n".join(lines))
        self.assertNotIn("stands down", "\n".join(lines))
        _code, lines = run_cli(
            ["doc", "skills"], self.root, self._logs.name)
        self.assertIn("Bundled agent skills", "\n".join(lines))

    def test_governed_surfaces_stand_down_by_name(self):
        for argv in (
            ["setup", "ci", "--check"],
            ["doc", "changelog", "land", "--base-ref", "origin/main"],
            ["look", "changed"],
        ):
            _code, lines = run_cli(argv, self.root, self._logs.name)
            self.assertIn("stands down", "\n".join(lines), argv)

    def test_no_shipped_instruction_directs_a_stood_down_act(self):
        _code, lines = run_cli(
            ["doc", "skills", "verify-and-merge"],
            self.root, self._logs.name,
        )
        self.assertIn("posture notice", "\n".join(lines))
        self.assertIn("does not run", "\n".join(lines))


if __name__ == "__main__":
    unittest.main()
