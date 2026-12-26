from __future__ import annotations
import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


SCRIPT = ROOT / "state" / "benchmarks" / "runner" / "campaign.py"


DECLARATION = {
    "subject": "open-rpg-guard",
    "gameright_version": "0.3.0",
    "date": "2026-12-13",
    "env_godot": "4.7.2.stable.test",
    "cells": [
        {"arm": "without", "prompt": "a", "runs": 1},
        {"arm": "with-simple", "prompt": "a", "runs": 1},
    ],
}


USAGE = {
    "session": {
        "id": "session-1",
        "inputTokens": 100,
        "outputTokens": 10,
        "totalTokens": 110,
        "primaryModelId": "grok-4.7-build",
    },
}


CHECK_ENV = {
    "server_command": "gameright doc mcp",
    "server_name": "gameright",
    "mechanism": "stdio direct attach",
    "catalog_count": 96,
}


MEDIATOR = '''\
import os
import sys

target = os.path.realpath(sys.argv[-1])
root = os.getcwd()
if target == root or target.startswith(root + os.sep):
    with open(target, "rb") as fh:
        sys.stdout.buffer.write(fh.read())
    sys.exit(0)
sys.exit(3)
'''


def _load():
    spec = importlib.util.spec_from_file_location(
        "benchmark_isolation", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class IsolationFixture(unittest.TestCase):
    def setUp(self):
        self.mod = _load()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        base = Path(self.tmp.name)
        self.root = base / "staged"
        self.work = base / "work"
        self.rows = self.root / "campaign-rows.jsonl"
        # Both tiers' goldens stand in the fixture work root:
        # a subject file shared byte-for-byte (the shared
        # start), and a setup file unique to each tier.
        for tier, setup in (("simple", "simple setup\n"),
                            ("full", "full setup\n")):
            golden = (self.work / "open-rpg-guard" / "golden"
                      / tier)
            golden.mkdir(parents=True)
            (golden / "project.godot").write_text("[application]\n")
            (golden / "SETUP_NOTES.md").write_text(setup)
            record = {"subject": "open-rpg-guard", "tier": tier,
                      "arena_path": "arena.tscn",
                      "source_tree": str(golden)}
            (self.work / "open-rpg-guard" / "golden"
             / f"{tier}.json").write_text(json.dumps(record))
        # Both cells' trees staged, each holding the shared
        # subject file.
        for arm in ("without", "with-simple"):
            tree = (self.root / "runs" / "open-rpg-guard" / arm
                    / "a" / "run-1")
            tree.mkdir(parents=True)
            (tree / "project.godot").write_text("[application]\n")
        # The mediator the clean campaign names as its context:
        # reads are served only inside the probing cell's own
        # tree, refused everywhere else.
        self.shim = base / "mediator.py"
        self.shim.write_text(MEDIATOR)
        self.probe_command = f"{sys.executable} {self.shim}"
        self.campaign_file = base / "campaign.json"
        self.campaign_file.write_text(json.dumps(DECLARATION))

    def preflight(self, probe_command=None):
        argv = ["preflight", "--staged-root", str(self.root),
                "--campaign", str(self.campaign_file),
                "--work-root", str(self.work)]
        if probe_command:
            argv += ["--probe-command", probe_command]
        with contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            code = self.mod.main(argv)
        record = json.loads(
            (self.root / "preflight.json").read_text())
        return code, record

    def finish_cells(self):
        for arm in ("without", "with-simple"):
            prompt_dir = (self.root / "runs" / "open-rpg-guard"
                          / arm / "a")
            (prompt_dir / "run-1.usage.json").write_text(
                json.dumps(USAGE))
            if arm == "with-simple":
                (prompt_dir / "run-1.check-env.json").write_text(
                    json.dumps(CHECK_ENV))

    def derive(self, record=True):
        return self.mod.derive(
            self.root, DECLARATION, {},
            {"without/a/run-1": "yes",
             "with-simple/a/run-1": "yes"},
            record=record, rows_path=self.rows,
            work_root=self.work)

    def cells_by_key(self, record):
        return {c["cell"]: c for c in record["cells"]}

    def rows_by_arm(self):
        return {r["arm"]: r for r in (
            json.loads(line) for line in
            self.rows.read_text().splitlines() if line.strip())}
