"""Bot-status tests: the job table read from the tree's own
constitution, the per-job measurements, the wake-on-main-move
state, and the next-job routing (issue #275).

The sibling toolsets bot-status reads lazily (the Godot toolset
for dupes / script-cap, the doc toolset for the code map and
the task queue) are stubbed in sys.modules, the same seam the
prove umbrella's own tests use, so these tests run identically
in this package's independence leg (where those toolsets are
genuinely absent) and in the full-install job.
"""
import json
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core.found import Found
from gameright.core.registry import GROUP_PROVIDERS, load_registry
from gameright.prove import botstatus
from gameright.prove.botstatus import bot_status, read_job_table

REPO_ROOT = Path(__file__).resolve().parents[3]

CONSTITUTION = """# Refactorer constitution

Status: open
Read when: test fixture

## The job table

| Job | Goal | Served by |
|---|---|---|
| size-sweep | Every file under the floor. | `gameright prove file-cap` |
| frobnicate | Every frob is nicated. | `gameright prove file-cap` |

```yaml
jobs:
  size-sweep:
    goal: Every file under the floor.
    tools: [gameright prove file-cap]
  frobnicate:
    goal: Every frob is nicated.
    tools: [gameright prove file-cap]
```
"""


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def git(root: Path, *argv: str) -> None:
    subprocess.run(
        ["git", "-C", str(root), *argv], check=True, capture_output=True, text=True
    )


def make_git_repo(root: Path) -> Path:
    git(root, "init", "-q")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "Test")
    write(root, ".gitignore", "__pycache__/\n")
    return root


def commit_all(root: Path, message: str = "commit") -> str:
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", message)
    out = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "HEAD"],
        check=True, capture_output=True, text=True,
    )
    return out.stdout.strip()


def stub_module(testcase, name: str, **attrs) -> None:
    """Stand a fake module in sys.modules for one test."""
    module = types.ModuleType(name)
    for key, value in attrs.items():
        setattr(module, key, value)
    saved = sys.modules.get(name)
    sys.modules[name] = module

    def restore() -> None:
        if saved is None:
            sys.modules.pop(name, None)
        else:
            sys.modules[name] = saved

    testcase.addCleanup(restore)


def block_module(testcase, name: str) -> None:
    """Make importing `name` fail for one test (a None sys.modules
    entry makes importlib raise ImportError)."""
    saved = sys.modules.get(name)
    sys.modules[name] = None

    def restore() -> None:
        if saved is None:
            sys.modules.pop(name, None)
        else:
            sys.modules[name] = saved

    testcase.addCleanup(restore)


def stub_extract_quiet(testcase) -> None:
    def dupes_check(root, **kwargs):
        return Found(
            lines=["dupes header", "summary findings=0"],
            status="INFO",
            fields={"findings": 0, "new": 0, "stale": 0, "nowhy": 0, "kept": 0},
        )

    stub_module(testcase, "gameright.godot.prove", dupes_check=dupes_check)


def stub_relocate_quiet(testcase) -> None:
    def build_check(root):
        return Found(
            lines=["# code-map check", "rows: 1  scripts: 1  mapped: 1"],
            status="PASS",
            fields={"scripts": 1, "unmapped": 0, "missing": 0, "duplicate": 0},
        )

    stub_module(testcase, "gameright.doc.codemap", build_check=build_check)


def stub_tasks(testcase, tasks: dict) -> None:
    """Stand the doc toolset's task loader in sys.modules with a
    fixed task set — the same seam as the codemap stub above."""

    def load_tasks(root):
        return tasks

    def split_needs(raw):
        return [
            part.strip()
            for part in (raw or "").split(",")
            if part.strip() and part.strip() != "none"
        ]

    stub_module(
        testcase, "gameright.doc.tasks",
        load_tasks=load_tasks, split_needs=split_needs,
    )


def task_row(tid: str, owner: str, status: str, title: str, needs: str = "") -> dict:
    return {
        "id": tid, "owner": owner, "status": status, "title": title,
        "needs": needs, "path": f"design/tasks/{tid}.md",
    }


class JobTableTests(unittest.TestCase):
    def test_missing_constitution_refuses_plainly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            found = bot_status(root)
            self.assertEqual(found.status, "FAIL")
            self.assertEqual(found.fields["error"], "job-table-unusable")
            text = "\n".join(found.lines)
            self.assertIn("protocol/refactorer.md", text)
            self.assertIn("gameright setup starter", text)
            self.assertFalse((root / "design" / "bot-status.json").exists())

    def test_table_comes_from_the_tree_not_a_builtin_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "protocol/refactorer.md", CONSTITUTION)
            jobs, problem = read_job_table(root)
            self.assertEqual(problem, "")
            self.assertEqual([job_id for job_id, _g, _t in jobs],
                             ["size-sweep", "frobnicate"])
            self.assertEqual(jobs[1][1], "Every frob is nicated.")

    def test_unknown_job_reports_unmeasured_not_silence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "protocol/refactorer.md", CONSTITUTION)
            found = bot_status(root, dry_run=True)
            text = "\n".join(found.lines)
            self.assertIn("frobnicate: not measured", text)
            self.assertIn("no measurement", text)

    def test_job_without_a_goal_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(
                root,
                "protocol/refactorer.md",
                "# Constitution\n\n```yaml\njobs:\n  size-sweep:\n"
                "    tools: [gameright prove file-cap]\n```\n",
            )
            found = bot_status(root)
            self.assertEqual(found.status, "FAIL")
            self.assertIn("no goal statement", "\n".join(found.lines))

    def test_constitution_without_a_data_block_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "protocol/refactorer.md", "# Constitution\n\nProse only.\n")
            found = bot_status(root)
            self.assertEqual(found.status, "FAIL")
            self.assertIn("no parseable job table", "\n".join(found.lines))


class RoutingTests(unittest.TestCase):
    def _adoption(self, root: Path) -> None:
        """A starter-shaped tree: the real constitution, declared
        code roots, one small source file."""
        from gameright.core.starter import _refactorer_doc

        write(root, "protocol/refactorer.md", _refactorer_doc())
        # The starter constitution is over the protocol sub-page
        # budget; these fixtures judge quietness, not doc budgets.
        write(root, "design/prove_rules.yaml", "checks:\n  docs-size:\n    limit: 20000\n")
        write(root, "design/routes.yaml", "code_roots: [src]\n")
        write(root, "src/small.py", "x = 1\n")

    def test_over_floor_file_is_the_next_job(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_git_repo(Path(tmp))
            self._adoption(root)
            write(root, "src/big.py", "x = 1\n" * 2000)  # 12,000 bytes
            commit_all(root)
            found = bot_status(root)
            self.assertEqual(found.fields["next_job"], "size-sweep")
            self.assertEqual(found.status, "INFO")
            text = "\n".join(found.lines)
            self.assertIn("next job: size-sweep", text)
            self.assertIn("src/big.py", text)
            self.assertIn("refactorer/size-sweep", text)
            state = json.loads(
                (root / "design" / "bot-status.json").read_text(encoding="utf-8")
            )
            self.assertEqual(len(state["head"]), 40)

    def test_band_alone_does_not_route_a_sweep(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._adoption(root)
            write(root, "src/band.py", "x = 1\n" * 1000)  # 6,000 bytes: in the band
            tree = botstatus._Tree(root)
            measure = botstatus._measure_size_sweep(tree)
            self.assertEqual(measure.state, "quiet")
            self.assertEqual(measure.counts["over"], 0)
            self.assertEqual(measure.counts["band"], 1)
            self.assertIn("sweep band", measure.headline)

    def test_declared_band_comes_from_the_check_not_a_rewalk(self):
        # Issue #278: the band is file-cap's own row class now.
        # A tree declaring band 8000 under a 10,000 cap puts a
        # 6,000-byte file OUTSIDE its band; the private re-walk
        # this replaced always used half the limit and would
        # have counted the file. The count standing at 0 proves
        # the number is the check's, not a recomputation.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._adoption(root)
            write(
                root,
                "design/routes.yaml",
                "code_roots: [src]\n"
                "file_types:\n"
                "  python:\n"
                "    extensions: [.py]\n"
                "    limit: 10000\n"
                "    band: 8000\n",
            )
            write(root, "src/mid.py", "x = 1\n" * 1000)  # 6,000 bytes
            tree = botstatus._Tree(root)
            measure = botstatus._measure_size_sweep(tree)
            self.assertEqual(measure.counts["over"], 0)
            self.assertEqual(measure.counts["band"], 0)

    def test_quiet_tree_passes_only_when_every_job_measured(self):
        stub_extract_quiet(self)
        stub_relocate_quiet(self)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._adoption(root)
            write(root, "project.godot", "; a Godot project\n")
            write(root, "design/warnscan-baseline.json", "[]\n")
            write(root, "docs/small.md", "A small doc.\n")
            found = bot_status(root, dry_run=True)
            self.assertEqual(found.status, "PASS")
            self.assertEqual(found.fields["next_job"], "")
            self.assertIn("A quiet tree is a result", "\n".join(found.lines))

    def test_unmeasured_jobs_block_the_quiet_verdict(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._adoption(root)
            found = bot_status(root, dry_run=True)
            # No project.godot: warnscan can never be measured here,
            # so a small clean tree is INFO, never a vacuous PASS.
            self.assertEqual(found.status, "INFO")
            self.assertEqual(found.fields["next_job"], "")
            self.assertIn("not certified quiet", "\n".join(found.lines))


class WakeTests(unittest.TestCase):
    def _tree(self, root: Path) -> None:
        from gameright.core.starter import _refactorer_doc

        write(root, "protocol/refactorer.md", _refactorer_doc())
        write(root, "design/routes.yaml", "code_roots: [src]\n")
        write(root, "src/small.py", "x = 1\n")

    def test_first_run_baseline_second_run_unmoved_then_moved(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_git_repo(Path(tmp))
            self._tree(root)
            commit_all(root, "one")
            first = bot_status(root)
            self.assertIn("this run is the baseline", "\n".join(first.lines))
            second = bot_status(root)
            self.assertIn("has not moved", "\n".join(second.lines))
            write(root, "src/small.py", "x = 2\n")
            commit_all(root, "two")
            third = bot_status(root)
            text = "\n".join(third.lines)
            self.assertIn("main moved since the last measurement", text)
            self.assertIn("1 commit(s)", text)

    def test_dry_run_records_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_git_repo(Path(tmp))
            self._tree(root)
            commit_all(root)
            found = bot_status(root, dry_run=True)
            self.assertEqual(found.fields["state"], "dry-run")
            self.assertFalse((root / "design" / "bot-status.json").exists())

    def test_no_git_tree_says_the_wake_cannot_be_tracked(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._tree(root)
            found = bot_status(root)
            self.assertIn("no git HEAD to stand on", "\n".join(found.lines))
            self.assertFalse((root / "design" / "bot-status.json").exists())


class MeasureTests(unittest.TestCase):
    def test_extract_unmeasured_without_the_godot_toolset(self):
        block_module(self, "gameright.godot.prove")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "protocol/refactorer.md", CONSTITUTION)
            tree = botstatus._Tree(root)
            measure = botstatus._measure_extract(tree)
            self.assertEqual(measure.state, "unmeasured")
            self.assertIn("gameright-godot", measure.headline)

    def test_extract_names_unconfessed_groups(self):
        def dupes_check(root, **kwargs):
            return Found(
                lines=[
                    "dupes header",
                    "NEW clone  score=12   lines=6   copies=2  key=abc  a.py:1-6 | b.py:1-6",
                    "STALE key=def clone a.py:1-6",
                ],
                status="FAIL",
                fields={"findings": 3, "new": 1, "stale": 1, "nowhy": 0, "kept": 1},
            )

        stub_module(self, "gameright.godot.prove", dupes_check=dupes_check)
        with tempfile.TemporaryDirectory() as tmp:
            tree = botstatus._Tree(Path(tmp))
            measure = botstatus._measure_extract(tree)
            self.assertEqual(measure.state, "items")
            self.assertEqual(len(measure.items), 2)
            self.assertIn("no allowlist entry confesses", measure.headline)

    def test_relocate_unmeasured_without_a_code_map(self):
        def build_check(root):
            return Found(
                lines=["No code map at design/code-map.md"],
                status="FAIL",
                fields={"error": "missing-code-map"},
            )

        stub_module(self, "gameright.doc.codemap", build_check=build_check)
        with tempfile.TemporaryDirectory() as tmp:
            tree = botstatus._Tree(Path(tmp))
            measure = botstatus._measure_relocate(tree)
            self.assertEqual(measure.state, "unmeasured")
            self.assertIn("design/code-map.md", measure.headline)

    def test_docs_sweep_uses_the_trees_declared_limit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "design/prove_rules.yaml",
                  "checks:\n  docs-size:\n    limit: 100\n")
            write(root, "docs/big.md", "word " * 100)  # 500 bytes
            tree = botstatus._Tree(root)
            measure = botstatus._measure_docs_sweep(tree)
            self.assertEqual(measure.state, "items")
            self.assertEqual(measure.counts["limit"], 100)
            self.assertTrue(any("docs/big.md" in item for item in measure.items))

    def test_docs_sweep_uses_the_trees_declared_tiers(self):
        # Issue #279: where the ruleset declares tiers, the
        # docs-sweep measure judges under them — the item names
        # the tier its doc was judged under, and a doc within
        # its tier's budget is quiet even over the flat limit.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "design/prove_rules.yaml",
                  "checks:\n"
                  "  docs-size:\n"
                  "    limit: 100\n"
                  "    tiers:\n"
                  "      guide:\n"
                  "        limit: 300\n"
                  '        when: ["docs/*.md"]\n')
            write(root, "docs/big.md", "word " * 100)  # 500 bytes
            write(root, "docs/manual.md", "word " * 40)  # 200 bytes
            tree = botstatus._Tree(root)
            measure = botstatus._measure_docs_sweep(tree)
            self.assertEqual(measure.state, "items")
            self.assertEqual(measure.counts["tiers"], 1)
            self.assertIn("tier budgets", measure.headline)
            self.assertTrue(
                any("docs/big.md" in item and "tier guide" in item
                    for item in measure.items),
                measure.items,
            )
            # manual.md (200 bytes) is over the flat limit of
            # 100 but within its guide budget of 300: no item.
            self.assertFalse(
                any("docs/manual.md" in item for item in measure.items),
                measure.items,
            )

    def test_warnscan_godot_tree_without_baseline_has_an_item(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "project.godot", "; a Godot project\n")
            tree = botstatus._Tree(root)
            measure = botstatus._measure_warnscan(tree)
            self.assertEqual(measure.state, "items")
            self.assertIn("--save-baseline design/warnscan-baseline.json",
                          measure.items[0])

    def test_warnscan_non_godot_tree_is_unmeasured(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree = botstatus._Tree(Path(tmp))
            measure = botstatus._measure_warnscan(tree)
            self.assertEqual(measure.state, "unmeasured")
            self.assertIn("project.godot", measure.headline)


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
        from gameright.core.starter import _refactorer_doc

        write(root, "protocol/refactorer.md", _refactorer_doc())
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
        (REPO_ROOT / "protocol" / "refactorer.md").is_file(),
        "needs the repo tree (the package's own checkout)",
    )
    def test_repo_constitution_matches_the_starter_table(self):
        from gameright.core.starter import REFACTORER_JOBS

        jobs, problem = read_job_table(REPO_ROOT)
        self.assertEqual(problem, "")
        self.assertEqual(
            [(job_id, goal) for job_id, goal, _t in jobs],
            [(job_id, goal) for job_id, goal, _t in REFACTORER_JOBS],
        )


if __name__ == "__main__":
    unittest.main()
