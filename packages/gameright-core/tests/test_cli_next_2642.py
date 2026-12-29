from clikit import *  # noqa: F401,F403
import contextlib
import io
import unittest
from unittest import mock
from gameright.core import cli
from gameright.core.cli import parser as parser_module
from gameright.core.registry import Arg, Command, Registry, load_registry
from clikit import requires_full_surface


def _registry(extra_command: bool = False) -> Registry:
    registry = Registry()
    registry.register(
        Command(
            name="publish",
            group="signal",
            help="A fake publish command.",
            handler="fake_toolset:handler",
            args=(
                Arg("type", kind="positional"),
                Arg("paths", many=True),
                Arg("mode", default="plain"),
                Arg("verbose", kind="flag"),
            ),
        )
    )
    if extra_command:
        registry.register(
            Command(
                name="recall",
                group="signal",
                help="A fake recall command.",
                handler="fake_toolset:handler",
                args=(Arg("type", kind="positional"),),
            )
        )
    return registry


def _counted_registry(extra_command: bool = False) -> Registry:
    """The fixture registry the build-counting specimens stand
    on: its help text is its own, so no other specimen's
    surface can already stand in the cache when a count runs."""
    registry = Registry()
    registry.register(
        Command(
            name="publish",
            group="signal",
            help="A fake publish command, counted.",
            handler="fake_toolset:handler",
            args=(Arg("type", kind="positional"),),
        )
    )
    if extra_command:
        registry.register(
            Command(
                name="recall",
                group="signal",
                help="A fake recall command, counted.",
                handler="fake_toolset:handler",
                args=(Arg("type", kind="positional"),),
            )
        )
    return registry


class ParserSharingTests(unittest.TestCase):
    """One parser build per registry surface (issue #2642).

    build_parser is a pure function of the registry surface,
    and a process's surface cannot move under it, so the last
    build stands beside its surface key and repeat builds on
    an unchanged surface read it. These specimens pin the
    sharing's contract: one build across repeat calls on one
    surface, a changed surface builds fresh, and no parse
    leaks into the next on the shared parser.
    """

    def _counting_builds(self):
        builds: list = []
        real = parser_module._build_parser

        def counting(registry):
            builds.append(registry)
            return real(registry)

        return builds, mock.patch.object(parser_module, "_build_parser", counting)

    def test_one_build_across_repeat_calls_on_one_surface(self):
        builds, patch = self._counting_builds()
        with patch:
            first = cli.build_parser(_counted_registry())
            second = cli.build_parser(_counted_registry())
        self.assertEqual(len(builds), 1)
        self.assertIs(first, second)

    def test_a_changed_surface_builds_fresh(self):
        builds, patch = self._counting_builds()
        with patch:
            first = cli.build_parser(_counted_registry())
            changed = cli.build_parser(_counted_registry(extra_command=True))
        self.assertEqual(len(builds), 2)
        self.assertIsNot(first, changed)
        args = changed.parse_args(["signal", "recall", "worker.started"])
        self.assertEqual(args.command, "recall")

    def test_a_changed_default_builds_fresh(self):
        def with_default(value: str) -> Registry:
            registry = Registry()
            registry.register(
                Command(
                    name="publish",
                    group="signal",
                    help="A fake publish command.",
                    handler="fake_toolset:handler",
                    args=(Arg("mode", default=value),),
                )
            )
            return registry

        first = cli.build_parser(with_default("plain"))
        second = cli.build_parser(with_default("fancy"))
        self.assertIsNot(first, second)
        args = second.parse_args(["signal", "publish"])
        self.assertEqual(args.mode, "fancy")

    def test_no_parse_leaks_into_the_next_on_the_shared_parser(self):
        parser = cli.build_parser(_registry())
        first = parser.parse_args(
            [
                "signal",
                "publish",
                "worker.started",
                "--paths",
                "one",
                "--paths",
                "two",
                "--mode",
                "fancy",
                "--verbose",
            ]
        )
        self.assertEqual(first.paths, ["one", "two"])
        self.assertEqual(first.mode, "fancy")
        self.assertTrue(first.verbose)
        second = parser.parse_args(["signal", "publish", "worker.ended"])
        self.assertIsNone(second.paths)
        self.assertEqual(second.mode, "plain")
        self.assertFalse(second.verbose)
        third = parser.parse_args(
            ["signal", "publish", "worker.queued", "--paths", "three"]
        )
        self.assertEqual(third.paths, ["three"])

    def test_error_and_help_forms_stand_after_a_prior_parse(self):
        parser = cli.build_parser(_registry())
        parser.parse_args(["signal", "publish", "worker.started"])
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            with self.assertRaises(SystemExit) as caught:
                parser.parse_args(["signal", "no-such-command"])
        self.assertEqual(caught.exception.code, 2)
        self.assertIn("usage:", err.getvalue())
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            with self.assertRaises(SystemExit) as caught:
                parser.parse_args(["--help"])
        self.assertEqual(caught.exception.code, 0)
        self.assertIn("usage:", out.getvalue())


class DispatchSharingTests(unittest.TestCase):
    """A repeat dispatch through cli.main reads the first build."""

    @requires_full_surface
    def test_a_repeat_dispatch_builds_no_second_parser(self):
        builds: list = []
        real = parser_module._build_parser

        def counting(registry):
            builds.append(registry)
            return real(registry)

        with mock.patch.object(parser_module, "_build_parser", counting):
            first_out = io.StringIO()
            self.assertEqual(cli.main(["status"], stream=first_out), 0)
            standing = len(builds)
            second_out = io.StringIO()
            self.assertEqual(cli.main(["status"], stream=second_out), 0)
        self.assertEqual(len(builds), standing)
        self.assertIn("RESULT", second_out.getvalue())
