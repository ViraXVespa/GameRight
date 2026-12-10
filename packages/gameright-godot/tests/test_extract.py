"""The extract gate (issue #281): the demo's gated extract flow as a
read-only judge over one named proposal.

Each gate gets its refusal pinned: proposal shape, measured
duplication (including the below-bar look-alike and the confessed
pair's first-class INFO), the do-not-merge list, and the receiving
owner's floor — plus the arithmetic a PASS shows.
"""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import fixtures
from gameright.godot.prove import extract_check
from godot_qa import dupes, dupes_gate, extract
from godot_qa.model import DataFileError


def _row(root: Path, kind: str) -> dict:
    return next(r for r in dupes.find(root) if r["kind"] == kind)


class ExtractTree(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = fixtures.dupes_tree(Path(self._tmp.name))
        fixtures.write(
            self.root,
            "scripts/owner.gd",
            "extends RefCounted\n\nstatic func host() -> void:\n\tpass\n",
        )
        # The near group (score 15) clears the default gate bar;
        # the exact group (score 5) stands under it.
        self.near = _row(self.root, "near")
        self.exact = _row(self.root, "exact")

    def tearDown(self):
        self._tmp.cleanup()

    def write_data(self, rel: str, text: str) -> None:
        fixtures.write(self.root, rel, text)


class ExtractPass(ExtractTree):
    def test_pass_existing_owner_with_arithmetic(self):
        rep = extract.run(self.root, key=self.near["key"], owner="scripts/owner.gd")
        self.assertEqual(rep.status, "PASS", rep.lines)
        owner_bytes = (self.root / "scripts/owner.gd").stat().st_size
        a_lines = (self.root / "scripts/a.gd").read_bytes().splitlines(keepends=True)
        moved = sum(len(line) for line in a_lines[2:7])  # first copy: a.gd lines 3-7
        self.assertEqual(rep.fields["owner_bytes"], owner_bytes)
        self.assertEqual(rep.fields["moved_bytes"], moved)
        self.assertEqual(rep.fields["after_bytes"], owner_bytes + moved)
        self.assertEqual(rep.fields["limit"], 10_000)
        self.assertTrue(any("gate owner floor" in line for line in rep.lines))

    def test_owner_holding_a_copy_does_not_grow(self):
        rep = extract.run(self.root, key=self.near["key"], owner="scripts/a.gd")
        self.assertEqual(rep.status, "PASS", rep.lines)
        size = (self.root / "scripts/a.gd").stat().st_size
        self.assertEqual(rep.fields["after_bytes"], size)
        self.assertGreater(rep.fields["moved_bytes"], 0)
        self.assertTrue(any("already holds a copy" in line for line in rep.lines))

    def test_pass_new_module(self):
        rep = extract.run(self.root, key=self.near["key"], new_module="scripts/shared.gd")
        self.assertEqual(rep.status, "PASS", rep.lines)
        self.assertEqual(rep.fields["owner_bytes"], 0)
        self.assertEqual(rep.fields["after_bytes"], rep.fields["moved_bytes"])

    def test_span_bytes_measures_the_named_lines(self):
        p = self.root / "scripts" / "owner.gd"
        self.assertEqual(
            extract._span_bytes(self.root, "scripts/owner.gd:1-2"),
            len("extends RefCounted\n") + 1,
        )
        self.assertEqual(
            extract._span_bytes(self.root, "scripts/owner.gd:3-4"),
            len("static func host() -> void:\n") + len("\tpass\n"),
        )
        self.assertGreater(p.stat().st_size, 0)


class ExtractShapeRefusals(ExtractTree):
    def test_both_owners_refused(self):
        rep = extract.run(
            self.root, key=self.near["key"], owner="scripts/owner.gd",
            new_module="scripts/shared.gd",
        )
        self.assertEqual(rep.status, "FAIL")
        self.assertEqual(rep.fields["error"], "two-owners")

    def test_no_owner_refused(self):
        rep = extract.run(self.root, key=self.near["key"])
        self.assertEqual(rep.status, "FAIL")
        self.assertEqual(rep.fields["error"], "no-owner")

    def test_missing_owner_refused_with_the_remedy(self):
        rep = extract.run(self.root, key=self.near["key"], owner="scripts/nope.gd")
        self.assertEqual(rep.status, "FAIL")
        self.assertEqual(rep.fields["error"], "owner-missing")
        self.assertTrue(any("name it as the new module" in line for line in rep.lines))

    def test_existing_new_module_refused(self):
        rep = extract.run(self.root, key=self.near["key"], new_module="scripts/a.gd")
        self.assertEqual(rep.status, "FAIL")
        self.assertEqual(rep.fields["error"], "module-exists")

    def test_owner_outside_the_tree_refused(self):
        rep = extract.run(self.root, key=self.near["key"], owner="../outside.gd")
        self.assertEqual(rep.status, "FAIL")
        self.assertEqual(rep.fields["error"], "owner-outside-tree")

    def test_no_proposal_is_info_not_a_verdict(self):
        rep = extract.run(self.root)
        self.assertEqual(rep.status, "INFO")
        self.assertEqual(rep.fields["error"], "no-proposal")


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


class ExtractBridge(ExtractTree):
    def test_no_key_refused_before_anything(self):
        found = extract_check(self.root, owner="scripts/owner.gd")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "no-key")

    def test_negative_limit_refused(self):
        found = extract_check(
            self.root, key=self.near["key"], owner="scripts/owner.gd", limit=-1
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "negative-limit")

    def test_zero_limit_refused(self):
        found = extract_check(
            self.root, key=self.near["key"], owner="scripts/owner.gd", limit=0
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "zero-limit")

    def test_missing_root_is_the_house_info(self):
        # _missing_root's shape, shared with dupes/unused: INFO and
        # "nothing was searched", not a verdict on the proposal.
        found = extract_check(
            self.root / "gone", key=self.near["key"], owner="scripts/owner.gd"
        )
        self.assertEqual(found.status, "INFO")
        self.assertTrue(any("Root not found" in line for line in found.lines))

    def test_bridge_pass_matches_kit_fields(self):
        found = extract_check(self.root, key=self.near["key"], owner="scripts/owner.gd")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["key"], self.near["key"])
        self.assertEqual(found.fields["limit"], 10_000)


if __name__ == "__main__":
    unittest.main()
