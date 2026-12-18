"""Specimens for the watch-reconcile install (issue #1194).

The ruling killed the version literal: the workflow's run
resolves the latest published build at run time and installs
that, and the Author's amendment cache-checks the install —
a run whose published build has not moved proceeds on the
cached environment and pays a metadata read, not a download.

Two kinds of specimen stand here:

- The workflow's form, read as text: no version literal
  stands anywhere in it (the one `gameright==` takes the
  resolved value, never a written version); the resolve
  step reads the registry's version metadata; the cached
  environment's record and the cache keys carry their
  denominated names.
- The install step's own shell, extracted from the workflow
  and driven against a shimmed `python3` whose venv plants
  a recording pip: a run record whose cached version
  matches the resolved latest installs nothing; a record
  that differs installs the resolved build and updates the
  record; a cold run (no cached environment at all)
  installs and records. The resolve step itself performs a
  live registry read, so the specimens drive the decision
  step through its own input seam — the resolved value,
  carried in the step's environment exactly as the
  workflow carries it.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "watch-reconcile.yml"

LATEST = "9.9.9"
OLDER = "9.9.8"

PYTHON3_SHIM = """#!/bin/sh
if [ "$1" = "-m" ] && [ "$2" = "venv" ]; then
  dir="$3"
  mkdir -p "$dir/bin"
  printf '%s\\n' '#!/bin/sh' 'echo "$@" >> "$PIP_LOG"' > "$dir/bin/python"
  printf '%s\\n' '#!/bin/sh' 'exit 0' > "$dir/bin/gameright"
  chmod +x "$dir/bin/python" "$dir/bin/gameright"
  exit 0
fi
exec "$REAL_PYTHON3" "$@"
"""


def extract_run_block(text: str, step_name: str) -> str:
    """One step's ``run: |`` block from a workflow, dedented
    (the extraction form of tests/test_checks_named_states)."""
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


def plant_cached_venv(work: Path, version: str) -> Path:
    """A cached environment as a restore would leave it: a
    bin/gameright that answers, and the version record."""
    venv = work / "watch-actions" / "venv"
    (venv / "bin").mkdir(parents=True)
    gameright = venv / "bin" / "gameright"
    gameright.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    gameright.chmod(0o755)
    (venv / "gameright-version.txt").write_text(
        version + "\n", encoding="utf-8"
    )
    return venv


class WorkflowForm(unittest.TestCase):
    """The workflow's text carries the denominated form."""

    def setUp(self):
        self.text = WORKFLOW.read_text(encoding="utf-8")

    def test_no_version_literal_stands(self):
        self.assertIsNone(
            re.search(r"gameright==\d", self.text),
            "a version literal stands in the watch-reconcile workflow",
        )
        self.assertIsNone(
            re.search(r"gameright==[\"']?\d", self.text),
        )

    def test_the_install_takes_the_resolved_value(self):
        self.assertIn('gameright==$LATEST_PUBLISHED', self.text)
        self.assertIn(
            "LATEST_PUBLISHED: ${{ steps.published.outputs.version }}",
            self.text,
        )

    def test_the_resolve_reads_the_version_metadata(self):
        block = extract_run_block(
            self.text, "Resolve the latest published build"
        )
        self.assertIn("https://pypi.org/pypi/gameright/json", block)
        self.assertIn('["info"]["version"]', block)

    def test_the_record_and_cache_forms_stand(self):
        self.assertIn("gameright-version.txt", self.text)
        self.assertIn("watch-env-", self.text)
        self.assertIn("build.txt", self.text)


class InstallStepSpecimens(unittest.TestCase):
    """The install step's shell, driven over planted caches."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        tmp = Path(self._tmp.name)
        self.work = tmp / "runner-temp"
        self.work.mkdir()
        self.shims = tmp / "shims"
        self.shims.mkdir()
        shim = self.shims / "python3"
        shim.write_text(PYTHON3_SHIM, encoding="utf-8")
        shim.chmod(0o755)
        self.pip_log = tmp / "pip.log"
        self.gh_path = tmp / "gh-path"
        self.gh_path.write_text("", encoding="utf-8")
        self.summary = tmp / "summary"
        self.summary.write_text("", encoding="utf-8")
        self.block = extract_run_block(
            WORKFLOW.read_text(encoding="utf-8"),
            "Install the watcher machinery from the published build",
        )

    def drive(self) -> subprocess.CompletedProcess:
        env = {
            **os.environ,
            "PATH": str(self.shims) + os.pathsep + os.environ["PATH"],
            "REAL_PYTHON3": sys.executable,
            "PIP_LOG": str(self.pip_log),
            "RUNNER_TEMP": str(self.work),
            "GITHUB_PATH": str(self.gh_path),
            "GITHUB_STEP_SUMMARY": str(self.summary),
            "LATEST_PUBLISHED": LATEST,
        }
        return subprocess.run(
            ["bash", "-eo", "pipefail", "-c", self.block],
            env=env, capture_output=True, text=True,
        )

    def record(self) -> str:
        return (
            self.work / "watch-actions" / "venv" / "gameright-version.txt"
        ).read_text(encoding="utf-8").strip()

    def build_record(self) -> str:
        return (self.work / "watch-actions" / "build.txt").read_text(
            encoding="utf-8"
        ).strip()

    def test_match_installs_nothing(self):
        plant_cached_venv(self.work, LATEST)
        proc = self.drive()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertFalse(
            self.pip_log.exists(),
            "a matching run paid a download: " + proc.stdout,
        )
        self.assertIn("has not moved", proc.stdout)
        self.assertEqual(self.record(), LATEST)
        self.assertEqual(self.build_record(), f"gameright {LATEST}")
        self.assertIn(
            f"- watch machinery: gameright {LATEST}",
            self.summary.read_text(encoding="utf-8"),
        )

    def test_mismatch_installs_and_updates_the_record(self):
        plant_cached_venv(self.work, OLDER)
        proc = self.drive()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertTrue(self.pip_log.exists(), "no install ran")
        self.assertIn(
            f"-m pip install --quiet gameright=={LATEST}",
            self.pip_log.read_text(encoding="utf-8"),
        )
        self.assertIn("installed", proc.stdout)
        self.assertEqual(self.record(), LATEST)
        self.assertEqual(self.build_record(), f"gameright {LATEST}")

    def test_cold_run_installs_and_records(self):
        proc = self.drive()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn(
            f"-m pip install --quiet gameright=={LATEST}",
            self.pip_log.read_text(encoding="utf-8"),
        )
        self.assertEqual(self.record(), LATEST)
        self.assertEqual(self.build_record(), f"gameright {LATEST}")


if __name__ == "__main__":
    unittest.main()
