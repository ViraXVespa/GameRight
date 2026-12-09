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


def _setup_argv(tier: str, input_tokens: int, output_tokens: int,
                version: str = "0.1.1") -> list:
    return [
        "add", "--kind", "setup", "--subject", "test-subject",
        "--tier", tier, "--agent-id", "agent-1", "--model", "test-model",
        "--input-tokens", str(input_tokens),
        "--output-tokens", str(output_tokens),
        "--tool-calls", "5", "--gameright-version", version,
        "--prompt-sha256", "abc123",
    ]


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

    def test_summary_reports_input_output_split(self):
        # The headline keeps the total; the input/output split rides
        # beside it — in the setup-cost line and in the per-arm rows,
        # over the same successful-run population as the total median.
        self._add(_setup_argv("simple", 1000, 200))
        self._add(_run_argv("without", "absent", "absent", run=1))
        self._add(["render"])
        text = self.summary.read_text(encoding="utf-8")
        self.assertIn("simple: 1,200 (input 1,000 · output 200)", text)
        self.assertIn("Median input tokens (successful runs)", text)
        self.assertIn("Median output tokens (successful runs)", text)
        self.assertIn("| without | 1 | 1 | 110 | 100 | 10 |", text)

    def test_summary_setup_medians_never_blend_versions(self):
        # One stale session at 0.1.1 and three at 0.1.6: the current
        # line is the median over the 0.1.6 sessions alone, the 0.1.1
        # session renders as its own labelled historical line, and
        # the blended median (2,500) appears nowhere.
        self._add(_setup_argv("simple", 1000, 200, version="0.1.1"))
        for ins, outs in ((1900, 100), (2900, 100), (3900, 100)):
            self._add(_setup_argv("simple", ins, outs, version="0.1.6"))
        self._add(["render"])
        text = self.summary.read_text(encoding="utf-8")
        self.assertIn(
            "GameRight 0.1.6 (current): simple: 3,000 "
            "(input 2,900 · output 100)", text)
        self.assertIn(
            "GameRight 0.1.1 (historical record): simple: 1,200 "
            "(input 1,000 · output 200)", text)
        self.assertIn(
            "Setup sessions per tier: simple — 3 at GameRight 0.1.6, "
            "1 at GameRight 0.1.1", text)
        self.assertNotIn("simple: 2,500", text)

    def _boot_argv(self, arm: str, env_cli: str, env_mcp: str,
                   run: int = 1, battery: bool = True) -> list:
        argv = [
            "add", "--kind", "run", "--subject", "attrs-boot",
            "--arm", arm, "--run", str(run), "--prompt", "a",
            "--agent-id", "agent-1", "--model", "test-model",
            "--input-tokens", "100", "--output-tokens", "10",
            "--tool-calls", "3", "--success", "yes",
            "--gameright-version", "0.1.6", "--prompt-sha256", "abc123",
            "--env-cli", env_cli, "--env-mcp", env_mcp,
        ]
        if battery:
            argv += ["--battery", "boot-context"]
        return argv

    def test_boot_battery_rows_accepted(self):
        self.assertEqual(
            self._add(self._boot_argv("without", "absent", "absent")), 0)
        self.assertEqual(
            self._add(self._boot_argv("with-boot", "present",
                                      "unavailable")), 0)
        rows = self._rows()
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[1]["battery"], "boot-context")
        self.assertEqual(rows[1]["arm"], "with-boot")

    def test_boot_arm_without_battery_refused(self):
        with self.assertRaises(SystemExit):
            self._add(self._boot_argv("with-boot", "present",
                                      "unavailable", battery=False))
        self.assertEqual(self._rows(), [])

    def test_battery_on_job_arm_refused(self):
        with self.assertRaises(SystemExit):
            self._add(self._boot_argv("with-simple", "present",
                                      "verified"))
        self.assertEqual(self._rows(), [])

    def test_boot_summary_renders_per_run_and_direction(self):
        for run in (1, 2, 3):
            self._add(self._boot_argv("without", "absent", "absent",
                                      run=run))
            self._add(self._boot_argv("with-boot", "present",
                                      "unavailable", run=run))
        self._add(["render"])
        text = self.summary.read_text(encoding="utf-8")
        self.assertIn("## attrs-boot", text)
        self.assertIn("Boot-context battery", text)
        self.assertIn("| with-boot † | 1 |", text)
        # Equal medians here (identical fixture numbers) — the
        # direction line states it plainly rather than spinning.
        self.assertIn("the two medians are equal", text)

    def test_negative_token_counts_refused(self):
        for field in ("--input-tokens", "--output-tokens"):
            argv = _run_argv("without", "absent", "absent")
            argv[argv.index(field) + 1] = "-500"
            with self.assertRaises(SystemExit):
                self._add(argv)
        argv = _run_argv("without", "absent", "absent") + ["--total-tokens", "-1"]
        with self.assertRaises(SystemExit):
            self._add(argv)
        self.assertEqual(self._rows(), [])

    def test_corrupt_results_line_refused_plainly(self):
        self._add(_run_argv("without", "absent", "absent"))
        with self.results.open("a", encoding="utf-8") as fh:
            fh.write("not json\n")
        with self.assertRaises(SystemExit):
            self._add(["render"])

    def test_non_object_results_line_refused_plainly(self):
        self.results.write_text("5\n", encoding="utf-8")
        with self.assertRaises(SystemExit):
            self._add(["render"])


RUNNER_PY = ROOT / "benchmarks" / "runner" / "runner.py"


def _load_runner():
    spec = importlib.util.spec_from_file_location("benchmark_runner",
                                                  RUNNER_PY)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class BenchmarkRunnerPrepareTests(unittest.TestCase):
    """runner.py prepare reads the golden snapshot record: corrupt
    state refuses in the runner's plain `runner: FAIL` shape."""

    def setUp(self):
        self.runner = _load_runner()
        self.tmp = tempfile.TemporaryDirectory()
        self.work = Path(self.tmp.name)
        golden = (self.work / "open-rpg-guard" / "golden" / "simple")
        golden.mkdir(parents=True)
        (golden / "project.godot").write_text("", encoding="utf-8")
        self.record = (self.work / "open-rpg-guard" / "golden"
                       / "simple.json")

    def tearDown(self):
        self.tmp.cleanup()

    def _prepare(self) -> int:
        args = unittest.mock.Mock()
        args.subject = "open-rpg-guard"
        args.arm = "with-simple"
        args.dest = str(self.work / "dest")
        args.work_root = self.work
        with contextlib.redirect_stdout(io.StringIO()):
            return self.runner.cmd_prepare(args)

    def test_corrupt_snapshot_record_refused_plainly(self):
        self.record.write_text("not json {", encoding="utf-8")
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            args = unittest.mock.Mock()
            args.subject = "open-rpg-guard"
            args.arm = "with-simple"
            args.dest = str(self.work / "dest")
            args.work_root = self.work
            code = self.runner.cmd_prepare(args)
        self.assertEqual(code, 1)
        self.assertIn("runner: FAIL", stream.getvalue())
        self.assertIn("not readable JSON", stream.getvalue())

    def test_valid_snapshot_record_prepares(self):
        self.record.write_text('{"arena_path": "a/b.tscn"}',
                               encoding="utf-8")
        self.assertEqual(self._prepare(), 0)
        self.assertTrue((self.work / "dest" / "project.godot").is_file())


if __name__ == "__main__":
    unittest.main()
