import json
import tempfile
import unittest
import unittest.mock
from pathlib import Path
from gameright.prove import baselinerecords, baselines
from gameright.prove.filecap import file_cap
from test_baselinerecords_FoldTests import CAP, bank, record, write


class SavePathTests(unittest.TestCase):
    """Issue #1874 at the check's own save: a forked tree's
    save cures through the derivation (a curable fork) or
    refuses as a stated refusal on the result's lines (a
    genuine conflict) — never an exception escaping."""

    ROUTES = (
        "code_roots: [src]\n"
        "file_types:\n"
        "  python:\n"
        "    extensions: [.py]\n"
        "    limit: 100\n"
    )

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name) / "tree"
        self.root.mkdir()
        write(self.root, "design/routes.yaml", self.ROUTES)
        write(self.root, "src/big.py", "x" * 5000)
        first = bank(
            self.root, CAP, {"path": "src/big.py", "bytes": 5000},
            {"path": "src/big.py"},
        )
        self.head = baselinerecords.record_digest(first)

    def test_a_save_over_a_curable_fork_cures_and_banks(self):
        from gameright.prove.prove import file_cap

        for to in (5100, 5200):
            record(
                self.root,
                CAP,
                {
                    "baseline": CAP,
                    "kind": "raise",
                    "key": {"path": "src/big.py"},
                    "after": [self.head],
                    "entry": {
                        "path": "src/big.py",
                        "bytes": to,
                        "raises": [
                            {"from": 5000, "to": to, "reason": "g", "issue": "#1"}
                        ],
                    },
                },
            )
        found = file_cap(self.root, save_baseline=CAP)
        self.assertEqual(found.status, "PASS", found.lines)
        payload, _heads, problem = baselinerecords.fold_baseline(
            self.root, CAP
        )
        self.assertEqual(problem, "")
        self.assertEqual(
            {e["path"]: e["bytes"] for e in payload}["src/big.py"], 5000
        )

    def test_a_save_over_a_genuine_conflict_refuses_in_its_lines(self):
        from gameright.prove.prove import file_cap

        record(
            self.root,
            CAP,
            {
                "baseline": CAP,
                "kind": "raise",
                "key": {"path": "src/big.py"},
                "after": [self.head],
                "entry": {
                    "path": "src/big.py",
                    "bytes": 5100,
                    "raises": [
                        {"from": 5000, "to": 5100, "reason": "g", "issue": "#1"}
                    ],
                },
            },
        )
        record(
            self.root,
            CAP,
            {
                "baseline": CAP,
                "kind": "remove",
                "key": {"path": "src/big.py"},
                "after": [self.head],
                "entry": None,
            },
        )
        found = file_cap(self.root, save_baseline=CAP)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any("genuine conflict" in line for line in found.lines),
            found.lines,
        )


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

    def test_a_plain_store_records_the_move_as_claims_and_writes_no_file(self):
        # Issue #2027's decoupling: an in-branch store
        # claims the moves — the decisions stand unchained
        # — and writes no baseline file; the materialized
        # file is the landing act's output, not the
        # branch's payload.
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
        claims, problem = baselinerecords.claims_standing(self.root, CAP)
        self.assertEqual(problem, "")
        self.assertEqual(len(claims), 2)
        for _filename, claim in claims:
            self.assertNotIn("after", claim)
        self.assertFalse((self.root / CAP).is_file())
        payload, _heads, problem = baselinerecords.fold_baseline(self.root, CAP)
        self.assertEqual(problem, "")
        self.assertEqual(
            [entry["path"] for entry in payload], ["src/a.py", "src/b.py"]
        )

    def test_a_landing_store_chains_the_claims_and_materializes_the_fold(self):
        first = bank(
            self.root, CAP, {"path": "src/a.py", "bytes": 100},
            {"path": "src/a.py"},
        )
        payload = [
            {
                "path": "src/a.py",
                "bytes": 150,
                "raises": [
                    {"from": 100, "to": 150, "reason": "g", "issue": "#1"}
                ],
            },
            {"path": "src/b.py", "bytes": 40},
        ]
        baselines._store_baseline(self.root, CAP, payload)
        baselines._store_baseline(self.root, CAP, payload, landing=True)
        claims, problem = baselinerecords.claims_standing(self.root, CAP)
        self.assertEqual((claims, problem), ([], ""))
        folded, heads, problem = baselinerecords.fold_baseline(self.root, CAP)
        self.assertEqual(problem, "")
        self.assertEqual(
            [entry["path"] for entry in folded], ["src/a.py", "src/b.py"]
        )
        on_disk = json.loads((self.root / CAP).read_text())
        self.assertEqual(on_disk, folded)
        folder = self.root / baselinerecords.records_dir_rel(CAP, self.root)
        chained = [
            json.loads(path.read_text(encoding="utf-8"))
            for path in sorted(folder.glob("*.json"))
        ]
        raised = next(r for r in chained if r["kind"] == "raise")
        self.assertEqual(
            raised["after"], [baselinerecords.record_digest(first)]
        )
