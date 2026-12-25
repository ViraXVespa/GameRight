"""Slice adjust tests (issue #1334): the index's only writer —
every op logged to the delta, the Approach's form refusals, and
the weighing refusal GR #1347 directed (a decision-bearing
card's Approach without a weighing is refused; the opt-out is
the seed's --no-decides, standing in the identity)."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from gameright.core import sliceadjust, sliceplan
from slicetree import make_worktree


class AdjustTests(unittest.TestCase):
    def setUp(self):
        self.root = make_worktree()
        found = sliceplan.build_plan(self.root, "core", "slice", "", "", "", True, "", False, False, False)
        self.assertEqual(found.status, "PASS", found.lines)

    def _delta(self):
        path = self.root / "_logs" / "gather" / "delta.jsonl"
        return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines()] if path.is_file() else []

    def test_add_func_lands_and_logs(self):
        found = sliceadjust.build_adjust(self.root, "add-func", ["src/alpha.py", "beta_fn"], {"why": "the entry"})
        self.assertEqual(found.status, "PASS", found.lines)
        rows = self._delta()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["op"], "add-func")
        self.assertEqual(rows[0]["ref"], "src/alpha.py:beta_fn")
        self.assertIn("src/alpha.py:beta_fn", (self.root / "session-plan.md").read_text(encoding="utf-8"))

    def test_candidate_without_condition_refused(self):
        found = sliceadjust.build_adjust(self.root, "add-func", ["src/alpha.py", "beta_fn"], {"cand": True})
        self.assertEqual(found.status, "FAIL")
        self.assertIn("a candidate needs --when", "\n".join(found.lines))
        self.assertEqual(self._delta(), [])

    def test_promote_keeps_the_id(self):
        loaded = sliceadjust.load(self.root)
        cand = next(i for i in loaded[1].items if not i.core)
        found = sliceadjust.build_adjust(self.root, "promote", [cand.id], {"why": "now core"})
        self.assertEqual(found.status, "PASS", found.lines)
        after = sliceadjust.load(self.root)[1].find(cand.id)
        self.assertTrue(after.core)

    def test_approach_without_weighing_refused_while_decides(self):
        found = sliceadjust.build_adjust(self.root, "approach", [], {"text": "edit alpha first"})
        self.assertEqual(found.status, "FAIL")
        self.assertIn("decides: yes", "\n".join(found.lines))

    def test_approach_with_weighing_lands(self):
        found = sliceadjust.build_adjust(
            self.root, "approach", [],
            {"text": "edit alpha first", "weighing": "costs: none priced; presumptions: the map is current; "
             "what would change it: a second door needing the same body"})
        self.assertEqual(found.status, "PASS", found.lines)
        text = (self.root / "session-plan.md").read_text(encoding="utf-8")
        self.assertIn("edit alpha first", text)
        self.assertIn("**Weighing.**", text)

    def test_approach_form_refusals(self):
        for text in ("x" * 4001, "## a heading\nbody"):
            found = sliceadjust.build_adjust(
                self.root, "approach", [], {"text": text, "weighing": "w"})
            self.assertEqual(found.status, "FAIL", text[:20])

    def test_no_decides_card_needs_no_weighing(self):
        other = make_worktree()
        sliceplan.build_plan(other, "core", "slice", "", "", "", False, "", False, False, False)
        found = sliceadjust.build_adjust(other, "approach", [], {"text": "just do it"})
        self.assertEqual(found.status, "PASS", found.lines)

    def test_batch_ops_apply_in_order(self):
        found = sliceadjust.build_adjust(
            self.root, "batch", [], {},
            batch_ops=["add-names src/beta.py --why the rest", "promote C1 --why first"])
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(len(self._delta()), 2)

    def test_report_halt_stands(self):
        found = sliceadjust.build_adjust(self.root, "report", [], {"text": "not ready", "halt": "the map lies"})
        self.assertEqual(found.status, "FAIL")  # a halt reports as a fail, by form
        self.assertTrue((self.root / "_logs" / "gather" / "halt").is_file())
        self.assertIn("the map lies", (self.root / "_logs" / "gather" / "report.md").read_text(encoding="utf-8"))

    def test_dry_run_writes_nothing(self):
        before = (self.root / "session-plan.md").read_bytes()
        found = sliceadjust.build_adjust(self.root, "add-names", ["src/beta.py"], {"dry_run": True})
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual((self.root / "session-plan.md").read_bytes(), before)
        self.assertEqual(self._delta(), [])


if __name__ == "__main__":
    unittest.main()
