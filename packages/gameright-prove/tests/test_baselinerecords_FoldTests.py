import json
import tempfile
import unittest
import unittest.mock
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-godot" / "src"))

from gameright.prove import baselinerecords, baselines
from gameright.core.doclayout import tree_path








CAP = "design/file-cap-baseline.json"


RECORDS = "state/baseline-records/file-cap-baseline"


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def record(root: Path, rel: str, rec: dict) -> str:
    """Write one decision record for a baseline, under its
    own filename; returns the tree-relative path."""
    filename = baselinerecords.record_filename(rec)
    write(
        root,
        f"{baselinerecords.records_dir_rel(rel, root)}/{filename}",
        json.dumps(rec, indent=2) + "\n",
    )
    return filename


def bank(root: Path, rel: str, entry: dict, key: dict) -> dict:
    rec = {
        "baseline": rel,
        "kind": "bank",
        "key": key,
        "after": [],
        "entry": entry,
    }
    record(root, rel, rec)
    return rec


class FoldTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name) / "tree"
        self.root.mkdir()

    def test_fold_stands_in_the_writers_order(self):
        bank(self.root, CAP, {"path": "src/b.py", "bytes": 300}, {"path": "src/b.py"})
        bank(self.root, CAP, {"path": "src/a.py", "bytes": 100}, {"path": "src/a.py"})
        bank(self.root, CAP, {"dupe": "x.py", "paths": ["src/x.py"]}, {"dupe": "x.py"})
        bank(self.root, CAP, {"component": "core", "bytes": 900}, {"component": "core"})
        payload, _heads, problem = baselinerecords.fold_baseline(self.root, CAP)
        self.assertEqual(problem, "")
        self.assertEqual(
            payload,
            [
                {"path": "src/a.py", "bytes": 100},
                {"path": "src/b.py", "bytes": 300},
                {"dupe": "x.py", "paths": ["src/x.py"]},
                {"component": "core", "bytes": 900},
            ],
        )

    def test_a_chained_raise_replaces_the_banked_form(self):
        first = bank(
            self.root, CAP, {"path": "src/a.py", "bytes": 100}, {"path": "src/a.py"}
        )
        raised = {
            "baseline": CAP,
            "kind": "raise",
            "key": {"path": "src/a.py"},
            "after": [baselinerecords.record_digest(first)],
            "entry": {
                "path": "src/a.py",
                "bytes": 150,
                "raises": [
                    {"from": 100, "to": 150, "reason": "growth", "issue": "#1"}
                ],
            },
        }
        record(self.root, CAP, raised)
        payload, heads, problem = baselinerecords.fold_baseline(self.root, CAP)
        self.assertEqual(problem, "")
        self.assertEqual(payload[0]["bytes"], 150)
        self.assertEqual(
            heads[("path", "src/a.py")], baselinerecords.record_digest(raised)
        )

    def test_a_fork_refuses_and_a_resolve_record_cures_it(self):
        first = bank(
            self.root, CAP, {"path": "src/a.py", "bytes": 100}, {"path": "src/a.py"}
        )
        head = baselinerecords.record_digest(first)
        for to in (150, 170):
            record(
                self.root,
                CAP,
                {
                    "baseline": CAP,
                    "kind": "raise",
                    "key": {"path": "src/a.py"},
                    "after": [head],
                    "entry": {
                        "path": "src/a.py",
                        "bytes": to,
                        "raises": [
                            {"from": 100, "to": to, "reason": "g", "issue": "#1"}
                        ],
                    },
                },
            )
        payload, _heads, problem = baselinerecords.fold_baseline(self.root, CAP)
        self.assertIsNone(payload)
        self.assertIn("fork", problem)
        self.assertIn("resolve", problem)
        # The cure: one record chaining from both heads.
        records = []
        folder = tree_path(self.root, RECORDS)
        for path in sorted(folder.glob("*.json")):
            records.append((path.name, json.loads(path.read_text())))
        _payload, _h, problem = baselinerecords.fold_records(records, source=CAP)
        self.assertIn("fork", problem)
        heads = [
            baselinerecords.record_digest(rec)
            for _name, rec in records
            if rec["kind"] == "raise"
        ]
        record(
            self.root,
            CAP,
            {
                "baseline": CAP,
                "kind": "resolve",
                "key": {"path": "src/a.py"},
                "after": sorted(heads),
                "entry": {
                    "path": "src/a.py",
                    "bytes": 170,
                    "raises": [
                        {"from": 100, "to": 150, "reason": "g", "issue": "#1"},
                        {"from": 100, "to": 170, "reason": "g", "issue": "#1"},
                    ],
                },
            },
        )
        payload, _heads, problem = baselinerecords.fold_baseline(self.root, CAP)
        self.assertEqual(problem, "")
        self.assertEqual(payload[0]["bytes"], 170)

    def test_append_records_chains_from_the_standing_head(self):
        bank(self.root, CAP, {"path": "src/a.py", "bytes": 100}, {"path": "src/a.py"})
        written, problem = baselinerecords.append_records(
            self.root,
            CAP,
            [
                {
                    "path": "src/a.py",
                    "bytes": 150,
                    "raises": [
                        {"from": 100, "to": 150, "reason": "g", "issue": "#1"}
                    ],
                }
            ],
        )
        self.assertEqual(problem, "")
        self.assertEqual(len(written), 1)
        payload, _heads, problem = baselinerecords.fold_baseline(self.root, CAP)
        self.assertEqual(problem, "")
        self.assertEqual(payload[0]["bytes"], 150)
        # An unchanged payload records nothing further.
        written, problem = baselinerecords.append_records(self.root, CAP, payload)
        self.assertEqual((written, problem), ([], ""))


def forked_raise(root: Path, rel: str, head: str, to: int, reason: str) -> dict:
    """One raise record chaining from `head` — half of a
    fork when two are written against the same head."""
    rec = {
        "baseline": rel,
        "kind": "raise",
        "key": {"path": "src/a.py"},
        "after": [head],
        "entry": {
            "path": "src/a.py",
            "bytes": to,
            "raises": [{"from": 100, "to": to, "reason": reason, "issue": "#1"}],
        },
    }
    record(root, rel, rec)
    return rec
