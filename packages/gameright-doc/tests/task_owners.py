from dockit import *  # noqa: F401,F403
import shutil
import tempfile
from pathlib import Path
from gameright.doc.tasks import build_task
from dockit import TASKS_README, TaskCase


class TaskOwnersCases:
    def test_check_clean_tree(self):
        self.new_task()
        found = self.task("check")
        self.assertEqual(found.status, "PASS")

    def test_check_catches_problems(self):
        self.new_task()
        # Break three rules by hand: misshapen owner, stale index,
        # blocked w/o needs. (Since #163 the owner vocabulary is
        # open — "nobody" would be a valid name here; a name that
        # is not a lowercase kebab name is the broken shape now.)
        path = self.root / "design/tasks/first-task.md"
        text = path.read_text(encoding="utf-8").replace("owner: web", "owner: Web Team")
        path.write_text(text, encoding="utf-8")
        self.write("design/tasks/stuck.md", "# Stuck\n\nid: stuck\nowner: bot\nstatus: blocked\ndone-when: x\n")
        found = self.task("check")
        self.assertEqual(found.status, "FAIL")
        joined = "\n".join(found.lines)
        self.assertIn("owner:", joined)
        self.assertIn("blocked with no", joined)
        self.assertIn("stale", joined)

    def test_new_accepts_the_projects_own_owner(self):
        # Issue #163: the owner vocabulary is the project's, not the
        # tool's — a name from no shipped list is accepted as-is.
        found = self.new_task(owner="library")
        self.assertEqual(found.status, "PASS")
        self.assertIn("owner: library", self.read("design/tasks/first-task.md").decode())
        self.assertEqual(self.task("check").status, "PASS")
        self.assertEqual(self.task("list", owner="library").fields["count"], 1)

    def test_new_refuses_a_misshapen_owner(self):
        for bad in ("Web Team", "Library!", "two words", ""):
            found = self.new_task("bad-owner-task", owner=bad)
            self.assertEqual(found.status, "FAIL", bad)
            self.assertIn("kebab", found.lines[0], bad)
        self.assertFalse((self.root / "design/tasks/bad-owner-task.md").exists())

    def test_legacy_owners_still_pass_undeclared(self):
        # Backwards compat: the demo's three names validate exactly
        # as before in a tree that declares nothing.
        for i, owner in enumerate(("build", "web", "bot")):
            self.assertEqual(self.new_task(f"task-{i}", owner=owner).status, "PASS")
        self.assertEqual(self.task("check").status, "PASS")

    def test_declared_owners_are_enforced(self):
        self.write("design/routes.yaml", "task_owners: [library, docs]\n")
        self.assertEqual(self.new_task(owner="library").status, "PASS")
        refused = self.new_task("other-task", owner="build")
        self.assertEqual(refused.status, "FAIL")
        self.assertIn("library", refused.lines[0])
        self.assertFalse((self.root / "design/tasks/other-task.md").exists())
        # A hand-written file naming an undeclared owner fails check.
        self.write(
            "design/tasks/stray.md",
            "# Stray\n\nid: stray\nowner: build\nstatus: open\ndone-when: x\n",
        )
        self.task("index")
        found = self.task("check")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("task_owners", "\n".join(found.lines))
