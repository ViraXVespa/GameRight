from dockit import *  # noqa: F401,F403
from dockit import TaskCase


class NonUtf8TaskTests(TaskCase):
    """Non-UTF-8 task files, index, body files and changelog targets
    refuse plainly and change nothing (previously tracebacks)."""

    def test_update_binary_task_file_refused(self):
        self.new_task()
        path = self.root / "design/tasks/first-task.md"
        path.write_bytes(b"\xff\xfe")
        found = self.task("update", id="first-task", status="blocked")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("not readable UTF-8 text", found.lines[0])
        self.assertEqual(path.read_bytes(), b"\xff\xfe")

    def test_index_binary_readme_refused(self):
        self.new_task()
        (self.root / "design/tasks/README.md").write_bytes(b"\xff\xfe")
        found = self.task("index")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("not readable UTF-8 text", found.lines[0])

    def test_update_body_file_binary_refused(self):
        self.new_task()
        before = self.read("design/tasks/first-task.md")
        (self.root / "body.bin").write_bytes(b"\xff\xfe")
        found = self.task(
            "update", id="first-task", section="Notes", body_file="body.bin"
        )
        self.assertEqual(found.status, "FAIL")
        self.assertIn("not readable UTF-8 text", found.lines[0])
        self.assertEqual(self.read("design/tasks/first-task.md"), before)

    def test_done_binary_changelog_refused_and_task_kept(self):
        self.new_task()
        (self.root / "design" / "cl.bin").write_bytes(b"\xff\xfe")
        found = self.task("done", id="first-task", changelog="design/cl.bin")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("not readable UTF-8 text", found.lines[0])
        # The refusal lands before the task file is deleted.
        self.assertTrue((self.root / "design/tasks/first-task.md").is_file())
        self.assertEqual((self.root / "design" / "cl.bin").read_bytes(), b"\xff\xfe")

    def test_healthy_update_still_passes(self):
        self.new_task()
        found = self.task("update", id="first-task", status="blocked")
        self.assertEqual(found.status, "PASS")
