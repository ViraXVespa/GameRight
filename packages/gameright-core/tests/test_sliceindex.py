"""Slice index tests (issue #1334): the session-plan index
format — parse/render round-trips, stable ids, and item
resolution for the carried trees' two declaration readers
(Python by ast, GDScript by func lines), with named refusals
instead of guesses for anything else."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from gameright.core import sliceindex as si
from slicetree import make_tree

TEXT = """### Identity

- door: core
- job: core.slice
- decides: yes

### Core

- C1 doc `protocol/slice.md` - job doc
- C2 func `src/alpha.py:alpha_fn` (L1-2) - the entry

### Candidates

- K3 doc `docs/core.md` - when: the change touches door-wide rules

### Card

door: core
"""


class IndexFormTests(unittest.TestCase):
    def test_render_parse_round_trip(self):
        idx = si.parse(TEXT)
        self.assertEqual(si.render(idx), TEXT if TEXT.endswith("\n") else TEXT)
        again = si.parse(si.render(idx))
        self.assertEqual([i.id for i in again.items], ["C1", "C2", "K3"])
        self.assertEqual(again.get("decides"), "yes")
        self.assertEqual(again.card, "door: core")

    def test_candidate_condition_prefix(self):
        idx = si.parse(TEXT)
        cand = idx.find("K3")
        self.assertFalse(cand.core)
        self.assertEqual(cand.note, "the change touches door-wide rules")
        self.assertIn("- when: the change touches door-wide rules", cand.line())

    def test_ids_are_stable_and_next_is_max_plus_one(self):
        idx = si.parse(TEXT)
        self.assertEqual(idx.next_id(True), "C4")
        self.assertEqual(idx.next_id(False), "K4")
        self.assertIs(idx.find("protocol/slice.md"), idx.find("C1"))

    def test_split_and_join_plan(self):
        kept, gathered = si.split_plan("# Session plan\n\n## Outcome\n\nx\n\n" + si.MARKER + "\n\n" + TEXT)
        self.assertIn("## Outcome", kept)
        self.assertTrue(si.join_plan(kept, si.parse(gathered)).startswith("# Session plan"))


class ResolveTests(unittest.TestCase):
    def setUp(self):
        self.root = make_tree()

    def test_func_resolves_by_ast(self):
        err, lines = si.resolve(self.root, si.Item("C1", "func", "src/alpha.py:beta_fn", True))
        self.assertEqual(err, "")
        self.assertIn("def beta_fn():", "\n".join(lines))

    def test_names_resolves_declared_names(self):
        err, lines = si.resolve(self.root, si.Item("C1", "names", "src/alpha.py", True))
        self.assertEqual(err, "")
        self.assertEqual(lines, ["alpha_fn, beta_fn"])

    def test_doc_heading_span(self):
        err, lines = si.resolve(self.root, si.Item("C1", "doc", "docs/core.md#Rules", True))
        self.assertEqual(err, "")
        self.assertIn("Be careful.", "\n".join(lines))

    def test_missing_declaration_is_named(self):
        err, _ = si.resolve(self.root, si.Item("C1", "func", "src/alpha.py:nope", True))
        self.assertIn("no declaration nope", err)

    def test_missing_file_is_named(self):
        err, _ = si.resolve(self.root, si.Item("C1", "file", "src/gone.py", True))
        self.assertIn("missing file", err)

    def test_unknown_kind_refuses(self):
        err, _ = si.resolve(self.root, si.Item("C1", "weird", "src/alpha.py", True))
        self.assertIn("unknown kind", err)

    def test_gdscript_readers(self):
        lines = ["extends Node", "", "func _ready():", "\tpass", "", "func helper(x):", "\treturn x"]
        self.assertEqual(si.gd_names(lines), ["_ready", "helper"])
        span = si.gd_span(lines, "helper")
        self.assertEqual(lines[span[0]:span[1]], ["func helper(x):", "\treturn x"])


if __name__ == "__main__":
    unittest.main()
