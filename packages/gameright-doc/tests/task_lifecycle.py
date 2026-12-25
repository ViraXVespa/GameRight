from dockit import *  # noqa: F401,F403
import shutil
import tempfile
from pathlib import Path
from gameright.doc.tasks import build_task
from dockit import TASKS_README, TaskCase


class TaskLifecycleCases:
    def test_new_writes_file_and_index(self):
        found = self.new_task()
        self.assertEqual(found.status, "PASS")
        text = self.read("design/tasks/first-task.md").decode()
        self.assertIn("id: first-task", text)
        self.assertIn("status: open", text)
        readme = self.read("design/tasks/README.md").decode()
        self.assertIn("first-task | web | open | First task | -", readme)

    def test_new_with_needs_is_blocked(self):
        self.new_task()
        found = self.new_task("second-task", needs="first-task")
        self.assertEqual(found.status, "PASS")
        self.assertIn("status: blocked", self.read("design/tasks/second-task.md").decode())

    def test_new_rejects_bad_id_duplicate_and_unknown_needs(self):
        self.assertEqual(self.new_task("Bad ID").status, "FAIL")
        self.new_task()
        self.assertEqual(self.new_task().status, "FAIL")
        self.assertEqual(self.new_task("third-task", needs="ghost").status, "FAIL")
        self.assertFalse((self.root / "design/tasks/third-task.md").exists())

    def test_new_requires_owner_title_done_when_resume(self):
        found = self.task("new", id="x-task", owner="web")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("--title", found.lines[0])

    def test_list_and_show(self):
        self.new_task()
        listed = self.task("list")
        self.assertEqual(listed.fields["count"], 1)
        self.assertEqual(self.task("list", owner="bot").fields["count"], 0)
        shown = self.task("show", id="first-task")
        self.assertEqual(shown.status, "PASS")
        self.assertIn("file: design/tasks/first-task.md", shown.lines[-1])
        self.assertEqual(self.task("show", id="ghost").status, "FAIL")

    def test_update_status_needs_and_section(self):
        self.new_task()
        self.new_task("second-task")
        found = self.task("update", id="second-task", needs="first-task", status="blocked")
        self.assertEqual(found.status, "PASS")
        text = self.read("design/tasks/second-task.md").decode()
        self.assertIn("status: blocked", text)
        self.assertIn("needs: first-task", text)
        self.task("update", id="second-task", section="Open questions", body="none yet")
        self.assertIn("## Open questions", self.read("design/tasks/second-task.md").decode())

    def test_update_rejects_self_needs_and_empty_section(self):
        self.new_task()
        self.assertEqual(self.task("update", id="first-task", needs="first-task").status, "FAIL")
        self.assertEqual(self.task("update", id="first-task", section="Notes").status, "FAIL")
        self.assertEqual(self.task("update", id="first-task").status, "FAIL")

    def test_done_deletes_and_unblocks(self):
        self.new_task()
        self.new_task("second-task", needs="first-task")
        found = self.task("done", id="first-task")
        self.assertEqual(found.status, "PASS")
        self.assertFalse((self.root / "design/tasks/first-task.md").exists())
        text = self.read("design/tasks/second-task.md").decode()
        self.assertIn("needs: none", text)
        self.assertIn("status: open", text)
        readme = self.read("design/tasks/README.md").decode()
        self.assertNotIn("first-task", readme)

    def test_done_with_changelog_bullet(self):
        self.new_task()
        self.write("design/changelog/0.2.0.md", "## 0.2.0\n\n- Something else.\n")
        self.task("done", id="first-task", changelog="design/changelog/0.2.0.md")
        entry = self.read("design/changelog/0.2.0.md").decode()
        self.assertIn("- Finished task first-task: First task.", entry)
        self.assertLess(entry.index("Something else"), entry.index("Finished task"))
