from lintkit import *  # noqa: F401,F403
import json
import unittest
from gameright.godot.lint import build_blanks, build_move, build_requal, build_split, collapse_blanks, live_gd
import fixtures  # noqa: E402
from test_lint_requal import FACADE, HELPER
from test_lint_move import GEAR_FACADE, GEAR_HELPER
from test_lint_split import STATIC_FACADE
from lintkit import TreeCase


class BlanksTests(TreeCase):
    def test_collapse_cases(self):
        cases = (
            (".py", 'X = """a\n\n\nb"""\n\n\n\ny = 1\n', 'X = """a\n\n\nb"""\n\ny = 1\n'),
            (".gd", 'const S := """\nx\n\n\ny\n"""\n\n\nvar z := 1\n', 'const S := """\nx\n\n\ny\n"""\n\nvar z := 1\n'),
            (".md", "# T\n\n\n```\na\n\n\nb\n```\n", "# T\n\n```\na\n\n\nb\n```\n"),
            (".md", "a\n\n\n\nb\n", "a\n\nb\n"),
        )
        for suffix, src, want in cases:
            with self.subTest(suffix=suffix):
                self.assertEqual(collapse_blanks(src, suffix), want)

    def test_blanks_run_and_idempotency(self):
        self.write("a.py", "x = 1\n\n\n\ny = 2\n")
        self.write("sub/b.md", "# T\n\n\n\nbody\n")
        self.write("design/changelog/old.md", "history\n\n\n\nkept\n")
        found = build_blanks(self.root, {})
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["changed"], 2)
        self.assertEqual(self.read("a.py"), "x = 1\n\ny = 2\n")
        self.assertEqual(self.read("design/changelog/old.md"), "history\n\n\n\nkept\n")
        again = build_blanks(self.root, {})
        self.assertEqual(again.fields["changed"], 0)

    def test_blanks_dry_run(self):
        self.write("a.py", "x = 1\n\n\n\ny = 2\n")
        before = self.snapshot()
        found = build_blanks(self.root, {"dry_run": True})
        self.assertEqual(found.fields["changed"], 1)
        self.assertEqual(self.snapshot(), before)

    def test_blanks_named_missing_path_fails_and_writes_nothing(self):
        # An explicitly named path that does not exist is a refusal
        # (the sibling writers fail the same situation plainly), not
        # a PASS over zero scanned files.
        self.write("a.py", "x = 1\n\n\n\ny = 2\n")
        before = self.snapshot()
        found = build_blanks(self.root, {"path": ["scripts/nope.gd"]})
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["changed"], 0)
        self.assertEqual(found.fields["scanned"], 0)
        self.assertIn("scripts/nope.gd", "\n".join(found.lines))
        self.assertEqual(self.snapshot(), before)

    def test_blanks_named_existing_path_still_runs(self):
        self.write("a.py", "x = 1\n\n\n\ny = 2\n")
        found = build_blanks(self.root, {"path": ["a.py"]})
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["changed"], 1)
        self.assertEqual(self.read("a.py"), "x = 1\n\ny = 2\n")

    def test_blanks_named_out_of_tree_file_fails_and_writes_nothing(self):
        # Round-12 audit F3: an explicitly named, EXISTING file
        # outside the tree (/etc/hostname in the audit) returned
        # PASS scanned=0 — the file was silently skipped, while a
        # missing path and a relative escape FAIL plainly. A named
        # path the command will not scan must FAIL the same way.
        self.write("a.py", "x = 1\n\n\n\ny = 2\n")
        outside = self.root.parent / "outside.py"
        outside.write_text("x = 1\n\n\n\ny = 2\n", encoding="utf-8")
        before = self.snapshot()
        found = build_blanks(self.root, {"path": [str(outside)]})
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["changed"], 0)
        self.assertEqual(found.fields["scanned"], 0)
        self.assertIn("named path is not in the tree", "\n".join(found.lines))
        self.assertEqual(self.snapshot(), before)
        # The out-of-tree file itself is untouched too.
        self.assertEqual(outside.read_text(encoding="utf-8"), "x = 1\n\n\n\ny = 2\n")

    def test_blanks_named_out_of_tree_directory_fails(self):
        # Round-12 audit F3, the directory half: a named directory
        # outside the tree was likewise scanned as zero files.
        found = build_blanks(self.root, {"path": [str(self.root.parent)]})
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["scanned"], 0)
        self.assertIn("named path is not in the tree", "\n".join(found.lines))

    def test_blanks_keeps_bom_and_crlf(self):
        self.write_bytes("c.gd", b"\xef\xbb\xbfextends Node\r\n\r\n\r\nfunc f() -> void:\r\n\tpass\r\n")
        found = build_blanks(self.root, {"path": ["c.gd"]})
        self.assertEqual(found.fields["changed"], 1)
        data = (self.root / "c.gd").read_bytes()
        self.assertTrue(data.startswith(b"\xef\xbb\xbf"))
        self.assertIn(b"\r\n\r\nfunc f()", data)
        self.assertNotIn(b"\r\n\r\n\r\n", data)


class LintCliTests(TreeCase):
    def test_lint_group_lists_and_blanks_dispatches(self):
        self.write("a.py", "x = 1\n\n\n\ny = 2\n")
        code, lines = fixtures.run_cli(["lint"], self.root / "logs", lines=True)
        self.assertEqual(code, 0)
        self.assertTrue(any("gameright lint split" in l for l in lines))
        code, lines = fixtures.run_cli(["lint", "blanks", "--root", str(self.root)], self.root / "logs", lines=True)
        self.assertEqual(code, 0)
        self.assertTrue(lines[-1].startswith("RESULT PASS changed=1"))
        self.assertEqual(self.read("a.py"), "x = 1\n\ny = 2\n")

    # Issue #310: split, move and requal were named only by the godot
    # package guard's id list — their behaviour was carried by the
    # build_* tests above, but no test dispatched the commands
    # themselves. These three dispatch them over the same fixtures.

    def test_split_dispatches_with_a_plan(self):
        self.write("project.godot", "config_version=5\n")
        self.write("scripts/brk.gd", STATIC_FACADE)
        plan = self.write("plan.json", json.dumps({"brk_walk": ["walk", "LIMIT"]}))
        code, lines = fixtures.run_cli(
            ["lint", "split", "scripts/brk.gd", "--root", str(self.root), "--plan", str(plan)],
            self.root / "logs", lines=True)
        self.assertEqual(code, 0, lines)
        self.assertTrue(lines[-1].startswith("RESULT PASS"), lines)
        self.assertIn("const LIMIT := 10", self.read("scripts/brk/brk_walk.gd"))

    def test_move_dispatches_list_cluster(self):
        self.write("project.godot", "config_version=5\n")
        self.write("scripts/old/gear.gd", GEAR_FACADE)
        self.write("scripts/old/gear/turn.gd", GEAR_HELPER)
        code, lines = fixtures.run_cli(
            ["lint", "move", "--root", str(self.root), "--list-cluster", "scripts/old/gear.gd"],
            self.root / "logs", lines=True)
        self.assertEqual(code, 0, lines)
        self.assertIn("scripts/old/gear.gd", lines)
        self.assertIn("scripts/old/gear/turn.gd", lines)

    def test_requal_dispatches_and_rewrites(self):
        self.write("project.godot", "config_version=5\n")
        self.write("scripts/fac.gd", FACADE)
        self.write("scripts/fac/help.gd", HELPER)
        code, lines = fixtures.run_cli(
            ["lint", "requal", "scripts/fac.gd", "--root", str(self.root)],
            self.root / "logs", lines=True)
        self.assertEqual(code, 0, lines)
        self.assertTrue(lines[-1].startswith("RESULT PASS"), lines)
        self.assertIn("changed=1", lines[-1])
        self.assertIn("\tHelp.walk()\n", self.read("scripts/fac.gd"))


if __name__ == "__main__":
    unittest.main()
