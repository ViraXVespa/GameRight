from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from godot_qa import unused

import fixtures


class UnusedSweep(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = fixtures.unused_tree(Path(self._tmp.name))
        self.res = unused.sweep(self.root)

    def tearDown(self):
        self._tmp.cleanup()

    def rows(self, kind):
        return self.res["rows"].get(kind, [])

    def test_orphan_file_found(self):
        orphans = {r["rel"] for r in self.rows("orphan_file")}
        self.assertIn("scripts/orphan.gd", orphans)
        self.assertNotIn("scripts/helper.gd", orphans)
        self.assertNotIn("scripts/main.gd", orphans)

    def test_dead_func_is_unused(self):
        dead = {(r["rel"], r["name"]) for r in self.rows("unused")}
        self.assertIn(("scripts/helper.gd", "dead_fn"), dead)
        # The held func is still reported as a row; the hold only keeps
        # it out of the verified set (see test_held_fn_refused_not_verified).
        self.assertIn(("scripts/c.gd", "held_fn"), dead)

    def test_live_funcs_not_reported(self):
        reported = {(r["rel"], r["name"]) for kind in ("unused", "shadowed", "dead_chain")
                    for r in self.rows(kind)}
        self.assertNotIn(("scripts/helper.gd", "used_fn"), reported)
        self.assertNotIn(("scripts/main.gd", "_on_pressed"), reported)  # scene connection root
        self.assertNotIn(("scripts/c.gd", "called_fn"), reported)

    def test_virtuals_never_reported(self):
        for kind_rows in self.res["rows"].values():
            for r in kind_rows:
                self.assertNotIn(r["name"], ("_ready", "_process", "_init"))

    def test_dead_const_is_a_decl_row(self):
        decls = {(a, c) for a, _b, c, _n in self.res["legacy"]["decl"]}
        self.assertIn(("scripts/helper.gd", "NEVER_CONST"), decls)

    def test_held_fn_refused_not_verified(self):
        verified = {(r["rel"], r["name"]) for r in self.res["verified"]}
        refused = {(r["rel"], r["name"]): r["refuse"] for r in self.res["refused"]}
        self.assertNotIn(("scripts/c.gd", "held_fn"), verified)
        self.assertIn(("scripts/c.gd", "held_fn"), refused)
        self.assertTrue(refused[("scripts/c.gd", "held_fn")].startswith("held"))

    def test_orphan_and_dead_fn_are_verified(self):
        verified = {(r["rel"], r["name"]) for r in self.res["verified"]}
        self.assertIn(("scripts/helper.gd", "dead_fn"), verified)
        self.assertIn(("scripts/orphan.gd", "orphan.gd"), verified)

    def test_run_report_shape(self):
        rep = unused.run(self.root)
        self.assertEqual(rep.checker, "unused")
        self.assertEqual(rep.status, "PASS")
        self.assertEqual(rep.counts["orphan_file"], 1)
        self.assertEqual(rep.counts["unused"], 2)  # dead_fn + held_fn (a row; only verification is held)
        self.assertGreaterEqual(rep.counts["apply_ready"], 2)
        self.assertTrue(rep.result_line().startswith("RESULT PASS"))


class SharedVirtualSet(unittest.TestCase):
    def test_unused_uses_graphs_virtual_set(self):
        # Issue #316: one shared definition. If unused grows its own copy
        # again, the two scans drift apart and the sweep flags live
        # engine/plugin hooks (e.g. _export_file) as dead.
        from godot_qa import graph
        self.assertIs(unused.VIRTUAL, graph.VIRTUAL)


class UnusedHoldRefusals(unittest.TestCase):
    """A malformed hold file refuses as a plain FAIL Report naming the
    file, never a traceback (audit F7/F11). The fixture tree's own
    hold file is well-formed; each test overwrites it."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = fixtures.unused_tree(Path(self._tmp.name))
        self.hold = self.root / "tools/data/unused_hold.json"

    def tearDown(self):
        self._tmp.cleanup()

    def run_with(self, text: str):
        self.hold.write_text(text, encoding="utf-8")
        return unused.run(self.root)

    def test_malformed_hold_json_fails_plainly(self):
        rep = self.run_with('{"hold": [')
        self.assertEqual(rep.status, "FAIL")
        self.assertTrue(any("unused_hold.json" in line and "JSON" in line
                            for line in rep.lines), rep.lines)

    def test_hold_not_an_object_fails_plainly(self):
        rep = self.run_with('[{"path": "a.gd", "name": "f", "why": "w"}]')
        self.assertEqual(rep.status, "FAIL")
        self.assertTrue(any('"hold" list' in line for line in rep.lines), rep.lines)

    def test_hold_entry_missing_keys_fails_plainly(self):
        rep = self.run_with('{"hold": [{"path": "a.gd"}]}')
        self.assertEqual(rep.status, "FAIL")
        self.assertTrue(any('"path", "name" and "why"' in line for line in rep.lines), rep.lines)

    def test_hold_object_without_hold_key_fails_plainly(self):
        # An object with no "hold" list at all (a typo'd key, an
        # unrelated object) must refuse, not silently hold nothing
        # while the sweep marks the held names apply-ready.
        rep = self.run_with('{"files": [5]}')
        self.assertEqual(rep.status, "FAIL")
        self.assertTrue(any('"hold" list' in line for line in rep.lines), rep.lines)

    def test_hold_entry_with_nonstring_fields_fails_plainly(self):
        for entry in ('{"path": ["x"], "name": "n", "why": "w"}',
                      '{"path": "a.gd", "name": ["n"], "why": "w"}',
                      '{"path": "a.gd", "name": "n", "why": ["w"]}'):
            rep = self.run_with('{"hold": [%s]}' % entry)
            self.assertEqual(rep.status, "FAIL", entry)
            self.assertTrue(any("is not a string" in line for line in rep.lines),
                            (entry, rep.lines))

    def test_load_hold_raises_data_file_error(self):
        from godot_qa import graph
        from godot_qa.model import DataFileError

        self.hold.write_text('{"hold": [', encoding="utf-8")
        with self.assertRaises(DataFileError):
            graph.load_hold(self.root)

    def test_load_hold_nonstring_field_raises_data_file_error(self):
        from godot_qa import graph
        from godot_qa.model import DataFileError

        self.hold.write_text('{"hold": [{"path": ["x"], "name": "n", "why": "w"}]}',
                             encoding="utf-8")
        with self.assertRaises(DataFileError):
            graph.load_hold(self.root)

    def test_load_hold_missing_key_raises_data_file_error(self):
        from godot_qa import graph
        from godot_qa.model import DataFileError

        self.hold.write_text('{"holds": []}', encoding="utf-8")
        with self.assertRaises(DataFileError):
            graph.load_hold(self.root)


if __name__ == "__main__":
    unittest.main()
