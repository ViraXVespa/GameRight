from __future__ import annotations
from checksnamedstateskit import *  # noqa: F401,F403
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from checksnamedstateskit import GIT_ENV, WORKFLOWS, extract_run_block, git


class ReleaseTagSpecimens(unittest.TestCase):
    """X6: the release-tag step's verdict reading, driven."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        tmp = Path(self._tmp.name)
        self.origin = tmp / "origin.git"
        git(tmp, "init", "-q", "--bare", str(self.origin))
        self.repo = tmp / "repo"
        git(tmp, "clone", "-q", str(self.origin), str(self.repo))
        git(self.repo, "checkout", "-q", "-b", "main")
        (self.repo / "a.txt").write_text("a\n", encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-qm", "base")
        git(self.repo, "checkout", "-q", "-b", "side")
        (self.repo / "b.txt").write_text("b\n", encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-qm", "side")
        git(self.repo, "checkout", "-q", "main")
        (self.repo / "c.txt").write_text("c\n", encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-qm", "main work")
        git(self.repo, "merge", "-q", "--no-ff", "side",
            "-m", "Merge pull request #1 from x/side")
        self.merge_sha = git(self.repo, "rev-parse", "HEAD")
        git(self.repo, "push", "-q", "origin", "main")
        # The check itself is stubbed: the step's subject is
        # how it reads the check's output, not the check.
        stub = tmp / "bin"
        stub.mkdir()
        python3 = stub / "python3"
        python3.write_text('#!/bin/sh\ncat "$STUB_OUT"\nexit "$STUB_CODE"\n')
        python3.chmod(0o755)
        self.stub = stub
        self.tmp = tmp
        block = extract_run_block(
            (WORKFLOWS / "release-tag.yml").read_text(encoding="utf-8"),
            "Detect the release and place its tag",
        )
        block = re.sub(r"\$\{\{[^}]*\}\}", "123", block)
        self.script = tmp / "step.sh"
        self.script.write_text(block, encoding="utf-8")

    def drive(self, name: str, out_text: str, code: int) -> tuple[int, str]:
        out_file = self.tmp / f"out-{name}.txt"
        out_file.write_text(out_text, encoding="utf-8")
        summary = self.tmp / f"summary-{name}.md"
        env = {
            **os.environ, **GIT_ENV,
            "MERGE_SHA": self.merge_sha,
            "RUNNER_TEMP": str(self.tmp),
            "GITHUB_STEP_SUMMARY": str(summary),
            "PATH": f"{self.stub}:{os.environ['PATH']}",
            "STUB_OUT": str(out_file),
            "STUB_CODE": str(code),
        }
        proc = subprocess.run(
            ["bash", "-e", str(self.script)], cwd=self.repo, env=env,
            capture_output=True, text=True,
        )
        text = summary.read_text(encoding="utf-8") if summary.exists() else ""
        return proc.returncode, text

    def test_a_crash_is_a_named_failure_not_a_non_release(self):
        rc, summary = self.drive(
            "crash", "Traceback (most recent call last):\nRuntimeError: boom\n", 1
        )
        self.assertNotEqual(rc, 0)
        self.assertIn("no verdict", summary)

    def test_a_verdictless_failure_is_a_named_failure(self):
        rc, summary = self.drive(
            "refused", "the entry refused\nRESULT FAIL action=check\n", 1
        )
        self.assertNotEqual(rc, 0)
        self.assertIn("no verdict", summary)

    def test_a_failing_release_verdict_fails(self):
        rc, _ = self.drive(
            "releasefail",
            "problem: x\nRESULT FAIL action=check mode=release version=0.3.5 ships=no\n",
            1,
        )
        self.assertNotEqual(rc, 0)

    def test_a_passing_non_release_verdict_reads_not_a_release(self):
        rc, summary = self.drive(
            "nonrelease",
            "change set ok (entry)\n"
            "RESULT PASS action=check mode=entry derivation=pooled\n",
            0,
        )
        self.assertEqual(rc, 0)
        self.assertIn("not a release PR", summary)

    def test_a_passing_release_verdict_places_its_tag(self):
        rc, _ = self.drive(
            "releasepass",
            "change set ok (release)\n"
            "RESULT PASS action=check mode=release derivation=pooled "
            "version=9.9.9 ships=yes\n",
            0,
        )
        self.assertEqual(rc, 0)
        tags = git(self.tmp, f"--git-dir={self.origin}", "tag", "-l")
        self.assertIn("v9.9.9", tags)


if __name__ == "__main__":
    unittest.main()
