"""Tests for slice start modes (--failed, --handoff, --from-task, --unit-done) and slice commit."""
import os
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from gameright.core import slicecommit, slicehandoff
from slicetree import _git, make_tree, make_worktree


class HandoffAndCommitTests(unittest.TestCase):
    def setUp(self):
        self.root = make_worktree()
        _git(self.root, "config", "user.email", "t@example.invalid")
        _git(self.root, "config", "user.name", "t")

    def test_failed_reads_actual_log_failures(self):
        log_dir = self.root / "_logs" / "prove"
        log_dir.mkdir(parents=True)
        (log_dir / "index.txt").write_text("2026-12-24\tFAIL\tsum.txt\tload-graph failed\n", encoding="utf-8")
        found = slicehandoff.run_failed(self.root)
        self.assertEqual(found.status, "PASS")
        self.assertIn("Did not work: prove load-graph failed", "\n".join(found.lines))

    def test_handoff_skeleton_then_validate_and_resume(self):
        first = slicehandoff.run_handoff(self.root, "t1", "core")
        self.assertEqual(first.status, "PASS")
        self.assertEqual(first.fields.get("state"), "skeleton")
        task_file = self.root / "design" / "tasks" / "t1.md"
        self.assertTrue(task_file.is_file())
        still_todo = slicehandoff.run_handoff(self.root, "t1", "core")
        self.assertEqual(still_todo.status, "FAIL")
        task_file.write_text(task_file.read_text(encoding="utf-8").replace("TODO:", "Settled:"), encoding="utf-8")
        ok = slicehandoff.run_handoff(self.root, "t1", "core")
        self.assertEqual(ok.status, "PASS")
        self.assertEqual(ok.fields.get("state"), "validated")
        resumed = slicehandoff.run_from_source(self.root, task_file)
        self.assertEqual(resumed.status, "PASS")
        self.assertIn("HANDOFF from", "\n".join(resumed.lines))

    def test_unit_done_advances_queue(self):
        tdir = self.root / "design" / "tasks"
        tdir.mkdir(parents=True, exist_ok=True)
        tf = tdir / "q1.md"
        tf.write_text("# Queue\nunits: [u1, u2]\ndone: []\n", encoding="utf-8")
        f1 = slicehandoff.run_unit_done(self.root, "q1", "")
        self.assertEqual(f1.status, "PASS")
        self.assertEqual(f1.fields.get("completed"), "u1")
        self.assertEqual(f1.fields.get("remaining"), 1)
        f2 = slicehandoff.run_unit_done(self.root, "q1", "")
        self.assertEqual(f2.fields.get("remaining"), 0)

    def test_commit_refuses_without_fresh_gate_and_never_pushes(self):
        target = self.root / "src" / "alpha.py"
        target.write_text("def alpha_fn():\n    return 99\n", encoding="utf-8")
        _git(self.root, "add", "src/alpha.py")
        no_gate = slicecommit.build_commit(self.root, "feat: change", "", "", "")
        self.assertEqual(no_gate.status, "FAIL")
        self.assertEqual(no_gate.fields.get("error"), "no-passing-gate")
        log_dir = self.root / "_logs" / "prove"
        log_dir.mkdir(parents=True, exist_ok=True)
        idx = log_dir / "index.txt"
        idx.write_text("2026-12-24\tPASS\tsum.txt\tall green\n", encoding="utf-8")
        future = target.stat().st_mtime + 5.0
        os.utime(idx, (future, future))
        ok = slicecommit.build_commit(self.root, "feat: verified change", "", "", "")
        self.assertEqual(ok.status, "PASS", ok.lines)
        self.assertIn("never pushes", "\n".join(ok.lines))

    def test_commit_allows_gate_skipped_trailer_and_refuses_main(self):
        main = make_tree()
        (main / "src" / "alpha.py").write_text("def alpha_fn():\n    return 7\n", encoding="utf-8")
        _git(main, "add", "src/alpha.py")
        refused = slicecommit.build_commit(main, "feat: bad", "", "doc only", "")
        self.assertEqual(refused.status, "FAIL")
        self.assertEqual(refused.fields.get("error"), "protected-branch")
        (self.root / "src" / "beta.py").write_text("def gamma_fn():\n    return 4\n", encoding="utf-8")
        _git(self.root, "add", "src/beta.py")
        ok = slicecommit.build_commit(self.root, "docs: note", "", "docs only", "")
        self.assertEqual(ok.status, "PASS", ok.lines)
        msg = subprocess.run(["git", "-C", str(self.root), "log", "-1", "--pretty=%B"], capture_output=True, text=True).stdout
        self.assertIn("Gate-Skipped: docs only", msg)


if __name__ == "__main__":
    unittest.main()
