from filecapkit import *  # noqa: F401,F403
from filecapkit import FileCapTestsBase  # noqa: E402,F401

class FileCapTests(FileCapTestsBase):
    def test_files_outside_the_code_roots_are_not_checked(self):
        # The universe is the code roots, full stop: no stray rule,
        # and nothing outside them is capped either.
        write(self.root, "design/routes.yaml", PY_ROUTES)
        sized(self.root, "src/small.py", 50)
        sized(self.root, "elsewhere/big.py", 50_000)
        found = file_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["checked"], 1)

    def test_carried_files_outside_the_code_roots_are_not_checked(self):
        # Issue #1989: on a tree git can list, the universe is
        # the code roots exactly as on a tree it cannot — the
        # carried listing enumerates within the roots, and a
        # carried file outside them is not capped either.
        git(self.root, "init", "-q")
        git(self.root, "config", "user.email", "test@example.com")
        git(self.root, "config", "user.name", "Test")
        write(self.root, "design/routes.yaml", PY_ROUTES)
        sized(self.root, "src/small.py", 50)
        sized(self.root, "elsewhere/big.py", 50_000)
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", "seed")
        found = file_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["checked"], 1)

    def test_ignored_files_inside_the_roots_are_not_checked(self):
        # Issue #1942's leg, pinned where it operates: an ignored
        # file such as a build copy never counts, even standing
        # inside the roots on disk.
        git(self.root, "init", "-q")
        git(self.root, "config", "user.email", "test@example.com")
        git(self.root, "config", "user.name", "Test")
        write(self.root, "design/routes.yaml", PY_ROUTES)
        write(self.root, ".gitignore", "src/buildcopy.py\n")
        sized(self.root, "src/small.py", 50)
        sized(self.root, "src/buildcopy.py", 50_000)
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", "seed")
        found = file_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["checked"], 1)

    def test_carried_files_inside_the_roots_are_checked(self):
        git(self.root, "init", "-q")
        git(self.root, "config", "user.email", "test@example.com")
        git(self.root, "config", "user.name", "Test")
        write(self.root, "design/routes.yaml", PY_ROUTES)
        sized(self.root, "src/big.py", 50_000)
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", "seed")
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["checked"], 1)

    def test_empty_universe_is_info_never_a_vacuous_pass(self):
        write(self.root, "design/routes.yaml", PY_ROUTES)
        write(self.root, "src/readme.txt", "no code here\n")
        found = file_cap(self.root)
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["checked"], 0)
        self.assertTrue(any("examined nothing" in line for line in found.lines))

    def test_a_type_with_no_files_contributes_nothing(self):
        write(
            self.root,
            "design/routes.yaml",
            "code_roots: [src]\n"
            "file_types:\n"
            "  python:\n"
            "    extensions: [.py]\n"
            "    limit: 100\n"
            "  rust:\n"
            "    extensions: [.rs]\n",
        )
        sized(self.root, "src/small.py", 50)
        found = file_cap(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["types"], 2)
        self.assertEqual(found.fields["checked"], 1)

    def test_type_flag_limits_the_run_to_one_type(self):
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
            "    limit: 100\n",
        )
        sized(self.root, "src/small.py", 50)
        sized(self.root, "src/big.gd", 5_000)
        found = file_cap(self.root, type_name="python")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["checked"], 1)
        # Control: the unfiltered run fails on the .gd file.
        self.assertEqual(file_cap(self.root).status, "FAIL")

    def test_unknown_type_flag_refused(self):
        write(self.root, "design/routes.yaml", PY_ROUTES)
        found = file_cap(self.root, type_name="rust")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "unknown-type")
        self.assertTrue(any("python" in line for line in found.lines))

    def test_limit_overrides_the_selected_types_cap(self):
        write(self.root, "design/routes.yaml", PY_ROUTES)
        sized(self.root, "src/mid.py", 500)
        self.assertEqual(file_cap(self.root).status, "FAIL")
        found = file_cap(self.root, type_name="python", limit=1_000)
        self.assertEqual(found.status, "PASS", found.lines)
        found = file_cap(self.root, type_name="python", limit=200)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("cap 200" in line for line in found.lines))

    def test_limit_without_type_is_refused(self):
        write(self.root, "design/routes.yaml", PY_ROUTES)
        sized(self.root, "src/small.py", 50)
        found = file_cap(self.root, limit=1_000)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "limit-without-type")
        self.assertIn("--type", found.lines[0])

    def test_negative_limit_is_refused(self):
        write(self.root, "design/routes.yaml", PY_ROUTES)
        found = file_cap(self.root, type_name="python", limit=-1)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "negative-limit")

    def test_malformed_config_fails_before_any_checking(self):
        write(
            self.root,
            "design/routes.yaml",
            "code_roots: [src]\n"
            "file_types:\n"
            "  python:\n"
            "    extensions: [py]\n",
        )
        sized(self.root, "src/big.py", 50_000)
        found = file_cap(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "file-types-unreadable")
        self.assertEqual(found.fields["checked"], 0)

    def test_missing_root_degrades_to_info(self):
        self.assertEqual(file_cap(self.root / "gone").status, "INFO")
