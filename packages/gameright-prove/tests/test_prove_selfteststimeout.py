from provekit import *  # noqa: F401,F403
from provebasekit import SelftestsTestsBase  # noqa: E402,F401

class SelftestsTests(SelftestsTestsBase):
    def test_declaration_overrules_the_dispatcher_exclusion(self):
        # A dispatcher-shaped file that declares ITSELF a selftest
        # is discovered: the declaration is the author's statement
        # about this file, not an inferred shape.
        write(self.root, "tools/entry.py",
              "# gameright: selftest\n"
              'COMMANDS = [("sub", "mod", "does things")]\n'
              "\n"
              "if __name__ == '__main__':\n"
              "    pass\n")
        found = discover_selftests(self.root)
        self.assertEqual([rel for rel, _argv in found], ["tools/entry.py"])

    def test_result_fail_at_exit_zero_fails(self):
        # The declared verdict rules: a script that declares RESULT
        # FAIL and exits 0 is a failure — the old classifier read
        # the clean exit and reported PASS.
        write(self.root, "tools/selfy.py",
              SELFTEST_OK.replace("RESULT PASS", "RESULT FAIL"))
        found = selftests_run(self.root, timeout=60)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["failed"], 1)

    def test_malformed_output_is_refused_in_plain_words(self):
        # Issue #308's pinned refusal: a script whose output carries
        # no RESULT verdict and no traceback cannot be classified —
        # the row fails in plain words instead of the old guessed
        # detail (the output's last line, presented as the reason).
        write(self.root, "tools/selfy.py",
              "import sys\n"
              "\n"
              "if '--selftest' in sys.argv:\n"
              "    print('banana')\n"
              "    print('more banana')\n"
              "    raise SystemExit(3)\n"
              "\n"
              "if __name__ == '__main__':\n"
              "    pass\n")
        found = selftests_run(self.root, timeout=60)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["failed"], 1)
        self.assertTrue(
            any("cannot classify its output" in line for line in found.lines),
            found.lines,
        )

    def test_unknown_result_word_is_refused_in_plain_words(self):
        # A RESULT line naming no known verdict is malformed output
        # too — refused, not read as a pass on its clean exit.
        write(self.root, "tools/selfy.py",
              SELFTEST_OK.replace("RESULT PASS", "RESULT MAYBE"))
        found = selftests_run(self.root, timeout=60)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any("cannot classify its output" in line for line in found.lines),
            found.lines,
        )

    def test_module_shaped_text_does_not_mask_a_failure(self):
        # Output merely quoting a ModuleNotFoundError line (no
        # traceback — the suite printed it as text) is not a skip:
        # the old substring scan read it as one and masked the
        # failure. The interpreter's own exception line still skips
        # (test_missing_module_is_a_skip_not_a_fail is the control).
        write(self.root, "tools/selfy.py",
              "import sys\n"
              "\n"
              "if '--selftest' in sys.argv:\n"
              "    print(\"ModuleNotFoundError: No module named 'x' \"\n"
              "          'was expected here')\n"
              "    raise SystemExit(1)\n"
              "\n"
              "if __name__ == '__main__':\n"
              "    pass\n")
        found = selftests_run(self.root, timeout=60)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["skipped"], 0)

    def test_missing_file_crash_is_a_fail_not_a_skip(self):
        # A crash on a missing file — even one whose path names a
        # known executable — is a failure with the exception named:
        # the classifier no longer guesses that a missing file was
        # an optional executable. A suite that may skip declares it
        # (the next test is that half).
        write(self.root, "tools/selfy.py",
              "import sys\n"
              "\n"
              "if '--selftest' in sys.argv:\n"
              "    open('/nonexistent/godot-bin')\n"
              "\n"
              "if __name__ == '__main__':\n"
              "    pass\n")
        found = selftests_run(self.root, timeout=60)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["skipped"], 0)
        self.assertTrue(
            any("FileNotFoundError" in line for line in found.lines),
            found.lines,
        )

    def test_declared_skip_for_a_missing_executable_is_a_skip(self):
        # The declarative route for the missing-executable case:
        # the suite checks for its executable itself and declares
        # RESULT SKIP when it is absent.
        write(self.root, "tools/selfy.py",
              "import shutil\n"
              "import sys\n"
              "\n"
              "if '--selftest' in sys.argv:\n"
              "    if shutil.which('godot-missing-x') is None:\n"
              "        print('RESULT SKIP godot-missing-x is not installed')\n"
              "    else:\n"
              "        print('RESULT PASS')\n"
              "\n"
              "if __name__ == '__main__':\n"
              "    pass\n")
        found = selftests_run(self.root, timeout=60)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["skipped"], 1)
