"""The benchmark recorder's environment contract (benchmarks/runner/record.py).

The recorded environment must match the run's arm: WITHOUT requires a
verified absence of both surfaces; the with arms require the CLI
present and the MCP surface verified — with one honest exception,
env_mcp "unavailable", for runtimes with no MCP attach mechanism
at all. "Verified" is the corrected bar (#188 ruling, 2026-12-13):
the server attached to the session, its tools discoverable in the
session's MCP catalog, and calls dispatched by the harness to the
server with a successful round-trip as evidence — no
schema-in-function-list clause. A verified row names its attach
mechanism (--env-mcp-mechanism, required with verified, refused
otherwise); mechanisms are disclosed, never silently pooled. A
verified row also carries the attach evidence itself
(--env-mcp-evidence, issue #480): the bundle `runner.py check-env`
produces by probing the server (mcpprobe.py), so the record holds
the evidence, not the operator's assertion. Every new row also
names the host's Godot version (--env-godot, required — the
owner's ruling, 2026-12-13: the version is a recorded fact read
from the host at run time, never a version the suite staged);
rows predating the field render with no version clause invented
for them. These tests pin the
accept/refuse matrix, the mechanism and evidence recording, the
summary's flagging of unavailable runs, and check-env's evidence
production against the tree's own `gameright doc mcp`. The
recorder is driven as a module with its results/summary paths
redirected to a temp directory; the real results record is never
touched.
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import shutil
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
                version: str = "0.1.1",
                instrument: str = "test-instrument",
                godot: str = "4.7.2.stable.test") -> list:
    return [
        "add", "--kind", "setup", "--subject", "test-subject",
        "--tier", tier, "--agent-id", "agent-1", "--model", "test-model",
        "--input-tokens", str(input_tokens),
        "--output-tokens", str(output_tokens),
        "--tool-calls", "5", "--gameright-version", version,
        "--env-godot", godot,
        "--instrument", instrument,
        "--prompt-sha256", "abc123",
    ]


def _evidence_json(mechanism: str = "catalog-dispatch") -> str:
    """A canned attach-evidence bundle in check-env's shape
    (mcpprobe.probe_mcp's fields), naming the given mechanism."""
    return json.dumps({
        "server_command": "gameright doc mcp",
        "server_name": "gameright",
        "server_version": "0.1.1",
        "protocol_version": "2024-11-05",
        "catalog_count": 96,
        "surface_shape": "flat",
        "call_tool": "gameright_doc_changelog",
        "call_arguments": {"action": "check"},
        "call_result": "RESULT PASS action=check mode=local entries=1",
        "call_result_sha256": "0" * 64,
        "call_result_bytes": 83,
        "mechanism": mechanism,
    }, sort_keys=True)


def _run_argv(arm: str, env_cli: str, env_mcp: str, run: int = 1,
              version: str = "0.1.1", input_tokens: int = 100,
              output_tokens: int = 10,
              instrument: str = "test-instrument",
              godot: str = "4.7.2.stable.test",
              mechanism: str | None = "catalog-dispatch") -> list:
    argv = [
        "add", "--kind", "run", "--subject", "test-subject",
        "--arm", arm, "--run", str(run), "--prompt", "a",
        "--agent-id", "agent-1", "--model", "test-model",
        "--input-tokens", str(input_tokens),
        "--output-tokens", str(output_tokens),
        "--tool-calls", "3", "--turns", "2", "--success", "yes",
        "--gameright-version", version, "--env-godot", godot,
        "--instrument", instrument,
        "--prompt-sha256", "abc123",
        "--env-cli", env_cli, "--env-mcp", env_mcp,
    ]
    if env_mcp == "verified" and mechanism is not None:
        argv += ["--env-mcp-mechanism", mechanism,
                 "--env-mcp-evidence", _evidence_json(mechanism)]
    return argv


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

    def test_verified_without_mechanism_refused(self):
        # A verified row names its attach mechanism — a claim of
        # verification with no mechanism named is not recorded.
        with self.assertRaises(SystemExit):
            self._add(_run_argv("with-full", "present", "verified",
                                mechanism=None))
        self.assertEqual(self._rows(), [])

    def test_mechanism_recorded_on_verified_row(self):
        self.assertEqual(
            self._add(_run_argv("with-full", "present", "verified",
                                mechanism="catalog-dispatch")), 0)
        row = self._rows()[0]
        self.assertEqual(row["env_mcp_mechanism"], "catalog-dispatch")

    def test_mechanism_with_unavailable_refused(self):
        # The mechanism names how a verified attach happened; an
        # unavailable row has no attach to name.
        argv = _run_argv("with-simple", "present", "unavailable")
        argv += ["--env-mcp-mechanism", "catalog-dispatch"]
        with self.assertRaises(SystemExit):
            self._add(argv)
        self.assertEqual(self._rows(), [])

    def test_verified_without_evidence_refused(self):
        # A verified claim with a mechanism but no evidence bundle
        # is the caller's word — the record cannot tell it from a
        # typed flag, so it is not recorded (issue #480).
        argv = _run_argv("with-full", "present", "verified")
        idx = argv.index("--env-mcp-evidence")
        del argv[idx:idx + 2]
        with self.assertRaises(SystemExit):
            self._add(argv)
        self.assertEqual(self._rows(), [])

    def test_evidence_recorded_on_verified_row(self):
        self.assertEqual(
            self._add(_run_argv("with-full", "present", "verified",
                                mechanism="catalog-dispatch")), 0)
        evidence = self._rows()[0]["env_mcp_evidence"]
        self.assertEqual(evidence["server_command"], "gameright doc mcp")
        self.assertEqual(evidence["catalog_count"], 96)
        self.assertEqual(evidence["call_tool"],
                         "gameright_doc_changelog")
        self.assertEqual(evidence["surface_shape"], "flat")
        self.assertEqual(evidence["mechanism"], "catalog-dispatch")
        self.assertIn("call_result_sha256", evidence)

    def test_evidence_without_surface_shape_refused(self):
        # A new bundle names the surface shape it ran against
        # (#524): without it the row would pool across the flat
        # and restored eras. Rows already recorded predate the
        # field and stand; a new add does not.
        bundle = json.loads(_evidence_json())
        del bundle["surface_shape"]
        argv = _run_argv("with-full", "present", "verified",
                         mechanism="catalog-dispatch")
        idx = argv.index("--env-mcp-evidence")
        argv[idx + 1] = json.dumps(bundle, sort_keys=True)
        with self.assertRaises(SystemExit):
            self._add(argv)
        self.assertEqual(self._rows(), [])

    def test_evidence_with_unavailable_refused(self):
        # The evidence evidences a verified attach; an unavailable
        # row has no attach to evidence.
        argv = _run_argv("with-simple", "present", "unavailable")
        argv += ["--env-mcp-evidence", _evidence_json()]
        with self.assertRaises(SystemExit):
            self._add(argv)
        self.assertEqual(self._rows(), [])

    def test_evidence_mechanism_mismatch_refused(self):
        # The bundle and the row must name the same attach —
        # evidence produced under one mechanism cannot be recorded
        # under another's name.
        argv = _run_argv("with-full", "present", "verified",
                         mechanism="stdio direct attach")
        idx = argv.index("--env-mcp-evidence")
        argv[idx + 1] = _evidence_json("catalog-dispatch")
        with self.assertRaises(SystemExit):
            self._add(argv)
        self.assertEqual(self._rows(), [])

    def test_malformed_evidence_refused(self):
        argv = _run_argv("with-full", "present", "verified")
        idx = argv.index("--env-mcp-evidence")
        argv[idx + 1] = "not json"
        with self.assertRaises(SystemExit):
            self._add(argv)
        self.assertEqual(self._rows(), [])

    def test_evidence_without_round_trip_refused(self):
        # A bundle with a catalog but no dispatched call's result
        # evidences at most two of the bar's three legs.
        bundle = json.loads(_evidence_json())
        del bundle["call_result_sha256"]
        argv = _run_argv("with-full", "present", "verified")
        idx = argv.index("--env-mcp-evidence")
        argv[idx + 1] = json.dumps(bundle, sort_keys=True)
        with self.assertRaises(SystemExit):
            self._add(argv)
        self.assertEqual(self._rows(), [])

    def test_summary_names_attach_mechanism(self):
        self._add(_run_argv("without", "absent", "absent", run=1))
        self._add(_run_argv("with-simple", "present", "verified",
                            run=1, mechanism="catalog-dispatch"))
        self._add(["render"])
        text = self.summary.read_text(encoding="utf-8")
        self.assertIn("MCP attach mechanisms", text)
        self.assertIn("with-simple catalog-dispatch", text)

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
        self.assertIn("- † with-simple run 1 (GameRight 0.1.1)", text)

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

    def test_summary_job_medians_never_blend_versions(self):
        # with-full measured at two versions — three runs at 0.1.1
        # (total 800 each) and three at 0.1.6 (total 500 each): the
        # headline row is the 0.1.6 group alone, the 0.1.1 group
        # renders as its own labelled historical line, the blended
        # median (650) appears nowhere, and savings are computed
        # from the headline median, not the blend.
        for run in (1, 2, 3):
            self._add(_run_argv("without", "absent", "absent", run=run,
                                input_tokens=1000, output_tokens=100))
            self._add(_run_argv("with-full", "present", "verified",
                                run=run, version="0.1.1",
                                input_tokens=700, output_tokens=100))
            self._add(_run_argv("with-full", "present", "verified",
                                run=run, version="0.1.6",
                                input_tokens=400, output_tokens=100))
        self._add(["render"])
        text = self.summary.read_text(encoding="utf-8")
        self.assertIn("| with-full | 3 | 3 | 500 | 400 | 100 |", text)
        self.assertNotIn("| with-full | 6 |", text)
        self.assertIn("with-full: GameRight 0.1.6", text)
        self.assertIn(
            "- GameRight 0.1.1 — with-full: 3 runs, 3 succeeded; "
            "median total 800 (input 700 · output 100)", text)
        self.assertIn("| full | 600 | — (no setup measured) |", text)
        self.assertNotIn("650", text)

    def test_summary_job_medians_single_version_unlabelled(self):
        # Each arm measured at exactly one version (different
        # versions per arm is the record's reality, not blending):
        # the render is the plain table, no grouping lines at all.
        for run in (1, 2, 3):
            self._add(_run_argv("without", "absent", "absent", run=run))
            self._add(_run_argv("with-full", "present", "verified",
                                run=run, version="0.1.6"))
        self._add(["render"])
        text = self.summary.read_text(encoding="utf-8")
        self.assertIn("| with-full | 3 | 3 | 110 | 100 | 10 |", text)
        self.assertNotIn("historical record", text)
        self.assertNotIn("grouped per GameRight version", text)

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
                   run: int = 1, battery: bool = True,
                   version: str = "0.1.6", input_tokens: int = 100,
                   output_tokens: int = 10,
                   instrument: str = "test-instrument",
                   godot: str = "4.7.2.stable.test",
                   mechanism: str | None = "catalog-dispatch") -> list:
        argv = [
            "add", "--kind", "run", "--subject", "attrs-boot",
            "--arm", arm, "--run", str(run), "--prompt", "a",
            "--agent-id", "agent-1", "--model", "test-model",
            "--input-tokens", str(input_tokens),
            "--output-tokens", str(output_tokens),
            "--tool-calls", "3", "--success", "yes",
            "--gameright-version", version, "--env-godot", godot,
            "--instrument", instrument,
            "--prompt-sha256", "abc123",
            "--env-cli", env_cli, "--env-mcp", env_mcp,
        ]
        if env_mcp == "verified" and mechanism is not None:
            argv += ["--env-mcp-mechanism", mechanism,
                     "--env-mcp-evidence", _evidence_json(mechanism)]
        if battery:
            argv += ["--battery", "boot-context"]
        return argv

    def test_boot_summary_names_attach_mechanism(self):
        for run in (1, 2, 3):
            self._add(self._boot_argv("without", "absent", "absent",
                                      run=run))
            self._add(self._boot_argv("with-boot", "present",
                                      "verified", run=run,
                                      mechanism="catalog-dispatch"))
        self._add(["render"])
        text = self.summary.read_text(encoding="utf-8")
        self.assertIn("MCP attach mechanisms", text)
        self.assertIn("with-boot catalog-dispatch", text)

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

    def test_boot_summary_medians_never_blend_versions(self):
        # with-boot measured at two versions — three runs at 0.1.1
        # (total 800 each) and three at 0.1.6 (total 500 each): the
        # median table and the direction verdict use the 0.1.6 group
        # alone, the 0.1.1 group renders as its own historical line,
        # and the blended median (650) appears nowhere.
        for run in (1, 2, 3):
            self._add(self._boot_argv("without", "absent", "absent",
                                      run=run, input_tokens=1000,
                                      output_tokens=100))
            self._add(self._boot_argv("with-boot", "present",
                                      "unavailable", run=run,
                                      version="0.1.1",
                                      input_tokens=700,
                                      output_tokens=100))
            self._add(self._boot_argv("with-boot", "present",
                                      "unavailable", run=run,
                                      version="0.1.6",
                                      input_tokens=400,
                                      output_tokens=100))
        self._add(["render"])
        text = self.summary.read_text(encoding="utf-8")
        self.assertIn("| with-boot | 3 | 3 | 500 | 400 | 100 |", text)
        self.assertNotIn("| with-boot | 6 |", text)
        self.assertIn(
            "- GameRight 0.1.1 — with-boot: 3 runs, 3 succeeded; "
            "median total 800 (input 700 · output 100)", text)
        self.assertIn(
            "the with-boot median is 600 tokens LOWER than without",
            text)
        self.assertNotIn("650", text)

    def test_boot_summary_single_version_unlabelled(self):
        for run in (1, 2, 3):
            self._add(self._boot_argv("without", "absent", "absent",
                                      run=run))
            self._add(self._boot_argv("with-boot", "present",
                                      "unavailable", run=run))
        self._add(["render"])
        text = self.summary.read_text(encoding="utf-8")
        self.assertIn("| with-boot | 3 | 3 | 110 | 100 | 10 |", text)
        self.assertNotIn("historical record", text)
        self.assertNotIn("grouped per GameRight version", text)

    def test_instrument_required_on_new_rows(self):
        argv = _run_argv("without", "absent", "absent")
        idx = argv.index("--instrument")
        del argv[idx:idx + 2]
        with self.assertRaises(SystemExit):
            self._add(argv)
        self.assertEqual(self._rows(), [])

    def test_instrument_recorded_on_the_row(self):
        self.assertEqual(
            self._add(_run_argv("without", "absent", "absent",
                                instrument="grok-usage")), 0)
        self.assertEqual(self._rows()[0]["instrument"], "grok-usage")

    def test_env_godot_required_on_new_rows(self):
        # Every kind: a run row and a setup row without the
        # host's Godot version do not record (owner's ruling,
        # 2026-12-13 — the version is a recorded fact on the
        # row, so a row that cannot name it would pool runs
        # across engine builds the summary cannot tell apart).
        for argv in (_run_argv("without", "absent", "absent"),
                     _setup_argv("simple", 100, 10)):
            idx = argv.index("--env-godot")
            del argv[idx:idx + 2]
            with self.assertRaises(SystemExit):
                self._add(argv)
        self.assertEqual(self._rows(), [])

    def test_env_godot_recorded_on_the_row(self):
        self.assertEqual(
            self._add(_run_argv(
                "without", "absent", "absent",
                godot="4.7.2.stable.steam.ed1daf0bf")), 0)
        self.assertEqual(self._rows()[0]["env_godot"],
                         "4.7.2.stable.steam.ed1daf0bf")
        self.assertEqual(
            self._add(_setup_argv("simple", 100, 10,
                                  godot="4.7.2.stable.official.abc1234")),
            0)
        self.assertEqual(self._rows()[1]["env_godot"],
                         "4.7.2.stable.official.abc1234")

    def test_summary_names_godot_versions(self):
        # Two arms recorded under two different host builds:
        # the summary names each arm's version apart — versions
        # are disclosed per row, never silently pooled.
        for run in (1, 2, 3):
            self._add(_run_argv("without", "absent", "absent", run=run,
                                godot="4.7.2.stable.steam.ed1daf0bf"))
            self._add(_run_argv("with-simple", "present", "unavailable",
                                run=run,
                                godot="4.7.2.stable.official.abc1234"))
        self._add(["render"])
        text = self.summary.read_text(encoding="utf-8")
        self.assertIn(
            "Godot versions (named per row, not pooled): "
            "without 4.7.2.stable.steam.ed1daf0bf, "
            "with-simple 4.7.2.stable.official.abc1234.", text)

    def test_boot_summary_names_godot_version(self):
        for run in (1, 2, 3):
            self._add(self._boot_argv("without", "absent", "absent",
                                      run=run))
            self._add(self._boot_argv("with-boot", "present",
                                      "unavailable", run=run))
        self._add(["render"])
        text = self.summary.read_text(encoding="utf-8")
        self.assertIn(
            "Godot versions (named per row, not pooled): "
            "without 4.7.2.stable.test, "
            "with-boot 4.7.2.stable.test.", text)

    def test_old_shape_row_renders_without_godot_clause(self):
        # A row recorded before the field existed: written to
        # the record directly, with no env_godot key. It renders
        # as it always did — the field's absence is a fact about
        # the row, and no clause is invented for it.
        row = {
            "kind": "run", "subject": "attrs-boot",
            "arm": "without", "battery": "boot-context", "run": 1,
            "prompt": "a", "agent_id": "agent-old", "model": "m",
            "input_tokens": 100, "output_tokens": 10,
            "total_tokens": 110, "tool_calls": 3, "turns": 2,
            "duration_seconds": None, "success": True,
            "gameright_version": "0.1.6", "prompt_sha256": "abc123",
            "env_cli": "absent", "env_mcp": "absent",
            "drift": "none", "date": "2026-12-09", "notes": "",
        }
        self.results.write_text(json.dumps(row, sort_keys=True) + "\n",
                                encoding="utf-8")
        self._add(["render"])
        text = self.summary.read_text(encoding="utf-8")
        self.assertIn("| without | 1 | agent-ol | 100 | 10 | 110 "
                      "| yes |", text)
        self.assertNotIn("Godot versions", text)

    def test_summary_does_not_pool_two_instruments(self):
        # Same version, one arm, two counters: three runs at total
        # 100 and three at total 1,000. A pooled median would be 550.
        # The summary names both counters and does not print 550.
        for run in (1, 2, 3):
            self._add(_run_argv("without", "absent", "absent", run=run,
                                input_tokens=90, output_tokens=10,
                                instrument="counter-a"))
            self._add(_run_argv("without", "absent", "absent", run=run,
                                input_tokens=900, output_tokens=100,
                                instrument="counter-b"))
        self._add(["render"])
        text = self.summary.read_text(encoding="utf-8")
        self.assertNotIn("550", text)
        self.assertIn("counter-a", text)
        self.assertIn("counter-b", text)
        self.assertIn("token instruments are not pooled", text)
        self.assertIn("| without [counter-a] | 3 | 3 | 100 |", text)
        self.assertIn("| without [counter-b] | 3 | 3 | 1,000 |", text)

    def test_boot_summary_does_not_pool_two_instruments(self):
        for run in (1, 2, 3):
            self._add(self._boot_argv(
                "without", "absent", "absent", run=run,
                input_tokens=90, output_tokens=10,
                instrument="counter-a"))
            self._add(self._boot_argv(
                "with-boot", "present", "unavailable", run=run,
                input_tokens=90, output_tokens=10,
                instrument="counter-a"))
            self._add(self._boot_argv(
                "with-boot", "present", "unavailable", run=run,
                input_tokens=900, output_tokens=100,
                instrument="counter-b"))
        self._add(["render"])
        text = self.summary.read_text(encoding="utf-8")
        self.assertNotIn("550", text)
        self.assertIn("not pooled", text)
        self.assertNotIn("LOWER", text)
        self.assertNotIn("HIGHER", text)
        self.assertIn("| with-boot [counter-a] | 3 | 3 | 100 |", text)
        self.assertIn("| with-boot [counter-b] | 3 | 3 | 1,000 |", text)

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


class BenchmarkRunnerWorkRootTests(unittest.TestCase):
    """The suite's work area is repo-defined (owner's architecture
    ruling, 2026-12-13): the default root is benchmarks/work/ under
    the repo root, derived from the runner's own location — never a
    home-directory folder. The env override still wins."""

    def setUp(self):
        self.runner = _load_runner()

    def test_default_work_root_is_under_the_repo_root(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            root = self.runner.default_work_root()
        self.assertEqual(root, ROOT / "benchmarks" / "work")

    def test_env_override_wins(self):
        with mock.patch.dict(os.environ,
                             {"GAMERIGHT_BENCH_WORK": "/somewhere/else"}):
            self.assertEqual(self.runner.default_work_root(),
                             Path("/somewhere/else"))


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

    def test_check_env_with_boot_is_a_cli_check(self):
        # with-boot is a legal arm. A missing CLI fails the check
        # (exit 1), it is not an argparse rejection (exit 2).
        with mock.patch.object(sys, "argv",
                               ["runner.py", "check-env", "--subject",
                                "attrs-boot", "--arm", "with-boot"]):
            with mock.patch.object(self.runner.shutil, "which",
                                   return_value=None):
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    code = self.runner.main()
        self.assertEqual(code, 1)
        self.assertIn("with-boot", out.getvalue())
        self.assertIn("CLI not on PATH", out.getvalue())

    def test_clone_attrs_boot_is_a_known_subject(self):
        err = io.StringIO()
        with mock.patch.object(sys, "argv",
                               ["runner.py", "clone", "--subject",
                                "attrs-boot"]):
            with self.assertRaises(SystemExit) as caught:
                with contextlib.redirect_stderr(err):
                    self.runner.main()
        self.assertEqual(caught.exception.code, 2)
        self.assertNotIn("invalid choice", err.getvalue())
        self.assertIn("--dest", err.getvalue())

    def test_prepare_rejects_attrs_boot(self):
        err = io.StringIO()
        with mock.patch.object(sys, "argv",
                               ["runner.py", "prepare", "--subject",
                                "attrs-boot", "--arm", "without"]):
            with self.assertRaises(SystemExit) as caught:
                with contextlib.redirect_stderr(err):
                    self.runner.main()
        self.assertEqual(caught.exception.code, 2)
        self.assertIn("invalid choice", err.getvalue())

    def test_attrs_boot_pin_is_the_full_sha(self):
        sha = self.runner.CLONE_SUBJECTS["attrs-boot"]["sha"]
        self.assertEqual(len(sha), 40)
        self.assertTrue(sha.startswith("024bf01"))
        self.assertNotIn("attrs-boot", self.runner.SUBJECTS)


def _gameright_script() -> str | None:
    """The tree's gameright CLI: beside the interpreter running
    the suite (the venv's console script) first, then on PATH.

    The order is load-bearing (#524's CI lesson): these tests
    judge the tree's own server, and an environment can carry a
    published install on PATH ahead of the tree's venv — the
    prove job's registry-divergence fallback is exactly that
    shape — where a PATH-first lookup would silently probe the
    published server and judge it in the tree's name."""
    sibling = Path(sys.executable).with_name("gameright")
    if sibling.is_file():
        return str(sibling)
    return shutil.which("gameright")


@unittest.skipUnless(_gameright_script(),
                     "needs the tree's gameright CLI installed")
class BenchmarkCheckEnvEvidenceTests(unittest.TestCase):
    """runner.py check-env produces the attach evidence for the
    with arms (issue #480): it probes the tree's own
    `gameright doc mcp` — attach, catalog, one dispatched call
    against the probe's scratch tree — and prints the bundle
    record.py accepts, instead of the manual assertion it used
    to print. A surface that will not attach produces no bundle
    and a plain failure."""

    def setUp(self):
        self.runner = _load_runner()
        self.probe = self.runner.mcpprobe
        self.script = _gameright_script()

    def _check_env(self, arm: str, mcp_server: str | None) -> tuple:
        # check-env verifies the topology (issue #568): the fixture
        # is a real run environment — a temp work root whose
        # run-env's bin carries the tree's CLI as its own console
        # script (a copy, as pip lays one down; a symlink would
        # resolve out of the environment, which is the failure the
        # topology check exists to name). The run declares the
        # tree's own version via --expected-version.
        import subprocess
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        work = Path(tmp.name)
        run_bin = work / "attrs-boot" / "run-env" / "bin"
        run_bin.mkdir(parents=True)
        cli = run_bin / "gameright"
        shutil.copy(self.script, cli)
        cli.chmod(cli.stat().st_mode | 0o111)
        version = self.runner.parse_version(
            subprocess.run([self.script, "--version"],
                           capture_output=True, text=True).stdout)
        args = mock.Mock()
        args.arm = arm
        args.subject = "attrs-boot"
        args.expected_version = version
        args.mcp_server = mcp_server
        args.work_root = work
        out = io.StringIO()
        with mock.patch.object(self.runner.shutil, "which",
                               return_value=str(cli)):
            with contextlib.redirect_stdout(out):
                code = self.runner.cmd_check_env(args)
        return code, out.getvalue()

    def test_probe_produces_the_evidence_bundle(self):
        bundle = self.probe.probe_mcp([self.script, "doc", "mcp"])
        self.assertEqual(bundle["server_name"], "gameright")
        self.assertTrue(bundle["server_version"])
        self.assertGreaterEqual(bundle["catalog_count"], 1)
        self.assertEqual(bundle["surface_shape"], "roots-actions")
        self.assertIn("gameright_doc", bundle["surface_roots"])
        self.assertEqual(bundle["call_tool"], "gameright_doc")
        self.assertEqual(bundle["call_op"], "changelog")
        self.assertEqual(bundle["call_arguments"],
                         {"op": "changelog", "action": "check"})
        self.assertTrue(
            bundle["call_result"].startswith("RESULT PASS"))
        self.assertEqual(len(bundle["call_result_sha256"]), 64)
        self.assertEqual(bundle["mechanism"], "stdio direct attach")

    def test_surface_derivation_reads_both_eras(self):
        # The shape is derived from the catalog, never asserted:
        # the flat catalog's one op-carrying tool (media clip's
        # own argument) must not misread the flat era as restored,
        # and the restored era is known by its server root.
        flat = [
            {"name": "gameright_doc_changelog",
             "inputSchema": {"properties": {}}},
            {"name": "gameright_media_clip",
             "inputSchema": {"properties": {"op": {"enum": ["info"]}}}},
        ]
        self.assertEqual(self.probe._surface(flat), ("flat", []))
        roots = [
            {"name": "gameright_doc",
             "inputSchema": {"properties": {"op": {"enum": ["changelog"]}}}},
            {"name": "gameright_server",
             "inputSchema": {"properties": {"op": {"enum": ["orient"]}}}},
        ]
        shape, names = self.probe._surface(roots)
        self.assertEqual(shape, "roots-actions")
        self.assertEqual(names, ["gameright_doc", "gameright_server"])

    def test_probe_failures_are_plain_words(self):
        with self.assertRaises(self.probe.ProbeError):
            self.probe.probe_mcp(["no-such-server-binary-xyz"])
        with self.assertRaises(self.probe.ProbeError):
            self.probe.probe_mcp([sys.executable, "-c", "pass"])

    def test_check_env_prints_recordable_evidence(self):
        code, text = self._check_env("with-simple", None)
        self.assertEqual(code, 0)
        line = next(ln for ln in text.splitlines()
                    if "MCP evidence JSON:" in ln)
        bundle = json.loads(line.split("MCP evidence JSON: ", 1)[1])
        self.assertEqual(bundle["mechanism"], "stdio direct attach")
        self.assertIn('--env-mcp-mechanism "stdio direct attach"',
                      text)
        # The recorder takes the bundle exactly as printed.
        record = _load_record()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        record.RESULTS = Path(tmp.name) / "results.jsonl"
        argv = _run_argv("with-simple", "present", "verified",
                         mechanism="stdio direct attach")
        idx = argv.index("--env-mcp-evidence")
        argv[idx + 1] = json.dumps(bundle, sort_keys=True)
        with mock.patch.object(sys, "argv", ["record.py"] + argv):
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(record.main(), 0)
        row = json.loads(record.RESULTS.read_text().splitlines()[0])
        self.assertEqual(row["env_mcp_evidence"]["catalog_count"],
                         bundle["catalog_count"])
        self.assertEqual(row["env_mcp_mechanism"],
                         "stdio direct attach")

    def test_check_env_unverifiable_server_fails_plainly(self):
        code, text = self._check_env(
            "with-full", "no-such-server-binary-xyz doc mcp")
        self.assertEqual(code, 1)
        self.assertIn("MCP surface NOT verified", text)
        self.assertNotIn("MCP verified", text)
        self.assertNotIn("MCP evidence JSON:", text)


if __name__ == "__main__":
    unittest.main()
