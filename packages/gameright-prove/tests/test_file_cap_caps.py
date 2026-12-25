from filecapkit import *  # noqa: F401,F403
from filecapkit import FileCapTestsBase  # noqa: E402,F401

class FileCapTests(FileCapTestsBase):
    def test_python_tree_under_cap_passes(self):
        write(self.root, "design/routes.yaml", PY_ROUTES)
        sized(self.root, "src/small.py", 50)
        found = file_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["checked"], 1)
        self.assertEqual(found.fields["over"], 0)

    def test_band_file_is_pressure_not_a_failure(self):
        # Issue #278: PY_ROUTES caps python at 100, so the
        # derived band floor is 50; a 60-byte file is in the
        # band — a BAND row and a band count, and the verdict
        # stands exactly as it did without the band.
        write(self.root, "design/routes.yaml", PY_ROUTES)
        sized(self.root, "src/mid.py", 60)
        found = file_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["band"], 1)
        self.assertEqual(found.fields["over"], 0)
        self.assertTrue(
            any(line.startswith("BAND\t") and "src/mid.py" in line
                for line in found.lines),
            found.lines,
        )

    def test_over_file_is_not_also_a_band_row(self):
        write(self.root, "design/routes.yaml", PY_ROUTES)
        sized(self.root, "src/big.py", 5_000)
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["over"], 1)
        self.assertEqual(found.fields["band"], 0)
        self.assertFalse(
            any(line.startswith("BAND\t") for line in found.lines),
            found.lines,
        )

    def test_declared_band_moves_the_floor(self):
        write(
            self.root,
            "design/routes.yaml",
            "code_roots: [src]\n"
            "file_types:\n"
            "  python:\n"
            "    extensions: [.py]\n"
            "    limit: 1000\n"
            "    band: 800\n",
        )
        sized(self.root, "src/under.py", 600)  # over half, under the declared band
        sized(self.root, "src/in.py", 900)     # in the declared band
        found = file_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["band"], 1)
        self.assertTrue(
            any(line.startswith("BAND\t") and "src/in.py" in line
                for line in found.lines),
            found.lines,
        )
        self.assertFalse(
            any(line.startswith("BAND\t") and "under.py" in line
                for line in found.lines),
            found.lines,
        )

    def test_limit_override_moves_a_derived_band(self):
        # The band derives from the cap in force: overriding
        # python's 100 to 1000 moves the derived floor to 500,
        # so a 600-byte file is pressure, not over.
        write(self.root, "design/routes.yaml", PY_ROUTES)
        sized(self.root, "src/mid.py", 600)
        found = file_cap(self.root, type_name="python", limit=1_000)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["over"], 0)
        self.assertEqual(found.fields["band"], 1)

    def test_over_cap_fails_naming_file_size_and_limit(self):
        write(self.root, "design/routes.yaml", PY_ROUTES)
        sized(self.root, "src/big.py", 5_000)
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["over"], 1)
        self.assertTrue(
            any("src/big.py" in line and "5000" in line and "100" in line
                for line in found.lines),
            found.lines,
        )

    def test_independent_limits_per_type(self):
        write(
            self.root,
            "design/routes.yaml",
            "code_roots: [src]\n"
            "file_types:\n"
            "  python:\n"
            "    extensions: [.py]\n"
            "    limit: 100\n"
            "  gdscript:\n"
            "    extensions: [.gd]\n"
            "    limit: 100000\n",
        )
        sized(self.root, "src/mid.py", 500)   # over python's 100
        sized(self.root, "src/mid.gd", 500)   # under gdscript's 100000
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["over"], 1)
        self.assertTrue(any("mid.py" in line for line in found.lines))
        self.assertFalse(any("OVER" in line and "mid.gd" in line
                             for line in found.lines))

    def test_duplicate_basenames_fail_under_the_roots_scope(self):
        # The pre-#165 behaviour, now an opt-in: a python type
        # declaring dupes: roots counts a basename across the
        # whole root set, as every type did before the scopes.
        write(
            self.root,
            "design/routes.yaml",
            PY_ROUTES + "    dupes: roots\n",
        )
        sized(self.root, "src/a/util.py", 10)
        sized(self.root, "src/b/util.py", 10)
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["dupes"], 1)
        self.assertTrue(any("DUPE" in line and "util.py" in line
                            for line in found.lines))

    def test_python_same_basename_in_different_packages_passes(self):
        # Issue #165: python resolves modules by dotted path, so
        # the package scope is the declared python type's default
        # — a/util.py and b/util.py are different modules.
        write(self.root, "design/routes.yaml", PY_ROUTES)
        sized(self.root, "src/a/util.py", 10)
        sized(self.root, "src/b/util.py", 10)
        found = file_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["dupes"], 0)

    def test_init_py_is_never_a_dupe_for_python(self):
        # The __init__.py pin (issue #165): no special case exists
        # — under the package scope a package marker occurs once
        # per directory by construction, so two packages' markers
        # cannot collide. Every real Python tree has one per
        # package; the rule must not fail it on sight.
        write(self.root, "design/routes.yaml", PY_ROUTES)
        sized(self.root, "src/attr/__init__.py", 10)
        sized(self.root, "src/attrs/__init__.py", 10)
        found = file_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["dupes"], 0)
