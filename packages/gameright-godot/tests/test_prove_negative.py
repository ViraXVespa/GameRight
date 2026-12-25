from provekit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.godot.prove import (
    dupes_check,
    format_check,
    script_cap,
    style_check,
    unused_check,
)
import fixtures
from provekit import write


class NegativeDisplayLimitTests(unittest.TestCase):
    """Round-11 audit F5: a negative --top/--limit sliced from the
    end and invented elided rows ("... 101 more rows" over a 3-row
    result). Both display limits now refuse plainly, the way the
    img/shot diff commands refuse a negative --tol/--max-ratio;
    honest values are the control (their elision counts are real).
    """

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(self._tmp.name)

    def test_dupes_negative_top_refused(self):
        tree = fixtures.dupes_tree(self.base / "dupes")
        found = dupes_check(tree, top=-100)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "negative-top")
        code, text = fixtures.run_cli(
            ["prove", "dupes", "--top", "-100", "--root", str(tree)], self.base)
        self.assertEqual(code, 1, text)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("--top must be 0 or more", text)
        self.assertNotIn("more rows", text)

    def test_dupes_honest_top_counts_real_elision(self):
        tree = fixtures.dupes_tree(self.base / "dupes")
        found = dupes_check(tree, top=1)
        body = "\n".join(found.lines)
        total = found.fields["findings"]
        self.assertIn(f"... {total - 1} more rows", body)

    def test_unused_negative_limit_refused(self):
        tree = fixtures.unused_tree(self.base / "unused")
        found = unused_check(tree, limit=-1)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "negative-limit")
        code, text = fixtures.run_cli(
            ["prove", "unused", "--limit", "-1", "--root", str(tree)], self.base)
        self.assertEqual(code, 1, text)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("--limit must be 0 or more", text)
        self.assertNotIn("more rows", text)

    def test_unused_honest_limit_runs(self):
        tree = fixtures.unused_tree(self.base / "unused")
        found = unused_check(tree, limit=1)
        self.assertNotEqual(found.fields.get("error"), "negative-limit")
        self.assertIn("... ", "\n".join(found.lines))


class NegativeThresholdTests(unittest.TestCase):
    """Round-14 audit F1: dupes' threshold options accepted
    negatives silently, and --min-lines -2 changed the findings
    (rows the default and 0/unset never report). Every threshold
    refuses plainly now, in the --top/--limit shape; script-cap's
    --limit had the same hole (a negative cap puts every script
    over it). Honest values are the control."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(self._tmp.name)

    def test_dupes_negative_thresholds_refused(self):
        tree = fixtures.dupes_tree(self.base / "dupes")
        for kw, error in (
            ({"min_lines": -2}, "negative-min-lines"),
            ({"min_block": -1}, "negative-min-block"),
            ({"min_run": -1}, "negative-min-run"),
            ({"min_clone": -1}, "negative-min-clone"),
            ({"gate_score": -5}, "negative-gate-score"),
        ):
            found = dupes_check(tree, **kw)
            self.assertEqual(found.status, "FAIL", (kw, found.lines))
            self.assertEqual(found.fields["error"], error)
        code, text = fixtures.run_cli(
            ["prove", "dupes", "--min-lines", "-2", "--root", str(tree)], self.base)
        self.assertEqual(code, 1, text)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("--min-lines must be 0 or more", text)

    def test_dupes_honest_thresholds_run(self):
        tree = fixtures.dupes_tree(self.base / "dupes")
        found = dupes_check(tree, min_lines=4, min_block=8, gate_score=12)
        self.assertNotIn("error", found.fields)
        self.assertGreater(found.fields["findings"], 0)

    def test_script_cap_negative_limit_refused(self):
        tree = self.base / "cap"
        write(tree, "scripts/a.gd", "extends Node\n")
        found = script_cap(tree, limit=-1)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "negative-limit")
        code, text = fixtures.run_cli(
            ["prove", "script-cap", "--limit", "-1", "--root", str(tree)], self.base)
        self.assertEqual(code, 1, text)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("--limit must be 0 or more", text)
        # Control: the same tree passes under the default cap.
        self.assertEqual(script_cap(tree).status, "PASS")
