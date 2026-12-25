from lintkit import *  # noqa: F401,F403
from gameright.godot.lint import build_blanks, build_move, build_requal, build_split, collapse_blanks, live_gd
from lintkit import TreeCase


FACADE = (
    "extends Node\n\n"
    'const Help := preload("res://scripts/fac/help.gd")\n\n'
    "func go() -> void:\n"
    "\twalk()\n"
    "\tprint(NAME)\n"
    "\t# walk() is the mover\n"
)


HELPER = (
    "extends Object\n\n"
    'const NAME := "fac"\n\n'
    "static func walk() -> void:\n"
    "\tpass\n"
)


class LiveGdRootsTests(TreeCase):
    """Issue #64: the lint group's live set is the same code-roots
    universe the checks verdict over — a tree that declares its
    roots (design/routes.yaml code_roots) has its real code seen."""

    def test_default_roots_without_a_declaration(self):
        self.write("scripts/a.gd", "extends Node\n")
        self.write("src/b.gd", "extends Node\n")
        rels = [p.relative_to(self.root).as_posix() for p in live_gd(self.root)]
        self.assertEqual(rels, ["scripts/a.gd"])

    def test_declared_src_roots_are_the_live_set(self):
        self.write("design/routes.yaml", "code_roots: [src]\n")
        self.write("scripts/a.gd", "extends Node\n")
        self.write("src/b.gd", "extends Node\n")
        rels = [p.relative_to(self.root).as_posix() for p in live_gd(self.root)]
        self.assertEqual(rels, ["src/b.gd"])


class RequalTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("project.godot", "config_version=5\n")
        self.write("scripts/fac.gd", FACADE)
        self.write("scripts/fac/help.gd", HELPER)

    def requal(self, **opts):
        opts.setdefault("sym", [])
        return build_requal(self.root, "scripts/fac.gd", opts)

    def test_rewrite_qualifies_code_only(self):
        found = self.requal()
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["changed"], 1)
        text = self.read("scripts/fac.gd")
        self.assertIn("\tHelp.walk()\n", text)
        self.assertIn("\tprint(Help.NAME)\n", text)
        self.assertIn("\t# walk() is the mover\n", text)  # comment left as is

    def test_all_rewrites_comments_too(self):
        found = self.requal(all=True)
        self.assertEqual(found.status, "PASS")
        self.assertIn("# Help.walk() is the mover", self.read("scripts/fac.gd"))

    def test_check_fails_before_and_passes_after(self):
        before = self.snapshot()
        found = self.requal(check=True)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["problems"], 2)
        self.assertTrue(any(l.startswith("BARE scripts/fac.gd:") for l in found.lines))
        self.assertEqual(self.snapshot(), before)  # check edits nothing
        self.requal()
        self.assertEqual(self.requal(check=True).status, "PASS")

    def test_second_run_is_a_noop(self):
        self.requal()
        mid = self.snapshot()
        found = self.requal()
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["changed"], 0)
        self.assertEqual(self.snapshot(), mid)

    def test_dry_run_writes_nothing(self):
        before = self.snapshot()
        found = self.requal(dry_run=True)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["changed"], 1)
        self.assertEqual(self.snapshot(), before)

    def test_manual_sym(self):
        self.write("scripts/plain.gd", "extends Node\n\nfunc go() -> void:\n\twalk()\n")
        found = build_requal(self.root, "scripts/plain.gd", {"sym": ["walk=Help"]})
        self.assertEqual(found.status, "PASS")
        self.assertIn("\tHelp.walk()\n", self.read("scripts/plain.gd"))

    def test_bad_sym_is_refused(self):
        before = self.snapshot()
        found = self.requal(sym=["walkHelp"])
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(self.snapshot(), before)

    def test_missing_file_is_refused(self):
        before = self.snapshot()
        found = build_requal(self.root, "scripts/nope.gd", {"sym": []})
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(self.snapshot(), before)

    def test_ambiguous_name_is_noted_not_rewritten(self):
        self.write("scripts/fac/help2.gd", "extends Object\n\nstatic func walk() -> void:\n\tpass\n")
        self.write(
            "scripts/fac.gd",
            FACADE.replace(
                'const Help := preload("res://scripts/fac/help.gd")',
                'const Help := preload("res://scripts/fac/help.gd")\nconst Help2 := preload("res://scripts/fac/help2.gd")',
            ),
        )
        found = self.requal()
        self.assertEqual(found.status, "PASS")
        self.assertTrue(any("ambiguous walk" in l for l in found.lines))
        self.assertIn("\twalk()\n", self.read("scripts/fac.gd"))


class RequalBadCallerTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("project.godot", "config_version=5\n")
        self.write(
            "scripts/a.gd",
            "extends Node\n\nfunc foo() -> void:\n\tpass\n\nfunc bar() -> void:\n\tpass\n",
        )
        self.write(
            "scripts/b.gd",
            'extends Node\n\nconst A := preload("res://scripts/a.gd")\n\nfunc f() -> void:\n\tA.foo()\n',
        )
        self.git_init_commit()
        # foo is removed from a.gd after the commit; b.gd still calls it.
        self.write("scripts/a.gd", "extends Node\n\nfunc bar() -> void:\n\tpass\n")

    def test_check_reports_the_dangling_caller(self):
        found = build_requal(self.root, "scripts/a.gd", {"sym": [], "check": True})
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("BAD-CALLER scripts/b.gd" in l and "A.foo" in l for l in found.lines))
