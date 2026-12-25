"""Specimens for the checks that could not say no (issue #1013).

Three checks wore green in states that were not measurements.
Each cure states its states — crash, evasion, and
not-applicable are named states, never the green of a pass —
and each specimen here drives the check's own shipped form
into its specimen state and reads the state it reports:

- X6, release-tag: the step's own shell, extracted from the
  workflow and run against a stubbed changelog check — a
  crash (no RESULT line) and a verdict-less failure read as
  the check's own named failure, never "not a release PR";
  a passing non-release verdict still reads not-a-release;
  a passing release verdict still places its tag.
- X13, watch-reconcile: the driver extracted from its
  workflow heredoc — an evaluation that raises leaves a
  named failure state in the driver's own record and a
  nonzero exit, and the run still evaluates the other PRs.
- X14, changelog push audit: the workflow carries no gate on
  the head commit's message, and the check the audit runs,
  driven over a push whose head message spells "Merge pull
  request #" without its entry, fails on the pushed tree's
  changelog state; the same spelled push carrying its entry
  passes.
"""
from __future__ import annotations

import importlib.util
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github" / "workflows"

GIT_ENV = {
    "GIT_AUTHOR_NAME": "Marty (Muse for Vira)",
    "GIT_AUTHOR_EMAIL": "muse@viraxvespa.local",
    "GIT_COMMITTER_NAME": "Marty (Muse for Vira)",
    "GIT_COMMITTER_EMAIL": "muse@viraxvespa.local",
}


def git(cwd: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", *args], cwd=cwd, env={**os.environ, **GIT_ENV},
        check=True, capture_output=True, text=True,
    )
    return proc.stdout.strip()


def extract_run_block(text: str, step_name: str) -> str:
    """One step's ``run: |`` block from a workflow, dedented."""
    lines = text.splitlines()
    start = next(
        i for i, ln in enumerate(lines) if ln.strip() == f"- name: {step_name}"
    )
    for j in range(start, len(lines)):
        if lines[j].strip().startswith("run: |"):
            indent = len(lines[j]) - len(lines[j].lstrip())
            block = []
            for k in range(j + 1, len(lines)):
                ln = lines[k]
                if ln.strip() and (len(ln) - len(ln.lstrip())) <= indent:
                    break
                block.append(ln)
            base = min(len(ln) - len(ln.lstrip()) for ln in block if ln.strip())
            return "\n".join(
                ln[base:] if ln.strip() else "" for ln in block
            ) + "\n"
    raise AssertionError(f"step {step_name!r} has no run block")


def extract_driver(text: str) -> str:
    """The watch driver program from its workflow heredoc."""
    match = re.search(r"<<'DRIVER_EOF'\n(.*?)\n\s*DRIVER_EOF", text, re.S)
    assert match, "the watch-reconcile workflow carries no driver heredoc"
    body = match.group(1)
    base = min(len(ln) - len(ln.lstrip()) for ln in body.splitlines() if ln.strip())
    return "\n".join(
        ln[base:] if ln.strip() else "" for ln in body.splitlines()
    ) + "\n"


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


class WatchDriverSpecimens(unittest.TestCase):
    """X13: the watch driver's exit carries its outcome."""

    def load_driver(self, tmp: Path):
        os.environ.update({
            "REPO": "ViraXVespa/GameRight",
            "EVENT_NAME": "push",
            "WATCH_DESTINATION": "specimen",
            "RUNNER_TEMP": str(tmp),
            "GITHUB_STEP_SUMMARY": str(tmp / "summary.md"),
            "DISPATCH_PR": "",
        })
        path = tmp / "watch_driver.py"
        path.write_text(
            extract_driver(
                (WORKFLOWS / "watch-reconcile.yml").read_text(encoding="utf-8")
            ),
            encoding="utf-8",
        )
        spec = importlib.util.spec_from_file_location(f"driver_{tmp.name}", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def drive(self, raising: set[int]) -> tuple[int, str, list[int]]:
        with tempfile.TemporaryDirectory() as tmp:
            module = self.load_driver(Path(tmp))
            seen: list[int] = []

            def evaluate(pr: int) -> None:
                seen.append(pr)
                if pr in raising:
                    raise RuntimeError("boom")

            module.open_prs = lambda: [1, 2]
            module.evaluate = evaluate
            rc = module.main()
            log = (Path(tmp) / "watch-actions" / "driver.log").read_text(
                encoding="utf-8"
            )
        return rc, log, seen

    def test_a_raised_evaluation_is_a_named_failure_state(self):
        rc, log, seen = self.drive({1})
        self.assertEqual(rc, 1)
        self.assertIn("driver outcome: failed", log)
        # One PR never ends the run: the other still evaluated.
        self.assertEqual(seen, [1, 2])

    def test_a_clean_run_returns_zero_and_names_it(self):
        rc, log, seen = self.drive(set())
        self.assertEqual(rc, 0)
        self.assertIn("driver outcome: ok", log)
        self.assertEqual(seen, [1, 2])


CHANGELOG_TEXT = (
    "# Changelog\n\nPlain semver, this repo's own cadence.\n\n"
    "## 0.1.0 — 2026-12-07\n\nFoundation scaffold.\n"
)
ENTRY = "bump: patch\nship: no\nkind: fixed\n\nA small internal fix.\n"
SPELLED = "Merge pull request #999 from evader/branch"


class PushAuditSpecimens(unittest.TestCase):
    """X14: the audit judges the pushed tree, not the message."""

    def test_the_workflow_carries_no_message_keyed_gate(self):
        text = (WORKFLOWS / "changelog-audit.yml").read_text(encoding="utf-8")
        self.assertNotIn("head_commit", text)
        self.assertNotIn("startsWith", text)
        self.assertIn("--range", text)

    def build_push(self, tmp: Path, with_entry: bool) -> tuple[str, str]:
        repo = tmp / "repo"
        (repo / "changelog" / "unreleased").mkdir(parents=True)
        (repo / "src" / "wdbtools").mkdir(parents=True)
        (repo / "CHANGELOG.md").write_text(CHANGELOG_TEXT, encoding="utf-8")
        (repo / "changelog" / "unreleased" / ".gitkeep").write_text(
            "", encoding="utf-8"
        )
        (repo / "src" / "wdbtools" / "__init__.py").write_text(
            '"""Tools."""\n\n__version__ = "0.1.0"\n', encoding="utf-8"
        )
        (repo / "pyproject.toml").write_text(
            '[project]\nname = "wdbtools"\nversion = "0.1.0"\n',
            encoding="utf-8",
        )
        git(repo, "init", "-q", "-b", "main", ".")
        git(repo, "add", "-A")
        git(repo, "commit", "-qm", "Foundation")
        base = git(repo, "rev-parse", "HEAD")
        (repo / "src" / "wdbtools" / "core.py").write_text(
            "VALUE = 1\n", encoding="utf-8"
        )
        if with_entry:
            (repo / "changelog" / "unreleased" / "0.1.1-evader.md").write_text(
                ENTRY, encoding="utf-8"
            )
        git(repo, "add", "-A")
        git(repo, "commit", "-qm", SPELLED)
        head = git(repo, "rev-parse", "HEAD")
        return base, head

    def audit(self, repo: Path, base: str, head: str) -> int:
        env = {
            **os.environ,
            "PYTHONPATH": str(ROOT / "packages" / "gameright-core" / "src"),
        }
        proc = subprocess.run(
            [sys.executable, "-m", "gameright", "doc", "changelog", "check",
             "--range", f"{base}..{head}", "--base-ref", base],
            cwd=repo, env=env, capture_output=True, text=True,
        )
        return proc.returncode

    def test_a_spelled_merge_message_without_its_entry_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            base, head = self.build_push(Path(tmp), with_entry=False)
            self.assertEqual(self.audit(Path(tmp) / "repo", base, head), 1)

    def test_the_same_spelled_push_with_its_entry_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            base, head = self.build_push(Path(tmp), with_entry=True)
            self.assertEqual(self.audit(Path(tmp) / "repo", base, head), 0)


if __name__ == "__main__":
    unittest.main()
