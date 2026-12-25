import io
import unittest
from gameright.core import cli
from dockit import DOC, TASKS_README, TUNABLES, TreeCase, TunableCase


class CliDispatchTests(TreeCase):
    def run_cli(self, argv):
        stream = io.StringIO()
        code = cli.main(argv, stream=stream, log_root=self.root / "_logs")
        return code, stream.getvalue()

    def test_patch_via_cli(self):
        self.write("design/a.md", DOC)
        code, out = self.run_cli(
            ["doc", "patch", "replace", "--root", str(self.root),
             "--file", "design/a.md", "--old", "hello world", "--new", "hello WDB"]
        )
        self.assertEqual(code, 0)
        self.assertIn("RESULT PASS", out)

    def test_task_via_cli(self):
        self.write("design/tasks/README.md", TASKS_README)
        code, out = self.run_cli(
            ["doc", "task", "new", "--root", str(self.root), "--id", "cli-task",
             "--owner", "bot", "--title", "CLI", "--done-when", "done", "--resume", "read it"]
        )
        self.assertEqual(code, 0)
        self.assertIn("RESULT PASS", out)

    def test_task_check_via_cli_on_a_tree_without_tasks(self):
        # Issue #160 at the CLI surface: this case's root has no
        # design/tasks/ at all, and check exits 0 with RESULT INFO.
        code, out = self.run_cli(
            ["doc", "task", "check", "--root", str(self.root)]
        )
        self.assertEqual(code, 0)
        self.assertIn("RESULT INFO", out)
        self.assertIn("not adopted", out)

    def test_task_via_cli_with_a_projects_own_owner(self):
        # Issue #163 at the surface the adopter hit: argparse itself
        # refused --owner library before the handler ever ran.
        self.write("design/tasks/README.md", TASKS_README)
        code, out = self.run_cli(
            ["doc", "task", "new", "--root", str(self.root), "--id", "typing-doc",
             "--owner", "library", "--title", "CLI", "--done-when", "done", "--resume", "read it"]
        )
        self.assertEqual(code, 0)
        self.assertIn("RESULT PASS", out)

    def test_tunable_via_cli_and_failure_exit(self):
        self.write("design/tunables.md", TUNABLES)
        code, out = self.run_cli(["doc", "tunable", "get", "--root", str(self.root), "--key", "CAM_PITCH"])
        self.assertEqual(code, 0)
        code, out = self.run_cli(["doc", "tunable", "get", "--root", str(self.root), "--key", "ghost"])
        self.assertEqual(code, 1)
        self.assertIn("RESULT FAIL", out)


if __name__ == "__main__":
    unittest.main()
