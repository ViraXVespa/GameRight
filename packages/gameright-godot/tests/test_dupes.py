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


class DupesAllowRefusals(unittest.TestCase):
    """A malformed allow file refuses as a plain FAIL Report naming the
    file, never a traceback (audit F6/F11)."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = fixtures.dupes_tree(Path(self._tmp.name))
        self.allow = self.root / dupes_gate.DEFAULT_ALLOW
        self.allow.parent.mkdir(parents=True, exist_ok=True)

    def tearDown(self):
        self._tmp.cleanup()

    def gate_with(self, text: str):
        self.allow.write_text(text, encoding="utf-8")
        return dupes.run(self.root, gate=True)

    def test_malformed_allow_json_fails_plainly(self):
        rep = self.gate_with("not json {")
        self.assertEqual(rep.status, "FAIL")
        self.assertTrue(any(dupes_gate.DEFAULT_ALLOW in line and "JSON" in line
                            for line in rep.lines), rep.lines)

    def test_allow_not_a_list_fails_plainly(self):
        rep = self.gate_with('{"key": "x"}')
        self.assertEqual(rep.status, "FAIL")
        self.assertTrue(any("must hold a JSON list" in line for line in rep.lines), rep.lines)

    def test_allow_entry_without_key_fails_plainly(self):
        rep = self.gate_with('[{"kind": "run", "why": "no key here"}]')
        self.assertEqual(rep.status, "FAIL")
        self.assertTrue(any('has no "key"' in line for line in rep.lines), rep.lines)

    def test_allow_entry_with_nonstring_key_fails_plainly(self):
        rep = self.gate_with('[{"key": ["x"], "why": "w"}]')
        self.assertEqual(rep.status, "FAIL")
        self.assertTrue(any('"key" is not a string' in line for line in rep.lines), rep.lines)

    def test_load_allow_raises_data_file_error(self):
        from godot_qa.model import DataFileError

        self.allow.write_text("not json {", encoding="utf-8")
        with self.assertRaises(DataFileError):
            dupes_gate.load_allow(self.root)

    def test_load_allow_nonstring_key_raises_data_file_error(self):
        from godot_qa.model import DataFileError

        self.allow.write_text('[{"key": ["x"], "why": "w"}]', encoding="utf-8")
        with self.assertRaises(DataFileError):
            dupes_gate.load_allow(self.root)


if __name__ == "__main__":
    unittest.main()
