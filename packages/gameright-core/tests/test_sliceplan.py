"""Slice plan/start tests (issue #1334): the mechanical seed
keyed on the carried map — the address judged before writing
and again on read-back, the kept heads never dropped by a
refresh, the delta replayed, and `start` printing the card's
standing law (GR #1358's runs, carry-preserve item 5)."""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from gameright.core import sliceadjust, sliceplan
from slicetree import make_tree, make_worktree


def _seed(root, **kw):
    args = dict(door="core", job="slice", area="", mode="", task="",
                decides=True, run="", refresh=False, clean=False, dry_run=False)
    args.update(kw)
    return sliceplan.build_plan(root, **args)


class SeedTests(unittest.TestCase):
    def setUp(self):
        self.root = make_worktree()

    def test_seed_writes_card_from_the_map(self):
        found = _seed(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        text = (self.root / "session-plan.md").read_text(encoding="utf-8")
        self.assertIn("- door: core", text)
        self.assertIn("- job: core.slice", text)
        self.assertIn("`protocol/slice.md`", text)          # job doc in core
        self.assertIn("`src/alpha.py`", text)           # key file as names
        self.assertIn("when: the change touches door-wide rules", text)  # door doc candidate
        self.assertIn("src/missing.py", text)           # unresolved named in the identity
        self.assertIn("## Card", text)

    def test_undeclared_door_refuses_naming_the_miss(self):
        found = _seed(self.root, door="cor", job="")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields.get("error"), "address-unresolved")
        self.assertIn("door 'cor' is not declared", "\n".join(found.lines))
        self.assertFalse((self.root / "session-plan.md").exists())

    def test_job_the_door_does_not_carry_refuses(self):
        found = _seed(self.root, job="nope")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("job 'nope' is not carried by door 'core'", "\n".join(found.lines))

    def test_dry_run_writes_nothing(self):
        found = _seed(self.root, dry_run=True)
        self.assertEqual(found.status, "PASS")
        self.assertFalse((self.root / "session-plan.md").exists())

    def test_refresh_keeps_kept_heads_and_replays_delta(self):
        _seed(self.root)
        plan = self.root / "session-plan.md"
        text = plan.read_text(encoding="utf-8")
        plan.write_text(text.replace("(one line: what will be observably different, and how to measure it)",
                                     "the slice door stands documented"), encoding="utf-8")
        done = sliceadjust.build_adjust(self.root, "add-func", ["src/alpha.py", "beta_fn"], {"why": "needed"})
        self.assertEqual(done.status, "PASS", done.lines)
        found = _seed(self.root, refresh=True)
        self.assertEqual(found.status, "PASS", found.lines)
        after = plan.read_text(encoding="utf-8")
        self.assertIn("the slice door stands documented", after)   # kept head kept
        self.assertIn("src/alpha.py:beta_fn", after)               # delta replayed


class StartTests(unittest.TestCase):
    def setUp(self):
        self.root = make_worktree()

    def _ctx(self, **args):
        base = dict(door="", job="", area="", mode="", task="", run="", no_decides=False,
                    root=str(self.root))
        base.update(args)
        return SimpleNamespace(args=SimpleNamespace(**base), out=[], root=self.root)

    def test_start_seeds_and_prints_the_law(self):
        ctx = self._ctx(job="core.slice")
        status, _ = sliceplan.start(ctx)
        self.assertEqual(status, "PASS")
        out = "\n".join(ctx.out)
        self.assertIn("Write Outcome, Open questions, Changed files and Latest results", out)
        self.assertIn("- job: core.slice", out)

    def test_start_on_standing_card_prints_law_and_writes_nothing(self):
        _seed(self.root)
        before = (self.root / "session-plan.md").read_bytes()
        ctx = self._ctx()
        status, fields = sliceplan.start(ctx)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields.get("state"), "standing")
        out = "\n".join(ctx.out)
        self.assertIn("Approach is the edit in the order to type it", out)
        self.assertIn("- door: core", out)
        self.assertEqual((self.root / "session-plan.md").read_bytes(), before)


    def test_plan_refuses_outside_a_slice_worktree(self):
        main = make_tree()
        found = sliceplan.build_plan(main, "core", "slice", "", "", "", True, "", False, False, False)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields.get("error"), "not-a-worktree")
        self.assertFalse((main / "session-plan.md").exists())


if __name__ == "__main__":
    unittest.main()
