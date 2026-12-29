import tempfile
import unittest
from pathlib import Path
from gameright.core.registry import GROUP_PROVIDERS, load_registry
from gameright.prove import botstatus
from gameright.prove.botstatus import bot_status, read_job_table
from test_botstatus_JobTableTests import REPO_ROOT, block_module, stub_extract_quiet, stub_relocate_quiet, stub_tasks, task_row, write


class TaskQueueTests(unittest.TestCase):
    """Issue #551: the queue half of the punch list — the tree's
    open tasks, surfaced beside the jobs."""

    def test_queue_not_adopted_without_the_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            measure = botstatus._measure_task_queue(root)
            self.assertEqual(measure.state, "not-adopted")
            self.assertIn("no design/tasks/ folder", measure.headline)
            self.assertEqual(measure.items, [])

    def test_queue_empty_states_itself(self):
        stub_tasks(self, {})
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "design/tasks/README.md", "# Tasks\n")
            measure = botstatus._measure_task_queue(root)
            self.assertEqual(measure.state, "empty")
            self.assertIn("empty", measure.headline)
            self.assertEqual(measure.counts["tasks"], 0)

    def test_queue_unmeasured_without_the_doc_toolset(self):
        block_module(self, "gameright.doc.tasks")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "design/tasks/README.md", "# Tasks\n")
            measure = botstatus._measure_task_queue(root)
            self.assertEqual(measure.state, "unmeasured")
            self.assertIn("gameright-doc", measure.headline)

    def test_queue_lists_tasks_in_the_surfaces_index_order(self):
        stub_tasks(self, {
            "zeta-task": task_row("zeta-task", "web", "open", "Zeta thing"),
            "alpha-task": task_row(
                "alpha-task", "build", "blocked", "Alpha thing",
                needs="zeta-task",
            ),
            "mid-task": task_row("mid-task", "build", "active", "Mid thing"),
        })
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "design/tasks/README.md", "# Tasks\n")
            measure = botstatus._measure_task_queue(root)
            self.assertEqual(measure.state, "open")
            self.assertEqual(measure.counts["tasks"], 3)
            self.assertEqual(
                measure.headline,
                "3 task(s) standing in design/tasks/ — "
                "1 open, 1 active, 1 blocked",
            )
            # No declared owners: owners alphabetical, ids within
            # an owner — the task surface's own index order.
            self.assertEqual(
                measure.items,
                [
                    "alpha-task (build / blocked): Alpha thing "
                    "— needs zeta-task",
                    "mid-task (build / active): Mid thing",
                    "zeta-task (web / open): Zeta thing",
                ],
            )

    def _quiet_tree(self, root: Path) -> None:
        """The measured-quiet adoption of RoutingTests, plus a
        tasks folder (contents stubbed, the folder is the fact
        bot-status reads adoption from)."""
        from gameright.core.starter import _maintenance_doc

        write(root, "protocol/maintenance.md", _maintenance_doc())
        # The starter constitution is over the protocol sub-page
        # budget; these fixtures judge quietness, not doc budgets.
        write(root, "design/prove_rules.yaml", "checks:\n  docs-size:\n    limit: 20000\n")
        write(root, "design/routes.yaml", "code_roots: [src]\n")
        write(root, "src/small.py", "x = 1\n")
        write(root, "project.godot", "; a Godot project\n")
        write(root, "design/warnscan-baseline.json", "[]\n")
        write(root, "docs/small.md", "A small doc.\n")
        write(root, "design/tasks/README.md", "# Tasks\n")

    def test_standing_tasks_hold_the_quiet_verdict(self):
        stub_extract_quiet(self)
        stub_relocate_quiet(self)
        stub_tasks(self, {
            "one-task": task_row("one-task", "build", "open", "One thing"),
        })
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._quiet_tree(root)
            found = bot_status(root, dry_run=True)
            self.assertEqual(found.status, "INFO")
            self.assertEqual(found.fields["next_job"], "")
            self.assertEqual(found.fields["tasks"], 1)
            self.assertEqual(found.fields["task_queue"], "open")
            text = "\n".join(found.lines)
            self.assertIn("task queue: 1 task(s) standing", text)
            self.assertIn("one-task (build / open): One thing", text)
            self.assertIn("the task queue below stands open", text)

    def test_empty_adopted_queue_still_passes(self):
        stub_extract_quiet(self)
        stub_relocate_quiet(self)
        stub_tasks(self, {})
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._quiet_tree(root)
            found = bot_status(root, dry_run=True)
            self.assertEqual(found.status, "PASS")
            self.assertEqual(found.fields["task_queue"], "empty")
            self.assertIn("task queue: empty", "\n".join(found.lines))

    def test_unread_queue_blocks_the_quiet_verdict(self):
        stub_extract_quiet(self)
        stub_relocate_quiet(self)
        block_module(self, "gameright.doc.tasks")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._quiet_tree(root)
            found = bot_status(root, dry_run=True)
            self.assertEqual(found.status, "INFO")
            self.assertEqual(found.fields["task_queue"], "unmeasured")
            text = "\n".join(found.lines)
            self.assertIn("the task queue could not be read here", text)
            self.assertIn("task queue: not measured", text)


class RegistrationTests(unittest.TestCase):
    def test_command_registered_and_provider_table_names_prove(self):
        registry = load_registry()
        command = registry.get("status", "bot-status")
        self.assertIsNotNone(command)
        self.assertIn("gameright-prove", GROUP_PROVIDERS["status"])


class DogfoodTests(unittest.TestCase):
    """This repo's own laid-down constitution parses to the
    starter's five jobs, goals included — the dogfood file and
    the starter's one source cannot drift apart."""

    @unittest.skipUnless(
        (REPO_ROOT / "protocol" / "maintenance.md").is_file(),
        "needs the repo tree (the package's own checkout)",
    )
    def test_repo_constitution_matches_the_starter_table(self):
        from gameright.core.starter import MAINTENANCE_JOBS

        jobs, problem = read_job_table(REPO_ROOT)
        self.assertEqual(problem, "")
        self.assertEqual(
            [(job_id, goal) for job_id, goal, _t in jobs],
            [(job_id, goal) for job_id, goal, _t in MAINTENANCE_JOBS],
        )


if __name__ == "__main__":
    unittest.main()
