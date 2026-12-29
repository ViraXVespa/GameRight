from cisetupkit import *  # noqa: F401,F403
import subprocess
import tempfile
import unittest
from pathlib import Path
from gameright.core.cisetup import (
    AUTORENDER_WORKFLOW_REL,
    WORKFLOW_REL,
    build_ci,
    detect_surfaces,
    discover_default_branch,
    job_surfaces,
    regenerate_workflows,
    render_workflow,
    renderable_surfaces,
)
from gameright.core.registry import load_registry
from cisetupkit import FULL_TREE_FILES, make_tree, run_cli


class HandlerTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.log_root = self._tmp.name

    def test_setup_group_lists_the_command(self):
        code, lines = run_cli(["setup"], self.log_root)
        self.assertEqual(code, 0)
        self.assertTrue(any("gameright setup ci" in line for line in lines))
        self.assertTrue(lines[-1].startswith("RESULT INFO"))

    def test_ci_end_to_end_through_the_cli(self):
        with make_tree(FULL_TREE_FILES) as root:
            code, lines = run_cli(["setup", "ci", "--root", root], self.log_root)
            self.assertEqual(code, 0)
            self.assertTrue(lines[-1].startswith("RESULT PASS"))
            self.assertTrue((Path(root) / WORKFLOW_REL).is_file())
            code, lines = run_cli(["setup", "ci", "--root", root, "--check"], self.log_root)
            self.assertEqual(code, 0)
            self.assertTrue(lines[-1].startswith("RESULT PASS"))

    def test_generated_roadmap_job_command_runs_green(self):
        # One generated job's command line, run for real against
        # its fixture tree. Skips where the doc toolset is absent.
        ids = {c.id for c in load_registry().commands()}
        if "doc roadmap" not in ids:
            self.skipTest("doc toolset not installed in this environment")
        roadmap = (
            "milestones:\n"
            '  M1: "The first milestone"\n'
            "\n"
            "items:\n"
            "  - id: first-piece\n"
            "    title: First piece\n"
            "    milestone: M1\n"
            "    manual: fixture tree — no GitHub board\n"
            "    status: planned\n"
        )
        with make_tree({"design/roadmap.yaml": roadmap}) as root:
            found = build_ci(Path(root))
            self.assertEqual(found.status, "PASS")
            text = (Path(root) / WORKFLOW_REL).read_text(encoding="utf-8")
            self.assertIn("run: |\n          gameright doc roadmap check --root .", text)
            code, lines = run_cli(
                ["doc", "roadmap", "check", "--root", root], self.log_root
            )
        self.assertEqual(code, 0, lines)
        self.assertTrue(lines[-1].startswith("RESULT PASS"), lines)


class DefaultBranchDiscoveryTests(unittest.TestCase):
    """Issue #1010: the default branch the generated push
    triggers name is discovered, never presumed — the
    remote's own pointer first, then the standing
    origin/main ref, and the standing name where neither
    stands to read. The checkout's own branch is not a
    leg: the default is a fact about the remote, and a
    checkout standing on a working branch (issue #2728 —
    every CI checkout of a pull request or a dispatched
    branch) read as the default failed the drift read on
    a workflow that stood correct."""

    def _git(self, root: Path, *args: str) -> str:
        proc = subprocess.run(
            ["git", "-C", str(root), *args],
            check=True, capture_output=True, text=True,
        )
        return proc.stdout.strip()

    def _repo(self, branch: str) -> tempfile.TemporaryDirectory:
        tmp = tempfile.TemporaryDirectory()
        self._git(Path(tmp.name), "init", "-b", branch)
        return tmp

    def test_the_remote_pointer_wins(self):
        with self._repo("trunk") as root:
            self._git(
                Path(root), "symbolic-ref",
                "refs/remotes/origin/HEAD", "refs/remotes/origin/trunk",
            )
            self.assertEqual(discover_default_branch(Path(root)), "trunk")

    def test_origin_main_stands_next(self):
        with self._repo("trunk") as root:
            self._git(
                Path(root), "-c", "user.name=t", "-c", "user.email=t@t",
                "commit", "--allow-empty", "-m", "one",
            )
            sha = self._git(Path(root), "rev-parse", "HEAD")
            self._git(
                Path(root), "update-ref", "refs/remotes/origin/main", sha
            )
            self.assertEqual(discover_default_branch(Path(root)), "main")

    def test_a_working_branch_checkout_reads_the_standing_name(self):
        # Issue #2728: the board's checkout shape — the
        # checkout stands on a working branch and no remote
        # record stands to read. The working branch is not
        # the default, and the discovery reads the standing
        # name rather than manufacturing drift against a
        # workflow that names it.
        with self._repo("dev") as root:
            self.assertEqual(discover_default_branch(Path(root)), "main")

    def test_the_remote_pointer_wins_over_the_checkout_branch(self):
        # The checkout stands on a working branch while the
        # remote's pointer names the default: the pointer
        # is the record, the checkout's position is not.
        with self._repo("main") as root:
            self._git(
                Path(root), "-c", "user.name=t", "-c", "user.email=t@t",
                "commit", "--allow-empty", "-m", "one",
            )
            self._git(Path(root), "checkout", "-b", "work")
            self._git(
                Path(root), "symbolic-ref",
                "refs/remotes/origin/HEAD", "refs/remotes/origin/trunk",
            )
            self.assertEqual(discover_default_branch(Path(root)), "trunk")

    def test_no_repo_reads_the_standing_name(self):
        with tempfile.TemporaryDirectory() as root:
            self.assertEqual(discover_default_branch(Path(root)), "main")
