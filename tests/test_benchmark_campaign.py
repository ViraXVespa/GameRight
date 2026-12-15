"""benchmarks/runner/campaign.py derives campaign state from the
staged root (issue #674).

The fixture staged root carries cells in every state the issue
names: a complete cell (finished tree + the usage record the
finish deposits), a started-unfinished cell (tree, no usage
record), a not-started cell (no tree), and a malformed cell (a
file where the tree belongs), plus a parked undeclared tree.
Rows derived from the fixture usage records must match the
records figure-for-figure, instrument named, appended through
recordadd — and a second derivation must not append them twice.
The real results record is never touched: rows go to the
fixture's own campaign rows file.
"""
from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import io
import json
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
        {"arm": "without", "prompt": "a", "runs": 2},
        {"arm": "with-simple", "prompt": "a", "runs": 1},
        {"arm": "with-full", "prompt": "a", "runs": 1},
        {"arm": "without", "prompt": "b", "runs": 1},
    ],
}

USAGE_1 = {
    "session": {
        "id": "session-without-a-1",
        "inputTokens": 100,
        "outputTokens": 10,
        "cachedReadTokens": 80,
        "totalTokens": 110,
        "turnCount": 2,
        "primaryModelId": "grok-4.7-build",
    },
}

USAGE_2 = {
    "session": {
        "id": "session-with-simple-a-1",
        "inputTokens": 55,
        "outputTokens": 5,
        "totalTokens": 60,
        "primaryModelId": "grok-4.7-build",
    },
}

CHECK_ENV = {
    "server_command": "gameright doc mcp",
    "server_name": "gameright",
    "mechanism": "stdio direct attach",
    "catalog_count": 96,
}


def _load():
    spec = importlib.util.spec_from_file_location(
        "benchmark_campaign", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _tree(root: Path, arm: str, prompt: str, run: int) -> Path:
    tree = root / "runs" / "open-rpg-guard" / arm / prompt / f"run-{run}"
    tree.mkdir(parents=True)
    (tree / "project.godot").write_text("[application]\n")
    return tree


def _deposit(root: Path, arm: str, prompt: str, run: int,
             name: str, payload) -> Path:
    path = (root / "runs" / "open-rpg-guard" / arm / prompt
            / f"run-{run}.{name}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


class CampaignFixture(unittest.TestCase):
    def setUp(self):
        self.mod = _load()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "staged"
        self.root.mkdir()
        self.rows = self.root / "campaign-rows.jsonl"
        # complete: tree + usage record
        _tree(self.root, "without", "a", 1)
        _deposit(self.root, "without", "a", 1, "usage.json", USAGE_1)
        # started-unfinished: tree only
        _tree(self.root, "without", "a", 2)
        # complete with-arm: tree + usage + check-env evidence
        _tree(self.root, "with-simple", "a", 1)
        _deposit(self.root, "with-simple", "a", 1, "usage.json", USAGE_2)
        _deposit(self.root, "with-simple", "a", 1, "check-env.json",
                 CHECK_ENV)
        # not-started: with-full/a/run-1 — nothing on disk
        # malformed: without/b/run-1 is a file, not a tree
        bad = (self.root / "runs" / "open-rpg-guard" / "without" / "b"
               / "run-1")
        bad.parent.mkdir(parents=True)
        bad.write_text("not a tree")
        # a parked, undeclared attempt beside the declared cells
        parked = (self.root / "runs" / "open-rpg-guard" / "with-simple"
                  / "a" / "invalid-untrusted-deadbeef")
        parked.mkdir(parents=True)
        (parked / "partial.txt").write_text("partial")
        # another subject's runs share the root, not this campaign
        (self.root / "runs" / "microverse").mkdir(parents=True)

    def derive(self, notes=None, verdicts=None, record=True):
        return self.mod.derive(self.root, DECLARATION, notes or {},
                               verdicts or {}, record=record,
                               rows_path=self.rows)

    def cells_by_key(self, record):
        return {c["cell"]: c for c in record["cells"]}


class StateDerivationTests(CampaignFixture):
    def test_each_state_derives_from_the_tree(self):
        record = self.derive()
        cells = self.cells_by_key(record)
        self.assertEqual(cells["without/a/run-1"]["state"], "complete")
        self.assertEqual(cells["without/a/run-2"]["state"],
                         "started-unfinished")
        self.assertIn("no usage record",
                      cells["without/a/run-2"]["owed_why"])
        self.assertEqual(cells["with-full/a/run-1"]["state"],
                         "not-started")
        self.assertIn("no run tree",
                      cells["with-full/a/run-1"]["owed_why"])
        self.assertEqual(record["counts"]["complete"], 2)
        self.assertEqual(record["counts"]["started_unfinished"], 1)
        self.assertEqual(record["counts"]["not_started"], 1)

    def test_malformed_tree_is_a_gap_not_a_class(self):
        record = self.derive()
        self.assertNotIn("without/b/run-1", self.cells_by_key(record))
        self.assertEqual(len(record["gaps"]), 1)
        gap = record["gaps"][0]
        self.assertEqual(gap["cell"], "without/b/run-1")
        self.assertIn("not a tree", gap["gap"])

    def test_undeclared_trees_are_listed_never_classed(self):
        record = self.derive()
        self.assertIn(
            "runs/open-rpg-guard/with-simple/a/invalid-untrusted-deadbeef",
            record["undeclared"])
        # the parked tree's contents ride under its own listing
        self.assertNotIn(
            "runs/open-rpg-guard/with-simple/a/"
            "invalid-untrusted-deadbeef/partial.txt",
            record["undeclared"])
        self.assertEqual(record["other_subjects"], ["microverse"])

    def test_note_rides_beside_the_derived_state(self):
        record = self.derive(
            notes={"without/a/run-2": "stopped: quota spent"})
        cell = self.cells_by_key(record)["without/a/run-2"]
        self.assertEqual(cell["state"], "started-unfinished")
        self.assertEqual(cell["note"], "stopped: quota spent")
        # the derived owed-why is the record's, not the note's
        self.assertIn("no usage record", cell["owed_why"])


class RowDerivationTests(CampaignFixture):
    def test_rows_match_the_usage_records_figure_for_figure(self):
        record = self.derive(verdicts={"without/a/run-1": "yes",
                                       "with-simple/a/run-1": "no"})
        cells = self.cells_by_key(record)
        row = cells["without/a/run-1"]["row"]
        self.assertEqual(row["input_tokens"], 100)
        self.assertEqual(row["output_tokens"], 10)
        self.assertEqual(row["total_tokens"], 110)
        self.assertEqual(row["instrument"], "grok-usage")
        self.assertEqual(row["agent_id"], "session-without-a-1")
        self.assertEqual(row["turns"], 2)
        self.assertTrue(cells["without/a/run-1"]["row_appended"])
        self.assertTrue(cells["with-simple/a/run-1"]["row_appended"])
        rows = [json.loads(line) for line in
                self.rows.read_text().splitlines() if line.strip()]
        self.assertEqual(len(rows), 2)
        by_arm = {r["arm"]: r for r in rows}
        plain = by_arm["without"]
        self.assertEqual(plain["input_tokens"], 100)
        self.assertEqual(plain["total_tokens"], 110)
        self.assertIs(plain["success"], True)
        self.assertEqual(plain["env_cli"], "absent")
        self.assertEqual(plain["env_mcp"], "absent")
        self.assertEqual(plain["gameright_version"], "0.3.0")
        self.assertEqual(plain["env_godot"], "4.7.2.stable.test")
        canonical = hashlib.sha256(
            (ROOT / "benchmarks" / "subjects" / "open-rpg-guard"
             / "job-prompt-a.txt").read_bytes()).hexdigest()
        self.assertEqual(plain["prompt_sha256"], canonical)
        with_arm = by_arm["with-simple"]
        self.assertEqual(with_arm["input_tokens"], 55)
        self.assertIs(with_arm["success"], False)
        self.assertEqual(with_arm["env_mcp"], "verified")
        self.assertEqual(with_arm["env_mcp_mechanism"],
                         "stdio direct attach")
        self.assertEqual(with_arm["env_mcp_evidence"]["catalog_count"],
                         96)

    def test_no_verdict_no_row_but_figures_stand(self):
        record = self.derive()
        cell = self.cells_by_key(record)["without/a/run-1"]
        self.assertEqual(cell["row"]["total_tokens"], 110)
        self.assertFalse(cell["row_appended"])
        self.assertIn("verdict", cell["row_blocker"])
        self.assertFalse(self.rows.exists())

    def test_second_derivation_appends_nothing_twice(self):
        verdicts = {"without/a/run-1": "yes",
                    "with-simple/a/run-1": "no"}
        self.derive(verdicts=verdicts)
        record = self.derive(verdicts=verdicts)
        cell = self.cells_by_key(record)["without/a/run-1"]
        self.assertFalse(cell["row_appended"])
        self.assertIn("already stands", cell["row_blocker"])
        self.assertEqual(record["counts"]["rows_appended"], 0)
        rows = [line for line in self.rows.read_text().splitlines()
                if line.strip()]
        self.assertEqual(len(rows), 2)

    def test_without_record_flag_rows_do_not_append(self):
        record = self.derive(verdicts={"without/a/run-1": "yes"},
                             record=False)
        cell = self.cells_by_key(record)["without/a/run-1"]
        self.assertFalse(cell["row_appended"])
        self.assertIn("--record", cell["row_blocker"])
        self.assertFalse(self.rows.exists())


class GapShapeTests(CampaignFixture):
    def test_usage_record_without_a_tree_is_a_gap(self):
        _deposit(self.root, "with-full", "a", 1, "usage.json", USAGE_1)
        record = self.derive()
        gaps = {g["cell"]: g["gap"] for g in record["gaps"]}
        self.assertIn("with-full/a/run-1", gaps)
        self.assertIn("no run tree", gaps["with-full/a/run-1"])

    def test_unreadable_usage_record_is_a_gap(self):
        path = (self.root / "runs" / "open-rpg-guard" / "without"
                / "a" / "run-2.usage.json")
        path.write_text("{not json", encoding="utf-8")
        record = self.derive()
        gaps = {g["cell"]: g["gap"] for g in record["gaps"]}
        self.assertIn("without/a/run-2", gaps)
        self.assertIn("cannot be read into figures",
                      gaps["without/a/run-2"])

    def test_empty_tree_directory_is_a_gap(self):
        empty = (self.root / "runs" / "open-rpg-guard" / "with-full"
                 / "a" / "run-1")
        empty.mkdir(parents=True)
        record = self.derive()
        gaps = {g["cell"]: g["gap"] for g in record["gaps"]}
        self.assertIn("with-full/a/run-1", gaps)
        self.assertIn("empty directory", gaps["with-full/a/run-1"])

    def test_missing_check_env_deposit_blocks_only_the_row(self):
        deposit = (self.root / "runs" / "open-rpg-guard" / "with-simple"
                   / "a" / "run-1.check-env.json")
        deposit.unlink()
        record = self.derive(verdicts={"with-simple/a/run-1": "yes"})
        cell = self.cells_by_key(record)["with-simple/a/run-1"]
        self.assertEqual(cell["state"], "complete")
        self.assertFalse(cell["row_appended"])
        self.assertIn("check-env evidence", cell["row_blocker"])


class DeclarationAndCliTests(CampaignFixture):
    def test_declaration_refuses_an_arm_outside_the_vocabulary(self):
        bad = dict(DECLARATION, cells=[{"arm": "sideways",
                                        "prompt": "a", "runs": 1}])
        with self.assertRaises(ValueError):
            self.mod.expand_cells(bad)

    def test_cli_writes_the_record_and_refuses_unknown_cells(self):
        campaign_file = Path(self.tmp.name) / "campaign.json"
        campaign_file.write_text(json.dumps(DECLARATION))
        out = Path(self.tmp.name) / "state.json"
        with contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            code = self.mod.main([
                "derive", "--staged-root", str(self.root),
                "--campaign", str(campaign_file),
                "--out", str(out)])
        self.assertEqual(code, 0)
        record = json.loads(out.read_text())
        self.assertEqual(record["kind"], "campaign-state")
        with contextlib.redirect_stderr(io.StringIO()):
            code = self.mod.main([
                "derive", "--staged-root", str(self.root),
                "--campaign", str(campaign_file),
                "--note", "without/a/run-9=not a declared cell"])
        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
