"""The benchmark recorder's environment contract (benchmarks/runner/record.py).

The recorded environment must match the run's arm: WITHOUT requires a
verified absence of both surfaces; the with arms require the CLI
present and the MCP surface verified — with one honest exception,
env_mcp "unavailable", for runtimes that cannot attach MCP servers
to agent sessions at all. These tests pin the accept/refuse matrix
and the summary's flagging of unavailable runs. The recorder is
driven as a module with its results/summary paths redirected to a
temp directory; the real results record is never touched.
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
RECORD_PY = ROOT / "benchmarks" / "runner" / "record.py"


def _load_record():
    spec = importlib.util.spec_from_file_location("benchmark_record",
                                                  RECORD_PY)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _run_argv(arm: str, env_cli: str, env_mcp: str, run: int = 1) -> list:
    return [
        "add", "--kind", "run", "--subject", "test-subject",
        "--arm", arm, "--run", str(run), "--prompt", "a",
        "--agent-id", "agent-1", "--model", "test-model",
        "--input-tokens", "100", "--output-tokens", "10",
        "--tool-calls", "3", "--turns", "2", "--success", "yes",
        "--gameright-version", "0.1.1", "--prompt-sha256", "abc123",
        "--env-cli", env_cli, "--env-mcp", env_mcp,
    ]


class BenchmarkRecordTests(unittest.TestCase):
    def setUp(self):
        self.record = _load_record()
        self.tmp = tempfile.TemporaryDirectory()
        tmp = Path(self.tmp.name)
        self.results = tmp / "results.jsonl"
        self.summary = tmp / "SUMMARY.md"
        self._real = (self.record.RESULTS, self.record.SUMMARY)
        self.record.RESULTS = self.results
        self.record.SUMMARY = self.summary

    def tearDown(self):
        self.record.RESULTS, self.record.SUMMARY = self._real
        self.tmp.cleanup()

    def _main(self, argv: list) -> int:
        with mock.patch.object(sys, "argv", ["record.py"] + argv):
            with contextlib.redirect_stderr(io.StringIO()):
                return self.record.main()

    def _add(self, argv: list) -> int:
        with contextlib.redirect_stdout(io.StringIO()):
            return self._main(argv)

    def _rows(self) -> list:
        if not self.results.is_file():
            return []
        return [json.loads(line)
                for line in self.results.read_text().splitlines() if line]

    def test_with_arm_unavailable_accepted(self):
        self.assertEqual(
            self._add(_run_argv("with-simple", "present", "unavailable")), 0)
        rows = self._rows()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["env_mcp"], "unavailable")

    def test_with_arm_verified_accepted(self):
        self.assertEqual(
            self._add(_run_argv("with-full", "present", "verified")), 0)
        self.assertEqual(self._rows()[0]["env_mcp"], "verified")

    def test_with_arm_absent_refused(self):
        with self.assertRaises(SystemExit):
            self._add(_run_argv("with-simple", "present", "absent"))
        self.assertEqual(self._rows(), [])

    def test_without_arm_unavailable_refused(self):
        with self.assertRaises(SystemExit):
            self._add(_run_argv("without", "absent", "unavailable"))
        self.assertEqual(self._rows(), [])

    def test_without_arm_absent_accepted(self):
        self.assertEqual(
            self._add(_run_argv("without", "absent", "absent")), 0)
        self.assertEqual(len(self._rows()), 1)

    def test_summary_flags_unavailable_run(self):
        self._add(_run_argv("without", "absent", "absent", run=1))
        self._add(_run_argv("with-simple", "present", "unavailable", run=1))
        self._add(["render"])
        text = self.summary.read_text(encoding="utf-8")
        # Standing note in the header…
        self.assertIn("MCP-unavailable runs present", text)
        self.assertIn("measure the CLI surface only", text)
        self.assertIn("still owed", text)
        # …and the per-run flag.
        self.assertIn("- † with-simple run 1", text)

    def test_summary_quiet_without_unavailable_runs(self):
        self._add(_run_argv("with-simple", "present", "verified", run=1))
        self._add(["render"])
        text = self.summary.read_text(encoding="utf-8")
        self.assertNotIn("MCP-unavailable", text)


if __name__ == "__main__":
    unittest.main()
