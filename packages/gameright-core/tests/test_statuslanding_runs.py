from statuslandingkit import *  # noqa: F401,F403
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from gameright.core import definitions, mcp, platformfact, statuslanding
from gameright.core.statuslanding import parse_declaration, run_landing_check
from statuslandingkit import NOW, PY, SCRIPTS, declaration, make_tree, script_run


class RunTests(unittest.TestCase):
    def setUp(self):
        self.tmp, self.root = make_tree(SCRIPTS)
        self.addCleanup(self.tmp.cleanup)
        self.config = self.root / "landing.yaml"

    def run_gate(self, entries):
        self.config.write_text(declaration(entries), encoding="utf-8")
        return run_landing_check(self.config, self.root, now=NOW)

    def test_all_passing_is_a_pass_with_every_entry_named(self):
        found, _detail = self.run_gate(
            [
                ("one", script_run(self.root, "ok.py"), "Fix one.", None),
                ("two", script_run(self.root, "ok.py"), "Fix two.", None),
            ]
        )
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["state"], "clear")
        self.assertEqual(found.fields["passed"], 2)
        text = "\n".join(found.lines)
        self.assertIn("ok one", text)
        self.assertIn("ok two", text)
        self.assertIn("landing check: PASS", text)

    def test_a_miss_prints_the_fix_verbatim_and_names_the_passes(self):
        fix = "Add the entry this change owes under changelog/unreleased/, in the pool's shape."
        found, _detail = self.run_gate(
            [
                ("one", script_run(self.root, "ok.py"), "Fix one.", None),
                ("changelog", script_run(self.root, "bad.py"), fix, None),
            ]
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["state"], "missed")
        self.assertEqual(found.fields["missed"], 1)
        text = "\n".join(found.lines)
        self.assertIn("ok one", text)
        self.assertIn("MISS changelog — exit 3", text)
        self.assertIn(f"Fix: {fix}", text)
        self.assertIn("the changelog has no entry for this change", text)

    def test_the_output_tail_is_bounded_and_labelled(self):
        found, _detail = self.run_gate(
            [("loud", script_run(self.root, "loud.py"), "Quiet it.", None)]
        )
        text = "\n".join(found.lines)
        self.assertIn("output (last 10 of 25 line(s)):", text)
        self.assertIn("line 24", text)
        self.assertNotIn("line 14", text)

    def test_a_missing_command_is_unrunnable_never_skipped(self):
        found, _detail = self.run_gate(
            [
                ("gone", "gameright-no-such-executable-538 check", "Fix the path.", None),
                ("one", script_run(self.root, "ok.py"), "Fix one.", None),
            ]
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["state"], "defective")
        self.assertEqual(found.fields["unrunnable"], 1)
        self.assertEqual(found.fields["passed"], 1)
        text = "\n".join(found.lines)
        self.assertIn("UNRUNNABLE gone", text)
        self.assertIn("could not be run", text)

    def test_a_timeout_is_unrunnable_not_a_miss(self):
        found, _detail = self.run_gate(
            [("slow", script_run(self.root, "slow.py"), "Speed it up.", 1)]
        )
        self.assertEqual(found.fields["state"], "defective")
        self.assertEqual(found.fields["unrunnable"], 1)
        self.assertEqual(found.fields["missed"], 0)
        self.assertIn("timed out after 1s", "\n".join(found.lines))

    def test_a_malformed_declaration_runs_nothing(self):
        marker = self.root / "marker.txt"
        self.config.write_text(
            declaration(
                [
                    ("writer", script_run(self.root, "marker.py", f" {marker}"), "Fix.", None),
                    ("broken", script_run(self.root, "ok.py"), "", None),
                ]
            ).replace("    fix: \n", ""),
            encoding="utf-8",
        )
        found, _detail = run_landing_check(self.config, self.root, now=NOW)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "malformed-declaration")
        self.assertFalse(marker.exists())

    def test_an_unreadable_declaration_is_unverified(self):
        found, _detail = run_landing_check(
            self.root / "absent.yaml", self.root, now=NOW
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["state"], "unverified")

    def test_a_declared_test_suite_is_a_check_like_any_other(self):
        # Boundary 2, as designed: the protocol detects no
        # intent. A declaration that names a test-suite run
        # gets a MISS when it fails — and the doctrine
        # excluding tests stands on the verdict's face.
        tmp, tree = make_tree(
            {
                "tests/test_failing.py": (
                    "import unittest\n\n"
                    "class T(unittest.TestCase):\n"
                    "    def test_it(self):\n"
                    "        self.assertEqual(1, 2)\n"
                ),
                "landing.yaml": declaration(
                    [
                        (
                            "suite",
                            f"{PY} -m unittest discover -s tests",
                            "Make the suite green.",
                            None,
                        )
                    ]
                ),
            }
        )
        self.addCleanup(tmp.cleanup)
        found, _detail = run_landing_check(tree / "landing.yaml", tree, now=NOW)
        self.assertEqual(found.fields["state"], "missed")
        text = "\n".join(found.lines)
        self.assertIn("MISS suite", text)
        self.assertIn("Test suites are not landing checks", text)


class EntrySplitPlatformTests(unittest.TestCase):
    """Issue #946: a landing entry's declared run is split
    with the platform's grammar — under the Windows
    grammar a backslash path argument arrives intact."""

    def test_a_backslash_argument_arrives_intact_on_windows(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            script = root / "echo_arg.py"
            script.write_text(
                "import sys\nprint(sys.argv[1])\n", encoding="utf-8")
            entry = {
                "name": "echo",
                "run": f'{sys.executable} {script} "C:\\landing\\check.py"',
                "fix": "",
                "timeout": 30,
            }
            with mock.patch.object(
                    platformfact, "detect_platform", lambda: "windows"):
                outcome = statuslanding._run_entry(entry, root)
            self.assertEqual(outcome["outcome"], "passed")
            self.assertIn("C:\\landing\\check.py", outcome["tail"])
