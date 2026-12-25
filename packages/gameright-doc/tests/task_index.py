from dockit import *  # noqa: F401,F403
import shutil
import tempfile
from pathlib import Path
from gameright.doc.tasks import build_task
from dockit import TASKS_README, TaskCase


class TaskIndexCases:
    def test_declared_owners_block_form_and_legacy_names(self):
        # The declaration is the project's list, in either list
        # shape routes.yaml allows; the demo's names work when the
        # project declares them for itself.
        self.write("design/routes.yaml", "task_owners:\n  - build\n  - library\n")
        self.assertEqual(self.new_task(owner="build").status, "PASS")
        self.assertEqual(self.new_task("second-task", owner="library").status, "PASS")
        self.assertEqual(self.task("check").status, "PASS")

    def test_broken_owner_declaration_is_reported_not_defaulted(self):
        self.write("design/routes.yaml", "task_owners: library\n")
        refused = self.new_task(owner="library")
        self.assertEqual(refused.status, "FAIL")
        self.assertIn("task_owners", refused.lines[0])
        checked = self.task("check")
        self.assertEqual(checked.status, "FAIL")
        self.assertIn("task_owners", "\n".join(checked.lines))

    def test_index_undeclared_owners_sort_alphabetically(self):
        # Issue #203: no built-in owner priority survives — a tree
        # that declares nothing gets a plain alphabetical index,
        # the demo's names included (build < docs < web here).
        self.new_task("a-task", owner="web")
        self.new_task("b-task", owner="docs")
        self.new_task("c-task", owner="build")
        readme = self.read("design/tasks/README.md").decode()
        positions = [readme.index(f"{t}-task") for t in ("c", "b", "a")]
        self.assertEqual(positions, sorted(positions))

    def test_index_declared_owners_lead_in_declaration_order(self):
        # The declaration is the order: declared owners list in
        # the order the tree declared them, not alphabetically —
        # web before build here because the tree says so.
        self.write("design/routes.yaml", "task_owners: [web, build]\n")
        self.new_task("a-task", owner="build")
        self.new_task("b-task", owner="web")
        readme = self.read("design/tasks/README.md").decode()
        positions = [readme.index(f"{t}-task") for t in ("b", "a")]
        self.assertEqual(positions, sorted(positions))

    def test_index_undeclared_owners_follow_declared_alphabetically(self):
        # Mixed: a hand-written task naming an undeclared owner is
        # a check failure, but the index still orders it — after
        # every declared owner, alphabetically among its peers
        # (build before web here).
        self.write("design/routes.yaml", "task_owners: [docs]\n")
        self.new_task("a-task", owner="docs")
        self.write(
            "design/tasks/b-task.md",
            "# B task\n\nid: b-task\nowner: web\nstatus: open\ndone-when: x\n",
        )
        self.write(
            "design/tasks/c-task.md",
            "# C task\n\nid: c-task\nowner: build\nstatus: open\ndone-when: x\n",
        )
        self.task("index")
        readme = self.read("design/tasks/README.md").decode()
        positions = [readme.index(f"{t}-task") for t in ("a", "c", "b")]
        self.assertEqual(positions, sorted(positions))

    def test_missing_folder_degrades_to_info(self):
        # Issue #160: the tasks surface is à la carte — a tree with
        # no design/tasks/ has not adopted it, so check and the
        # read actions degrade to a plain-words INFO (the sibling
        # surfaces' posture) instead of failing. `new` still
        # creates the surface; the write actions still refuse a
        # named task that is not there.
        bare = Path(tempfile.mkdtemp())
        checked = build_task(bare, "check", {})
        self.assertEqual(checked.status, "INFO")
        self.assertEqual(checked.fields["tasks"], 0)
        self.assertEqual(checked.fields["problems"], 0)
        self.assertIn("not adopted", "\n".join(checked.lines))
        listed = build_task(bare, "list", {})
        self.assertEqual(listed.status, "INFO")
        self.assertEqual(listed.fields["count"], 0)
        shown = build_task(bare, "show", {"id": "ghost"})
        self.assertEqual(shown.status, "INFO")
        self.assertIn("no task ghost to show", "\n".join(shown.lines))
        self.assertEqual(build_task(bare, "index", {}).status, "INFO")
        self.assertEqual(
            build_task(bare, "update", {"id": "ghost", "status": "active"}).status,
            "FAIL",
        )
        self.assertEqual(build_task(bare, "done", {"id": "ghost"}).status, "FAIL")

    def test_check_present_but_malformed_folder_still_fails(self):
        # The other half of #160: INFO is only for non-adoption.
        # A design/tasks/ that exists but breaks the format (here
        # the README index is gone) still FAILs.
        (self.root / "design" / "tasks" / "README.md").unlink()
        found = self.task("check")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("README.md is missing", "\n".join(found.lines))

    def test_index_action_refreshes(self):
        self.new_task()
        readme = self.root / "design/tasks/README.md"
        readme.write_text(TASKS_README, encoding="utf-8")  # stale again
        found = self.task("index")
        self.assertEqual(found.fields["changed"], 1)
        self.assertIn("first-task", readme.read_text(encoding="utf-8"))
