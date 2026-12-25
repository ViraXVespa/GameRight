from filecapkit import *  # noqa: F401,F403
from filecapkit import FileCapTestsBase  # noqa: E402,F401

class FileCapTests(FileCapTestsBase):
    def test_attrs_shape_passes_under_the_default_types(self):
        # The issue #165 regression fixture, verbatim in shape:
        # the run that failed on the attrs tree used the default
        # types (2 types) over code root src — a dual-package
        # layout whose attr/ and attrs/ modules share basenames
        # on purpose (the attrs package shims re-export attr).
        write(self.root, "design/routes.yaml", "code_roots: [src]\n")
        for pkg in ("attr", "attrs"):
            for base in (
                "__init__.py", "converters.py", "exceptions.py",
                "filters.py", "setters.py", "validators.py",
            ):
                sized(self.root, f"src/{pkg}/{base}", 10)
        found = file_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["dupes"], 0)
        self.assertEqual(found.fields["checked"], 12)

    def test_attrs_shape_passes_with_its_declared_types(self):
        # The adopted attrs tree's own declaration (its file_types
        # names python alone, with a raised limit) passes the same
        # shape — a declared python type takes the package scope
        # by default too.
        write(
            self.root,
            "design/routes.yaml",
            "code_roots: [src]\n"
            "file_types:\n"
            "  python:\n"
            "    extensions: [.py]\n"
            "    limit: 120000\n",
        )
        for pkg in ("attr", "attrs"):
            for base in ("__init__.py", "converters.py", "validators.py"):
                sized(self.root, f"src/{pkg}/{base}", 10)
        found = file_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["dupes"], 0)

    @unittest.skipUnless(
        filesystem_is_case_sensitive(),
        "the witness plants two names differing only by case; "
        "this host's filesystem folds case, so the pair cannot "
        "stand side by side to be caught",
    )
    def test_python_case_variants_in_one_directory_still_fail(self):
        # The package scope's honest residue: two files in ONE
        # directory whose names differ only by case are a real
        # collision on case-insensitive filesystems.
        write(self.root, "design/routes.yaml", PY_ROUTES)
        sized(self.root, "src/pkg/Util.py", 10)
        sized(self.root, "src/pkg/util.py", 10)
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["dupes"], 1)

    def test_gdscript_cross_directory_dupes_still_fail_by_default(self):
        # The Godot hard constraint: gdscript's default scope is
        # roots — class_name registration is project-wide — so a
        # Godot tree's verdicts do not move.
        sized(self.root, "scripts/a/enemy.gd", 10)
        sized(self.root, "scripts/b/enemy.gd", 10)
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["dupes"], 1)
        self.assertTrue(any("DUPE" in line and "enemy.gd" in line
                            for line in found.lines))

    def test_dupes_off_skips_the_rule_for_the_type(self):
        write(
            self.root,
            "design/routes.yaml",
            "code_roots: [src]\n"
            "file_types:\n"
            "  gdscript:\n"
            "    extensions: [.gd]\n"
            "    dupes: off\n",
        )
        sized(self.root, "src/a/enemy.gd", 10)
        sized(self.root, "src/b/enemy.gd", 10)
        found = file_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["dupes"], 0)

    def test_dupe_allow_exempts_named_basenames_only(self):
        write(
            self.root,
            "design/routes.yaml",
            PY_ROUTES + "    dupes: roots\n    dupe_allow: [util.py]\n",
        )
        sized(self.root, "src/a/util.py", 10)
        sized(self.root, "src/b/util.py", 10)
        sized(self.root, "src/a/other.py", 10)
        sized(self.root, "src/b/other.py", 10)
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["dupes"], 1)
        self.assertTrue(any("DUPE" in line and "other.py" in line
                            for line in found.lines))
        self.assertFalse(any("DUPE" in line and "util.py" in line
                             for line in found.lines))

    def test_same_basename_in_different_types_is_not_a_dupe(self):
        write(
            self.root,
            "design/routes.yaml",
            "code_roots: [src]\n"
            "file_types:\n"
            "  python:\n"
            "    extensions: [.py]\n"
            "  gdscript:\n"
            "    extensions: [.gd]\n",
        )
        sized(self.root, "src/a/util.py", 10)
        sized(self.root, "src/b/util.gd", 10)
        found = file_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_default_set_caps_python_and_gdscript_at_10000(self):
        # No routes file at all: the defaults apply, under the
        # default code roots (scripts/, tools/data/).
        sized(self.root, "scripts/small.py", 50)
        sized(self.root, "scripts/big.gd", FILE_CAP_BYTES + 1)
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["checked"], 2)
        self.assertTrue(any("big.gd" in line for line in found.lines))
        self.assertFalse(any("OVER" in line and "small.py" in line
                             for line in found.lines))

    def test_declared_set_replaces_defaults_for_the_check(self):
        # Only python declared, with a generous limit: the huge .gd
        # file is not capped at all — declaring file_types replaces
        # the default set wholesale.
        write(
            self.root,
            "design/routes.yaml",
            "code_roots: [src]\n"
            "file_types:\n"
            "  python:\n"
            "    extensions: [.py]\n"
            "    limit: 100000\n",
        )
        sized(self.root, "src/small.py", 50)
        sized(self.root, "src/huge.gd", 50_000)
        found = file_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["checked"], 1)
