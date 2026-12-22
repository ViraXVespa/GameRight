"""Baseline records tests (issue #1747).

The records form: a baseline's decisions as individual
append-only record files, its JSON as their generated fold.
The fold's chain discipline (a fork refuses in plain words,
a resolve record cures it), the records-backed reads and
saves in baselines.py, the concurrent-raises specimen (two
branches raising different entries merge with no baseline
conflict and the fold carries both), and the floor specimen
(a change judged against the base's records — a raised
baseline JSON carried in the change's own tree is never
read while records stand).
"""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-godot" / "src"))

from gameright.prove import baselinerecords, baselines

CAP = "design/file-cap-baseline.json"
RECORDS = "design/baseline-records/file-cap-baseline"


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
        f"{baselinerecords.records_dir_rel(rel)}/{filename}",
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
        folder = self.root / RECORDS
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


class RecordsBackedReadTests(unittest.TestCase):
    """The baselines module reads and writes the fold
    wherever records stand — the JSON file need not stand
    at all."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name) / "tree"
        self.root.mkdir()

    def test_loaders_read_the_fold_with_no_file_standing(self):
        bank(self.root, CAP, {"path": "src/a.py", "bytes": 100}, {"path": "src/a.py"})
        bank(self.root, CAP, {"dupe": "x.py", "paths": ["src/x.py"]}, {"dupe": "x.py"})
        self.assertFalse((self.root / CAP).is_file())
        sizes, dupes, components, problem = baselines._load_cap_baseline(
            self.root, CAP
        )
        self.assertEqual(problem, "")
        self.assertEqual(sizes, {"src/a.py": 100})
        self.assertEqual(dupes, {"x.py": ["src/x.py"]})
        self.assertEqual(components, {})

    def test_a_store_records_the_move_and_materializes_the_fold(self):
        bank(self.root, CAP, {"path": "src/a.py", "bytes": 100}, {"path": "src/a.py"})
        baselines._store_baseline(
            self.root,
            CAP,
            [
                {
                    "path": "src/a.py",
                    "bytes": 150,
                    "raises": [
                        {"from": 100, "to": 150, "reason": "g", "issue": "#1"}
                    ],
                },
                {"path": "src/b.py", "bytes": 40},
            ],
        )
        payload, _heads, problem = baselinerecords.fold_baseline(self.root, CAP)
        self.assertEqual(problem, "")
        self.assertEqual(
            [entry["path"] for entry in payload], ["src/a.py", "src/b.py"]
        )
        on_disk = json.loads((self.root / CAP).read_text())
        self.assertEqual(on_disk, payload)


class GitSpecimenTests(unittest.TestCase):
    """The acceptance specimens, on scratch git trees."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name) / "tree"
        self.root.mkdir()
        self._git("init", "-b", "main")
        self._git("config", "user.name", "Records Test")
        self._git("config", "user.email", "records@example.invalid")
        bank(self.root, CAP, {"path": "src/a.py", "bytes": 100}, {"path": "src/a.py"})
        bank(self.root, CAP, {"path": "src/b.py", "bytes": 200}, {"path": "src/b.py"})
        self._git("add", "-A")
        self._git("commit", "-m", "bank the records")

    def _git(self, *args, check=True):
        result = subprocess.run(
            ["git", "-C", str(self.root), *args],
            capture_output=True,
            text=True,
        )
        if check and result.returncode != 0:
            raise AssertionError(
                f"git {' '.join(args)} failed: {result.stdout} {result.stderr}"
            )
        return result

    def _raise(self, path: str, to: int) -> None:
        payload, heads, problem = baselinerecords.fold_baseline(self.root, CAP)
        assert not problem, problem
        entry = next(e for e in payload if e.get("path") == path)
        entry = dict(entry)
        entry["bytes"] = to
        entry["raises"] = [
            {"from": 100 if path == "src/a.py" else 200, "to": to,
             "reason": "growth", "issue": "#1"}
        ]
        record(
            self.root,
            CAP,
            {
                "baseline": CAP,
                "kind": "raise",
                "key": {"path": path},
                "after": [heads[("path", path)]],
                "entry": entry,
            },
        )

    def test_concurrent_raises_on_two_branches_merge_clean(self):
        self._git("checkout", "-b", "side-a")
        self._raise("src/a.py", 150)
        self._git("add", "-A")
        self._git("commit", "-m", "raise a")
        self._git("checkout", "main")
        self._git("checkout", "-b", "side-b")
        self._raise("src/b.py", 260)
        self._git("add", "-A")
        self._git("commit", "-m", "raise b")
        self._git("checkout", "side-a")
        merged = self._git("merge", "--no-edit", "side-b", check=False)
        self.assertEqual(merged.returncode, 0, merged.stdout + merged.stderr)
        self.assertFalse((self.root / CAP).is_file())
        payload, _heads, problem = baselinerecords.fold_baseline(self.root, CAP)
        self.assertEqual(problem, "")
        by_path = {e["path"]: e["bytes"] for e in payload}
        self.assertEqual(by_path, {"src/a.py": 150, "src/b.py": 260})

    def test_the_floor_reads_the_bases_records_not_the_trees_file(self):
        # The change grows nothing and records nothing; it
        # only hand-writes a raised baseline JSON into its
        # own tree. Records stand (inherited from the base),
        # so the JSON is never read: the change is judged
        # against the base's recorded 100.
        write(
            self.root,
            CAP,
            json.dumps(
                [
                    {
                        "path": "src/a.py",
                        "bytes": 999,
                        "raises": [
                            {"from": 100, "to": 999, "reason": "g",
                             "issue": "#1"}
                        ],
                    },
                    {"path": "src/b.py", "bytes": 200},
                ]
            ),
        )
        state, sizes, _dupes, _components, problems, problem = (
            baselines.change_baseline(self.root, CAP, "main", dupes=True)
        )
        self.assertEqual(problem, "")
        self.assertEqual(state, "anchored")
        self.assertEqual(problems, [])
        self.assertEqual(sizes["src/a.py"], 100)

    def test_base_problems_judge_fold_against_fold(self):
        # A raise recorded as a decision record but carrying
        # no raise record on the entry itself is judged by
        # the standing base discipline, fold against fold.
        self._git("checkout", "-b", "side")
        payload, heads, problem = baselinerecords.fold_baseline(self.root, CAP)
        assert not problem
        entry = next(e for e in payload if e.get("path") == "src/a.py")
        entry = dict(entry)
        entry["bytes"] = 150
        record(
            self.root,
            CAP,
            {
                "baseline": CAP,
                "kind": "raise",
                "key": {"path": "src/a.py"},
                "after": [heads[("path", "src/a.py")]],
                "entry": entry,
            },
        )
        self._git("add", "-A")
        self._git("commit", "-m", "raise without the raise record")
        problems = baselines.baseline_base_problems(self.root, CAP, "main")
        self.assertTrue(
            any("src/a.py" in line for line in problems),
            problems,
        )


if __name__ == "__main__":
    unittest.main()
