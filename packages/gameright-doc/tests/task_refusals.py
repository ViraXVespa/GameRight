from dockit import *  # noqa: F401,F403
import shutil
import tempfile
from pathlib import Path
from gameright.doc.tasks import build_task
from dockit import TASKS_README, TaskCase


class TaskRefusalsCases:
    def test_done_unknown_task_refused(self):
        self.assertEqual(self.task("done", id="ghost").status, "FAIL")

    def test_done_on_a_plain_notes_file_refuses_and_keeps_it(self):
        # Round-13 audit F4: done deleted any file in design/tasks/
        # named by --id without reading it. A plain notes file is
        # not a task: refuse, and the file stays byte-identical.
        notes = "# Scratch notes\n\nnot a task at all\n"
        self.write("design/tasks/notes.md", notes)
        found = self.task("done", id="notes")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(self.read("design/tasks/notes.md"), notes.encode())

    def test_update_on_a_plain_doc_refuses_and_leaves_it(self):
        # Round-13 audit F4, the mutating half: update stamped
        # "status: active" into a random doc that was not a task.
        doc = "# Some design doc\n\nbody text\n"
        self.write("design/tasks/readme2.md", doc)
        found = self.task("update", id="readme2", status="active")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(self.read("design/tasks/readme2.md"), doc.encode())

    def test_show_on_a_non_task_refuses(self):
        self.write("design/tasks/notes.md", "# Scratch notes\n")
        self.assertEqual(self.task("show", id="notes").status, "FAIL")

    def test_done_on_a_binary_file_refuses_and_keeps_it(self):
        blob = b"\xff\xfe\x00\x01binary"
        (self.root / "design" / "tasks" / "blob.md").write_bytes(blob)
        found = self.task("done", id="blob")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(
            (self.root / "design" / "tasks" / "blob.md").read_bytes(), blob)

    def test_done_on_a_real_task_still_completes(self):
        # Control for the F4 gate: a genuine task still completes.
        self.new_task()
        found = self.task("done", id="first-task")
        self.assertEqual(found.status, "PASS")
        self.assertFalse((self.root / "design/tasks/first-task.md").exists())

    def test_new_bootstraps_readme_on_a_fresh_tree(self):
        # No design/tasks/ at all: `new` creates the folder, the task
        # file, AND the README index its message claims — and `check`
        # passes on the result (the adopting guide promises this path).
        shutil.rmtree(self.root / "design" / "tasks")
        found = self.new_task()
        self.assertEqual(found.status, "PASS")
        readme = self.root / "design" / "tasks" / "README.md"
        self.assertTrue(readme.is_file())
        text = readme.read_text(encoding="utf-8")
        self.assertIn("<!-- tasks:begin -->", text)
        self.assertIn("first-task | web | open | First task | -", text)
        self.assertEqual(self.task("check").status, "PASS")
        # Completing the only task leaves an empty but valid folder.
        self.assertEqual(self.task("done", id="first-task").status, "PASS")
        self.assertEqual(self.task("check").status, "PASS")
