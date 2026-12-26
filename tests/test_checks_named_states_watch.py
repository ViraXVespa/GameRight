from __future__ import annotations
from checksnamedstateskit import *  # noqa: F401,F403
import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from checksnamedstateskit import ROOT, WORKFLOWS, extract_driver, git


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
