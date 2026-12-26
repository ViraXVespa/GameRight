from clikit import *  # noqa: F401,F403
import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from gameright.core import __version__
from gameright.core import cli
from gameright.core.registry import (
    GROUP_NAMES,
    GROUPS,
    Arg,
    Command,
    Registry,
    load_registry,
)
from clikit import requires_full_surface, run_cli


class DispatchTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.log_root = self._tmp.name

    def test_bare_gameright_lists_groups_and_ends_with_result(self):
        code, lines = run_cli([], self.log_root)
        self.assertEqual(code, 0)
        for group in GROUP_NAMES:
            self.assertTrue(any(group in line for line in lines), group)
        self.assertTrue(lines[-1].startswith("RESULT INFO"))

    @requires_full_surface
    def test_group_listing_shows_its_commands(self):
        code, lines = run_cli(["prove"], self.log_root)
        self.assertEqual(code, 0)
        self.assertTrue(any("gameright prove about" in line for line in lines))
        self.assertTrue(lines[-1].startswith("RESULT INFO"))

    @requires_full_surface
    def test_every_groups_about_command_dispatches(self):
        registry = load_registry()
        self.assertEqual(
            sorted(c.group for c in registry.commands() if c.name == "about"),
            sorted(GROUP_NAMES),
        )
        for group in GROUP_NAMES:
            with self.subTest(group=group):
                code, lines = run_cli([group, "about"], self.log_root)
                self.assertEqual(code, 0)
                self.assertTrue(
                    any(f"gameright {group} about" in line for line in lines),
                    lines,
                )
                self.assertEqual(lines[-1], f"RESULT INFO group={group}")

    @requires_full_surface
    def test_about_survives_a_non_utf8_console(self):
        # Issue #946 (the W3 wheel smoke): the CLI's text is
        # UTF-8 — the status group's about carries an arrow
        # its own docs use — and on a host whose console code
        # page is cp1252 the run died mid-print on that
        # character. The entry states its streams; this
        # witness forces the hostile code page on any host.
        env = {
            **os.environ,
            "PYTHONIOENCODING": "cp1252",
            "PYTHONPATH": os.pathsep.join(
                p for p in sys.path if p.endswith("src")),
        }
        proc = subprocess.run(
            [sys.executable, "-c",
             "from gameright.core.cli import main; "
             "raise SystemExit(main(['status', 'about']))"],
            capture_output=True, env=env, timeout=120,
        )
        self.assertEqual(
            proc.returncode, 0,
            proc.stderr.decode("utf-8", "replace"))
        self.assertIn("→", proc.stdout.decode("utf-8"))

    @requires_full_surface
    def test_flag_argument_reaches_the_handler(self):
        code, lines = run_cli(["look", "about", "--verbose"], self.log_root)
        self.assertEqual(code, 0)
        self.assertTrue(any("gameright.core.definitions:about" in line for line in lines))

    def test_unknown_command_is_a_usage_error(self):
        # The group must be one every install carries (setup is core's
        # own): an unknown command under a group the install does NOT
        # carry is the missing-group INFO instead (issue #115, pinned
        # in PartialInstallTests below).
        # argparse prints its rejection to stderr before exiting; capture
        # it so a green suite's log carries no stray error lines.
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as caught:
                run_cli(["setup", "nope"], self.log_root)
        self.assertEqual(caught.exception.code, 2)

    def test_unknown_group_is_a_usage_error(self):
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as caught:
                run_cli(["dance"], self.log_root)
        self.assertEqual(caught.exception.code, 2)

    def test_version_flag_prints_the_tool_name_and_version_and_exits_with_code_zero(self):
        stream = io.StringIO()
        captured = io.StringIO()
        # argparse's --version writes to the real stdout, not the CLI's
        # stream; capture it so its contents can be asserted (and for
        # the same log-cleanliness reason).
        with contextlib.redirect_stdout(captured):
            with self.assertRaises(SystemExit) as caught:
                cli.main(["--version"], stream=stream, log_root=Path(self.log_root))
        self.assertEqual(caught.exception.code, 0)
        self.assertEqual(captured.getvalue().strip(), f"gameright {__version__}")


class RootRefusalDispatchTests(unittest.TestCase):
    """A tree command run with no --root from outside any project
    tree ends in a plain-words FAIL (error=no-root): the dispatch
    turns found.RootRefusal into the contract's verdict, so the
    command never runs against an invented root (issue #137 — the
    old default resolved a pip install's site-packages and one
    check even PASSed over it)."""

    def test_tree_command_refuses_outside_any_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            cwd = os.getcwd()
            os.chdir(tmp)
            try:
                code, lines = run_cli(["doc", "changelog", "next"], tmp)
                # The refusal wrote nothing into the bare directory.
                self.assertEqual(list(Path(tmp).iterdir()), [])
            finally:
                os.chdir(cwd)
        self.assertEqual(code, 1)
        self.assertTrue(
            any("No project root found" in line for line in lines), lines
        )
        self.assertTrue(lines[-1].startswith("RESULT FAIL"), lines)
        self.assertIn("error=no-root", lines[-1])


class ParserShapeTests(unittest.TestCase):
    def test_parser_knows_every_registered_command(self):
        registry = load_registry()
        parser = cli.build_parser(registry)
        # argparse has no public introspection for subparsers; walk the
        # private action tree — acceptable in a test of our own parser.
        group_action = next(
            a for a in parser._actions if a.dest == "group"
        )
        self.assertEqual(sorted(group_action.choices), sorted(GROUP_NAMES))
        for group in GROUP_NAMES:
            group_parser = group_action.choices[group]
            command_action = next(
                a for a in group_parser._actions if a.dest == "command"
            )
            expected = sorted(c.name for c in registry.commands(group))
            self.assertEqual(sorted(command_action.choices), expected)
