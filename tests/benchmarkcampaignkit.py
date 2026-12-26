from __future__ import annotations
import importlib.util
import json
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
