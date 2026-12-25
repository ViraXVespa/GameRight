import json
import tempfile
import unittest
import unittest.mock
from pathlib import Path
from gameright.prove import baselinerecords, baselines
from gameright.core.doclayout import tree_path
from test_baselinerecords_FoldTests import CAP, RECORDS, bank, forked_raise, record


class CureForksTests(unittest.TestCase):
    """Issue #1874: the derivation composes the resolve
    record itself — the union of the heads' claims, no
    side taken whole — and a union that cannot be stated
    refuses in words."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name) / "tree"
        self.root.mkdir()

    def _fork(self, left=150, right=170):
        first = bank(
            self.root, CAP, {"path": "src/a.py", "bytes": 100}, {"path": "src/a.py"}
        )
        head = baselinerecords.record_digest(first)
        forked_raise(self.root, CAP, head, left, "left growth")
        forked_raise(self.root, CAP, head, right, "right growth")
        return head

    def test_the_cure_composes_the_union_and_the_fold_stands(self):
        self._fork()
        written, problem = baselinerecords.cure_forks(self.root, CAP)
        self.assertEqual(problem, "")
        self.assertEqual(len(written), 1)
        payload, heads, problem = baselinerecords.fold_baseline(self.root, CAP)
        self.assertEqual(problem, "")
        self.assertEqual(payload[0]["bytes"], 170)
        reasons = [r["reason"] for r in payload[0]["raises"]]
        self.assertEqual(reasons, ["left growth", "right growth"])
        # The written record is a resolve chaining both heads.
        folder = tree_path(self.root, RECORDS)
        resolve = [
            json.loads(p.read_text())
            for p in folder.glob("*.json")
            if json.loads(p.read_text())["kind"] == "resolve"
        ]
        self.assertEqual(len(resolve), 1)
        self.assertEqual(len(resolve[0]["after"]), 2)
        self.assertEqual(
            heads[("path", "src/a.py")],
            baselinerecords.record_digest(resolve[0]),
        )

    def test_an_append_over_a_forked_tree_cures_then_chains(self):
        self._fork()
        written, problem = baselinerecords.append_records(
            self.root, CAP, [{"path": "src/a.py", "bytes": 170,
                              "raises": [
                                  {"from": 100, "to": 150, "reason": "left growth", "issue": "#1"},
                                  {"from": 100, "to": 170, "reason": "right growth", "issue": "#1"},
                              ]}]
        )
        self.assertEqual(problem, "")
        # The append's own payload equals the resolved form,
        # so the one record the call stands behind is the
        # cure's resolve.
        self.assertEqual(len(written), 1)
        written_rec = json.loads((self.root / written[0]).read_text())
        self.assertEqual(written_rec["kind"], "resolve")
        payload, _heads, problem = baselinerecords.fold_baseline(self.root, CAP)
        self.assertEqual(problem, "")
        self.assertEqual(payload[0]["bytes"], 170)

    def test_a_discharge_against_a_standing_form_refuses_in_words(self):
        first = bank(
            self.root, CAP, {"path": "src/a.py", "bytes": 100}, {"path": "src/a.py"}
        )
        head = baselinerecords.record_digest(first)
        forked_raise(self.root, CAP, head, 150, "growth")
        record(
            self.root,
            CAP,
            {
                "baseline": CAP,
                "kind": "remove",
                "key": {"path": "src/a.py"},
                "after": [head],
                "entry": None,
            },
        )
        written, problem = baselinerecords.cure_forks(self.root, CAP)
        self.assertEqual(written, [])
        self.assertIn("genuine conflict", problem)
        self.assertIn("src/a.py", problem)
        # And the append refuses with the same words, not
        # the fold's fork text.
        _w, append_problem = baselinerecords.append_records(
            self.root, CAP, [{"path": "src/a.py", "bytes": 150}]
        )
        self.assertIn("genuine conflict", append_problem)

    def test_two_discharges_resolve_as_a_remove_chaining_both(self):
        first = bank(
            self.root, CAP, {"path": "src/a.py", "bytes": 100}, {"path": "src/a.py"}
        )
        head = baselinerecords.record_digest(first)
        record(
            self.root,
            CAP,
            {
                "baseline": CAP,
                "kind": "remove",
                "key": {"path": "src/a.py"},
                "after": [head],
                "entry": None,
            },
        )
        # The second discharge reaches the discharge by a
        # different chain (a restate first), so two distinct
        # remove heads stand forked over the entry.
        restate = {
            "baseline": CAP,
            "kind": "restate",
            "key": {"path": "src/a.py"},
            "after": [head],
            "entry": {"path": "src/a.py", "bytes": 100},
        }
        record(self.root, CAP, restate)
        record(
            self.root,
            CAP,
            {
                "baseline": CAP,
                "kind": "remove",
                "key": {"path": "src/a.py"},
                "after": [baselinerecords.record_digest(restate)],
                "entry": None,
            },
        )
        _payload, _heads, problem = baselinerecords.fold_baseline(self.root, CAP)
        self.assertIn("fork", problem)
        written, problem = baselinerecords.cure_forks(self.root, CAP)
        self.assertEqual(problem, "")
        self.assertEqual(len(written), 1)
        cure = json.loads((self.root / written[0]).read_text())
        self.assertEqual(cure["kind"], "remove")
        self.assertEqual(len(cure["after"]), 2)
        self.assertIsNone(cure["entry"])
        payload, _heads, problem = baselinerecords.fold_baseline(self.root, CAP)
        self.assertEqual(problem, "")
        self.assertEqual(payload, [])

    def test_a_dupe_fork_unions_the_path_sets(self):
        first = bank(
            self.root, CAP,
            {"dupe": "x.py", "paths": ["src/x.py"]},
            {"dupe": "x.py"},
        )
        head = baselinerecords.record_digest(first)
        for paths in (["src/x.py", "lib/x.py"], ["src/x.py", "app/x.py"]):
            record(
                self.root,
                CAP,
                {
                    "baseline": CAP,
                    "kind": "raise",
                    "key": {"dupe": "x.py"},
                    "after": [head],
                    "entry": {"dupe": "x.py", "paths": paths},
                },
            )
        written, problem = baselinerecords.cure_forks(self.root, CAP)
        self.assertEqual(problem, "")
        self.assertEqual(len(written), 1)
        payload, _heads, problem = baselinerecords.fold_baseline(self.root, CAP)
        self.assertEqual(problem, "")
        self.assertEqual(
            payload[0]["paths"], ["app/x.py", "lib/x.py", "src/x.py"]
        )

    def test_a_three_head_fork_chains_every_head(self):
        # Two raises over the banked head, and a third whose
        # chain names a head this tree never carried (a
        # branch merged from a tree that had already cured
        # its own copy): three standing heads, one resolve.
        head = self._fork()
        record(
            self.root,
            CAP,
            {
                "baseline": CAP,
                "kind": "raise",
                "key": {"path": "src/a.py"},
                "after": ["0" * 64],
                "entry": {
                    "path": "src/a.py",
                    "bytes": 160,
                    "raises": [
                        {"from": 100, "to": 160, "reason": "stray growth", "issue": "#1"}
                    ],
                },
            },
        )
        written, problem = baselinerecords.cure_forks(self.root, CAP)
        self.assertEqual(problem, "")
        self.assertEqual(len(written), 1)
        cure = json.loads((self.root / written[0]).read_text())
        self.assertEqual(len(cure["after"]), 3)
        payload, _heads, problem = baselinerecords.fold_baseline(self.root, CAP)
        self.assertEqual(problem, "")
        self.assertEqual(payload[0]["bytes"], 170)
        self.assertEqual(len(payload[0]["raises"]), 3)

    def test_a_whole_tree_records_nothing(self):
        bank(self.root, CAP, {"path": "src/a.py", "bytes": 100}, {"path": "src/a.py"})
        written, problem = baselinerecords.cure_forks(self.root, CAP)
        self.assertEqual((written, problem), ([], ""))
