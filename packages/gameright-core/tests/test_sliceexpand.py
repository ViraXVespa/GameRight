"""Slice expand tests (issue #1334): the packet built from the
index — Approach first, core bodies, candidates listed with
their conditions, --check writing nothing, --only opening one
item, over-budget bodies listed with their --only and never
silently dropped, unresolved items named and failing the run,
and a named flow run's record cited as the Latest results'
source (GR #1347's inputs 2 and 3)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from gameright.core import sliceadjust, sliceexpand, sliceplan
from slicetree import make_worktree


class ExpandTests(unittest.TestCase):
    def setUp(self):
        self.root = make_worktree()
        found = sliceplan.build_plan(self.root, "core", "slice", "", "", "", True, "", False, False, False)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_check_passes_and_writes_nothing(self):
        found = sliceexpand.build_expand(self.root, True, "", [], 60000)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertFalse((self.root / "session-context.md").exists())

    def test_packet_carries_bodies_candidates_and_card(self):
        found = sliceexpand.build_expand(self.root, False, "", [], 60000, all_out=True)
        self.assertEqual(found.status, "PASS", found.lines)
        text = "\n".join(found.lines)
        self.assertIn("The slice job doc names", text)                 # core body pasted
        self.assertIn("alpha_fn, beta_fn", text)                      # names item pasted
        self.assertIn("when: the change touches door-wide rules", text)  # candidate listed
        self.assertIn("door: core", text)                             # the route card

    def test_only_opens_a_candidate(self):
        idx = sliceexpand.load(self.root)
        cand = next(i for i in idx.items if not i.core and i.ref == "docs/core.md")
        found = sliceexpand.build_expand(self.root, False, "", [cand.id], 60000)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn("The core door doc.", "\n".join(found.lines))

    def test_over_budget_bodies_are_listed_not_dropped(self):
        found = sliceexpand.build_expand(self.root, False, "", [], 10, all_out=True)
        text = "\n".join(found.lines)
        self.assertIn("over budget, open with `gameright slice expand --only", text)
        self.assertGreater(found.fields["skipped"], 0)

    def test_unresolved_item_fails_and_is_named(self):
        sliceadjust.build_adjust(self.root, "add-file", ["src/gone.py"], {"why": "a ghost"})
        found = sliceexpand.build_expand(self.root, False, "", [], 60000)
        self.assertEqual(found.status, "FAIL")
        self.assertIn("UNRESOLVED: missing file src/gone.py", "\n".join(found.lines))
        check = sliceexpand.build_expand(self.root, True, "", [], 60000)
        self.assertEqual(check.status, "FAIL")
        self.assertIn("src/gone.py", "\n".join(check.lines))

    def test_out_writes_the_packet_file(self):
        found = sliceexpand.build_expand(self.root, False, "session-context.md", [], 60000)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue((self.root / "session-context.md").is_file())

    def test_named_run_without_record_is_named_not_an_error(self):
        other = make_worktree()
        sliceplan.build_plan(other, "core", "slice", "", "", "", True, "run-9", False, False, False)
        found = sliceexpand.build_expand(other, False, "", [], 60000, all_out=True)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn("run run-9: no record stands", "\n".join(found.lines))


if __name__ == "__main__":
    unittest.main()
