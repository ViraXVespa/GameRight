from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from godot_qa import dupes, dupes_gate

import fixtures


class DupesFind(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = fixtures.dupes_tree(Path(self._tmp.name))

    def tearDown(self):
        self._tmp.cleanup()

    def rows(self, **kw):
        return dupes.find(self.root, **kw)

    def test_exact_group_found(self):
        exact = [r for r in self.rows() if r["kind"] == "exact"]
        self.assertEqual(len(exact), 1)
        self.assertEqual(exact[0]["copies"], 2)
        self.assertTrue(any("shared_work" in w for w in exact[0]["where"]))

    def test_shape_group_found(self):
        shape = [r for r in self.rows() if r["kind"] == "shape"]
        self.assertEqual(len(shape), 1, [r["kind"] for r in self.rows()])

    def test_run_found(self):
        runs = [r for r in self.rows() if r["kind"] == "run"]
        self.assertEqual(len(runs), 1)
        self.assertIn("scripts/run.gd", runs[0]["where"][0])

    def test_quiet_file_not_flagged(self):
        for r in self.rows():
            for w in r["where"]:
                self.assertNotIn("quiet.gd", w)

    def test_rows_have_stable_keys(self):
        rows = self.rows()
        self.assertTrue(rows)
        for r in rows:
            self.assertTrue(r["key"], r)
        again = self.rows()
        self.assertEqual([r["key"] for r in rows], [r["key"] for r in again])

    def test_min_lines_filters_small_funcs(self):
        rows = self.rows(min_lines=40)
        self.assertFalse([r for r in rows if r["kind"] in ("exact", "shape", "near")])


class DupesGate(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = fixtures.dupes_tree(Path(self._tmp.name))

    def tearDown(self):
        self._tmp.cleanup()

    def test_gate_fails_without_allow(self):
        rep = dupes.run(self.root, gate=True)
        self.assertEqual(rep.status, "FAIL")
        self.assertGreater(rep.fields["new"], 0)

    def test_gate_passes_with_allow_then_stale_fails(self):
        rows = dupes.find(self.root)
        gated = dupes_gate.gated(rows, 12)
        allow = [{"key": r["key"], "kind": r["kind"], "where": r["where"], "why": "fixture"} for r in gated]
        p = self.root / dupes_gate.DEFAULT_ALLOW
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(allow), encoding="utf-8")
        rep = dupes.run(self.root, gate=True)
        self.assertEqual(rep.status, "PASS", rep.lines)
        allow.append({"key": "deadbeefdead", "kind": "run", "where": [], "why": "gone"})
        p.write_text(json.dumps(allow), encoding="utf-8")
        rep = dupes.run(self.root, gate=True)
        self.assertEqual(rep.status, "FAIL")
        self.assertEqual(rep.fields["stale"], 1)

    def test_finder_mode_is_info(self):
        rep = dupes.run(self.root)
        self.assertEqual(rep.status, "INFO")
        self.assertEqual(rep.checker, "dupes")


if __name__ == "__main__":
    unittest.main()
