"""CLI tests: the parser is built from the registry and dispatch works."""
import contextlib
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import cli
from gameright.core.registry import GROUP_NAMES, load_registry


def run_cli(argv, log_root):
    stream = io.StringIO()
    code = cli.main(argv, stream=stream, log_root=Path(log_root))
    return code, stream.getvalue().splitlines()


def _full_surface() -> bool:
    """Every built-in toolset installed (the full-install CI job).

    A single-package install is a supported configuration with a
    smaller registry (the step-7 independence legs run each
    package's suite alone); tests that assert against the whole
    federated surface skip there and run in the full-install job.
    """
    groups = {c.group for c in load_registry().commands()}
    return set(GROUP_NAMES) <= groups


requires_full_surface = unittest.skipUnless(
    _full_surface(), "needs every toolset installed (full-install job)"
)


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
    def test_flag_argument_reaches_the_handler(self):
        code, lines = run_cli(["look", "about", "--verbose"], self.log_root)
        self.assertEqual(code, 0)
        self.assertTrue(any("gameright.core.definitions:about" in line for line in lines))

    def test_unknown_command_is_a_usage_error(self):
        # argparse prints its rejection to stderr before exiting; capture
        # it so a green suite's log carries no stray error lines.
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as caught:
                run_cli(["look", "nope"], self.log_root)
        self.assertEqual(caught.exception.code, 2)

    def test_unknown_group_is_a_usage_error(self):
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as caught:
                run_cli(["dance"], self.log_root)
        self.assertEqual(caught.exception.code, 2)

    def test_version_flag(self):
        stream = io.StringIO()
        # argparse's --version writes to the real stdout, not the CLI's
        # stream; capture it for the same log-cleanliness reason.
        with contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(SystemExit) as caught:
                cli.main(["--version"], stream=stream, log_root=Path(self.log_root))
        self.assertEqual(caught.exception.code, 0)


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


if __name__ == "__main__":
    unittest.main()
