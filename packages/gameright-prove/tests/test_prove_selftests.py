from provekit import *  # noqa: F401,F403
from provebasekit import SelftestsTestsBase  # noqa: E402,F401

class SelftestsTests(SelftestsTestsBase):
    def test_passing_unittest_suite_and_script(self):
        write(self.root, "tests/test_ok.py",
              "import unittest\n\n\nclass Ok(unittest.TestCase):\n"
              "    def test_ok(self):\n        self.assertTrue(True)\n")
        write(self.root, "tools/selfy.py", SELFTEST_OK)
        found = selftests_run(self.root, timeout=60)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["run"], 2)
        self.assertEqual(found.fields["passed"], 2)

    def test_failing_unittest_suite_fails(self):
        write(self.root, "tests/test_bad.py",
              "import unittest\n\n\nclass Bad(unittest.TestCase):\n"
              "    def test_bad(self):\n        self.assertTrue(False)\n")
        found = selftests_run(self.root, timeout=60)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["failed"], 1)

    def test_failing_script_fails(self):
        write(self.root, "tools/selfy.py", SELFTEST_BAD)
        found = selftests_run(self.root, timeout=60)
        self.assertEqual(found.status, "FAIL")

    def test_missing_module_is_a_skip_not_a_fail(self):
        write(self.root, "tools/selfy.py", SELFTEST_MISSING_MODULE)
        found = selftests_run(self.root, timeout=60)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["skipped"], 1)

    def test_a_script_that_dirties_the_tree_fails(self):
        write(self.root, "tools/selfy.py", SELFTEST_OK.replace(
            "print('RESULT PASS')",
            "open('sweep-leftover.txt', 'w').write('x')\n    print('RESULT PASS')",
        ))
        found = selftests_run(self.root, timeout=60)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("changed the working tree" in line for line in found.lines))

    def test_no_selftests_degrades_to_info(self):
        write(self.root, "README.md", "hi\n")
        found = selftests_run(self.root, timeout=60)
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["run"], 0)

    def test_negative_timeout_refused(self):
        # Round-14 audit F1 sweep: --timeout -1 expired instantly
        # and the suite was reported as timed out — a timeout that
        # never happened. It refuses plainly now; the passing-suite
        # tests above are the control.
        write(self.root, "tests/test_ok.py",
              "import unittest\n\n\nclass Ok(unittest.TestCase):\n"
              "    def test_ok(self):\n        self.assertTrue(True)\n")
        found = selftests_run(self.root, timeout=-1)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "negative-timeout")
        self.assertIn("--timeout must be 0 or more", found.lines[0])

    def test_git_tree_run_reports_the_guard_ran(self):
        write(self.root, "tests/test_ok.py",
              "import unittest\n\n\nclass Ok(unittest.TestCase):\n"
              "    def test_ok(self):\n        self.assertTrue(True)\n")
        found = selftests_run(self.root, timeout=60)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["tree_guard"], "git")
        self.assertFalse(any("did not run" in line for line in found.lines))

    def test_non_git_tree_says_the_guard_did_not_run(self):
        # The same file-writing sweep that FAILs in a git tree (the
        # guard reads git status) passes outside one — the result
        # must carry that caveat instead of an unmarked PASS.
        plain_tmp = tempfile.TemporaryDirectory()
        self.addCleanup(plain_tmp.cleanup)
        plain = Path(plain_tmp.name) / "plain"
        write(plain, "tests/test_dirty.py",
              "import pathlib, unittest\n\n\nclass T(unittest.TestCase):\n"
              "    def test_writes(self):\n"
              "        pathlib.Path('tests/dirty.txt').write_text('x')\n")
        found = selftests_run(plain, timeout=60)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["tree_guard"], "none")
        self.assertTrue(
            any("dirty-tree guard did not run" in line for line in found.lines),
            found.lines,
        )
        self.assertTrue((plain / "tests" / "dirty.txt").is_file())

    def test_prose_mentions_are_not_discovered(self):
        # A module that merely talks about --selftest and __main__ in its
        # docs (the way prove.py itself does) is not a selftest script.
        write(self.root, "tools/mention.py",
              '"""Talks about the --selftest flag and __main__ blocks."""\n'
              "VALUE = 1\n")
        self.assertEqual(discover_selftests(self.root), [])

    def test_nested_tests_dirs_are_not_discovered(self):
        # A test file under a NESTED tests/ folder (packages/<pkg>/tests/)
        # whose fixtures merely embed --selftest text is a unittest file,
        # not a standalone script: discovery excludes any tests path
        # component, not just a leading tests/ prefix.
        write(self.root, "packages/pkg/tests/test_fixture.py", SELFTEST_OK)
        write(self.root, "deep/tests/helper.py", SELFTEST_OK)
        self.assertEqual(discover_selftests(self.root), [])
        # Control: the same content outside any tests/ folder IS found.
        write(self.root, "tools/selfy.py", SELFTEST_OK)
        found = discover_selftests(self.root)
        self.assertEqual([rel for rel, _argv in found], ["tools/selfy.py"])

    def test_dispatchers_are_not_discovered(self):
        # An entry dispatcher names its subcommands' --selftest in its
        # COMMANDS table; the flag lives in the modules it dispatches to.
        write(self.root, "tools/entry.py",
              'COMMANDS = [("sub", "mod", "does things; --selftest")]\n'
              "\n"
              "if __name__ == '__main__':\n"
              "    pass\n")
        self.assertEqual(discover_selftests(self.root), [])

    def test_declared_script_is_discovered_without_inferred_shapes(self):
        # Issue #308: a script declares itself with the declaration
        # comment and is discovered on the declaration alone — this
        # one's flag shape (sys.argv.count) and missing __main__
        # block are shapes the inference does not read.
        write(self.root, "tools/selfy.py",
              "# gameright: selftest\n"
              "import sys\n"
              "\n"
              "if sys.argv.count('--selftest'):\n"
              "    print('RESULT PASS')\n")
        found = discover_selftests(self.root)
        self.assertEqual([rel for rel, _argv in found], ["tools/selfy.py"])
        run = selftests_run(self.root, timeout=60)
        self.assertEqual(run.status, "PASS", run.lines)
        self.assertEqual(run.fields["passed"], 1)
