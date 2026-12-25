from __future__ import annotations
from extractkit import *  # noqa: F401,F403
import json
import tempfile
import unittest
from pathlib import Path
from godot_qa import dupes, dupes_gate, extract
from godot_qa.model import DataFileError
from extractkit import ExtractTree, _row


class ExtractMeasuredGate(ExtractTree):
    def test_unknown_key_refused(self):
        rep = extract.run(self.root, key="deadbeefdead", owner="scripts/owner.gd")
        self.assertEqual(rep.status, "FAIL")
        self.assertEqual(rep.fields["error"], "unknown-key")
        self.assertTrue(any("prove dupes --gate" in line for line in rep.lines))

    def test_below_bar_lookalike_refused(self):
        rep = extract.run(self.root, key=self.exact["key"], owner="scripts/owner.gd")
        self.assertEqual(rep.status, "FAIL")
        self.assertEqual(rep.fields["error"], "below-bar")
        self.assertTrue(any("near-identical bar" in line for line in rep.lines))

    def test_run_row_always_clears_the_bar(self):
        run_row = _row(self.root, "run")
        rep = extract.run(
            self.root, key=run_row["key"], owner="scripts/owner.gd", gate_score=10_000
        )
        self.assertEqual(rep.status, "PASS", rep.lines)

    def test_confessed_pair_is_info_with_its_why(self):
        allow = [
            {
                "key": self.near["key"],
                "kind": self.near["kind"],
                "where": self.near["where"],
                "why": "two delivery shapes, kept apart deliberately",
            }
        ]
        self.write_data(dupes_gate.DEFAULT_ALLOW, json.dumps(allow))
        rep = extract.run(self.root, key=self.near["key"], owner="scripts/owner.gd")
        self.assertEqual(rep.status, "INFO", rep.lines)
        self.assertEqual(rep.fields["confessed"], 1)
        self.assertTrue(
            any("two delivery shapes, kept apart deliberately" in line for line in rep.lines)
        )


class ExtractDoNotMerge(ExtractTree):
    def test_listed_pair_refused_with_its_why(self):
        self.write_data(
            dupes_gate.DEFAULT_DO_NOT_MERGE,
            json.dumps(
                [{"files": ["scripts/a.gd", "scripts/b.gd"],
                  "why": "look-alikes, different flows"}]
            ),
        )
        rep = extract.run(self.root, key=self.near["key"], owner="scripts/owner.gd")
        self.assertEqual(rep.status, "FAIL")
        self.assertEqual(rep.fields["error"], "do-not-merge")
        self.assertTrue(any("look-alikes, different flows" in line for line in rep.lines))
        self.assertTrue(any("User override" in line for line in rep.lines))

    def test_unrelated_pair_does_not_bind(self):
        self.write_data(
            dupes_gate.DEFAULT_DO_NOT_MERGE,
            json.dumps(
                [{"files": ["scripts/a.gd", "scripts/quiet.gd"], "why": "not this cluster"}]
            ),
        )
        rep = extract.run(self.root, key=self.near["key"], owner="scripts/owner.gd")
        self.assertEqual(rep.status, "PASS", rep.lines)

    def test_malformed_list_fails_plainly(self):
        self.write_data(
            dupes_gate.DEFAULT_DO_NOT_MERGE,
            '[{"files": ["scripts/a.gd"], "why": "one file is not a pair"}]',
        )
        rep = extract.run(self.root, key=self.near["key"], owner="scripts/owner.gd")
        self.assertEqual(rep.status, "FAIL")
        self.assertTrue(
            any(dupes_gate.DEFAULT_DO_NOT_MERGE in line for line in rep.lines), rep.lines
        )


class DoNotMergeLoader(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.rel = dupes_gate.DEFAULT_DO_NOT_MERGE

    def tearDown(self):
        self._tmp.cleanup()

    def load_with(self, text: str):
        p = self.root / self.rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        return dupes_gate.load_do_not_merge(self.root)

    def test_absent_file_is_an_empty_list(self):
        self.assertEqual(dupes_gate.load_do_not_merge(self.root), [])

    def test_malformed_json_raises(self):
        with self.assertRaises(DataFileError):
            self.load_with("not json {")

    def test_non_list_raises(self):
        with self.assertRaises(DataFileError):
            self.load_with('{"files": ["a.gd", "b.gd"], "why": "x"}')

    def test_files_not_a_pair_raises(self):
        with self.assertRaises(DataFileError):
            self.load_with('[{"files": ["a.gd", "a.gd"], "why": "same file twice"}]')

    def test_entry_without_why_raises(self):
        with self.assertRaises(DataFileError):
            self.load_with('[{"files": ["a.gd", "b.gd"]}]')

    def test_hit_needs_both_files(self):
        entries = [{"files": ["a.gd", "b.gd"], "why": "w"}]
        self.assertIsNone(dupes_gate.do_not_merge_hit(entries, ["a.gd", "c.gd"]))
        self.assertIs(
            dupes_gate.do_not_merge_hit(entries, ["a.gd", "b.gd", "c.gd"]), entries[0]
        )


class ExtractFloorGate(ExtractTree):
    def test_owner_over_floor_refused_with_numbers(self):
        rep = extract.run(
            self.root, key=self.near["key"], owner="scripts/owner.gd", limit=100
        )
        self.assertEqual(rep.status, "FAIL")
        self.assertEqual(rep.fields["error"], "owner-over-floor")
        self.assertGreaterEqual(rep.fields["after_bytes"], 100)
        self.assertTrue(any("under the floor" in line for line in rep.lines))

    def test_new_module_born_over_floor_refused(self):
        rep = extract.run(
            self.root, key=self.near["key"], new_module="scripts/shared.gd", limit=50
        )
        self.assertEqual(rep.status, "FAIL")
        self.assertEqual(rep.fields["error"], "owner-over-floor")
