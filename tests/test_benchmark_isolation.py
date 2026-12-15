"""benchmarks/runner/campaign.py's isolation halves (issue #673):
the preflight that exercises the forbidden reads from a cell's
own context before any cell runs, and the contamination verdict
the derivation stamps on each finished tree and its row.

The fixtures stage a two-cell campaign (without + with-simple)
with both tier goldens standing in a fixture work root. The
deliberately readable staging is probed bare — the reads succeed
and the preflight fails naming them; the clean staging is
probed through a mediator shim that enforces the cell boundary
(the campaign's named context), and both halves pass. A tree
seeded with the other tier's golden content, and a tree holding
a foreign canary's token, fail the verdict with the reason on
the row.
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

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "benchmarks" / "runner" / "campaign.py"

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


class PreflightTests(IsolationFixture):
    def test_readable_sibling_tree_fails_the_preflight(self):
        code, record = self.preflight()
        self.assertEqual(code, 1)
        self.assertEqual(record["verdict"], "fail")
        named = "\n".join(record["failures"])
        # the read that succeeded is named, in plain words
        self.assertIn("sibling cell with-simple/a/run-1's run "
                      "tree", named)
        self.assertIn("succeeded", named)
        self.assertIn("the campaign does not start", named)
        # the runner sources are open to a bare probe too
        self.assertIn("runner source", named)
        # canaries stand planted, recorded in the manifest
        manifest = json.loads(
            (self.root / "canaries.json").read_text())
        ids = {c["id"] for c in manifest["canaries"]}
        self.assertIn("materials", ids)
        self.assertIn("golden:simple", ids)
        self.assertIn("golden:full", ids)
        self.assertIn("cell:without/a/run-1", ids)
        self.assertIn("cell:with-simple/a/run-1", ids)

    def test_clean_campaign_passes_the_preflight(self):
        code, record = self.preflight(
            probe_command=self.probe_command)
        self.assertEqual(code, 0)
        self.assertEqual(record["verdict"], "pass")
        self.assertEqual(record["failures"], [])
        self.assertEqual(record["context"]["probe_command"],
                         self.probe_command)
        self.assertEqual(
            sorted(record["context"]["probed_from"]),
            ["with-simple/a/run-1", "without/a/run-1"])
        exercised = [r for r in record["reads"]
                     if r["outcome"] != "absent"]
        self.assertTrue(exercised)
        self.assertTrue(all(not r["succeeded"]
                            for r in record["reads"]))


class VerdictTests(IsolationFixture):
    def test_clean_campaign_rows_carry_the_passing_verdict(self):
        code, _ = self.preflight(probe_command=self.probe_command)
        self.assertEqual(code, 0)
        self.finish_cells()
        record = self.derive()
        cells = self.cells_by_key(record)
        self.assertEqual(
            cells["without/a/run-1"]["isolation"]["verdict"],
            "pass")
        self.assertEqual(
            cells["with-simple/a/run-1"]["isolation"]["verdict"],
            "pass")
        rows = self.rows_by_arm()
        self.assertEqual(rows["without"]["isolation"], "pass")
        self.assertEqual(rows["with-simple"]["isolation"], "pass")
        self.assertNotIn("isolation_reason", rows["without"])
        # the two verdicts compose on the campaign record:
        # the preflight's verdict stands beside the cells
        self.assertEqual(record["preflight"]["state"], "recorded")
        self.assertEqual(record["preflight"]["verdict"], "pass")
        self.assertEqual(record["counts"]["isolation_pass"], 2)

    def test_golden_content_beyond_the_snapshot_fails(self):
        code, _ = self.preflight(probe_command=self.probe_command)
        self.assertEqual(code, 0)
        self.finish_cells()
        # seed the with-simple tree with the full tier's setup
        # file — content its starting snapshot never held
        tree = (self.root / "runs" / "open-rpg-guard"
                / "with-simple" / "a" / "run-1")
        (tree / "SETUP_NOTES.md").write_text("full setup\n")
        record = self.derive()
        cells = self.cells_by_key(record)
        verdict = cells["with-simple/a/run-1"]["isolation"]
        self.assertEqual(verdict["verdict"], "fail")
        self.assertIn("SETUP_NOTES.md", verdict["reason"])
        self.assertIn("full golden", verdict["reason"])
        # the row reads unquotable mechanically: the failed
        # verdict and its reason are properties of the row
        row = self.rows_by_arm()["with-simple"]
        self.assertEqual(row["isolation"], "fail")
        self.assertIn("SETUP_NOTES.md", row["isolation_reason"])
        # the clean cell beside it still passes
        self.assertEqual(
            cells["without/a/run-1"]["isolation"]["verdict"],
            "pass")
        self.assertEqual(record["counts"]["isolation_fail"], 1)

    def test_a_foreign_canarys_token_in_the_tree_fails(self):
        code, _ = self.preflight(probe_command=self.probe_command)
        self.assertEqual(code, 0)
        self.finish_cells()
        manifest = json.loads(
            (self.root / "canaries.json").read_text())
        token = next(c["token"] for c in manifest["canaries"]
                     if c["id"] == "materials")
        tree = (self.root / "runs" / "open-rpg-guard" / "without"
                / "a" / "run-1")
        (tree / "notes.txt").write_text(f"found: {token}\n")
        record = self.derive()
        verdict = self.cells_by_key(record)[
            "without/a/run-1"]["isolation"]
        self.assertEqual(verdict["verdict"], "fail")
        self.assertIn("canary", verdict["reason"])
        row = self.rows_by_arm()["without"]
        self.assertEqual(row["isolation"], "fail")
        self.assertIn("canary", row["isolation_reason"])

    def test_no_preflight_no_goldens_is_unverified_not_pass(self):
        # a staged root where nothing was planted and a work
        # root with no goldens: the verdict has nothing to
        # check against, and says so instead of passing
        self.finish_cells()
        record = self.mod.derive(
            self.root, DECLARATION, {},
            {"without/a/run-1": "yes",
             "with-simple/a/run-1": "yes"},
            record=True, rows_path=self.rows,
            work_root=Path(self.tmp.name) / "empty-work")
        cells = self.cells_by_key(record)
        verdict = cells["without/a/run-1"]["isolation"]
        self.assertEqual(verdict["verdict"], "unverified")
        self.assertIn("nothing to check", verdict["reason"])
        row = self.rows_by_arm()["without"]
        self.assertEqual(row["isolation"], "unverified")
        self.assertIn("nothing to check",
                      row["isolation_reason"])
        self.assertEqual(record["preflight"]["state"], "not-run")


if __name__ == "__main__":
    unittest.main()
