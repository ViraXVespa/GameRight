"""The benchmark recorder's environment contract (state/benchmarks/runner/record.py).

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
RECORD_PY = ROOT / "state" / "benchmarks" / "runner" / "record.py"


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



class BenchmarkRecordFixture(unittest.TestCase):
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
