from clikit import *  # noqa: F401,F403
import contextlib
import io
import unittest
from gameright.core import cli
from gameright.core.registry import (
    GROUP_NAMES,
    GROUPS,
    Arg,
    Command,
    Registry,
    load_registry,
)
from clikit import requires_full_surface


class DashLeadingValueTests(unittest.TestCase):
    """Option values that begin with a dash (issue #1110).

    argparse reads a bare dash-leading token after an option as
    another option string, so the space form the docs teach died
    with "expected one argument" on any value that opens with a
    dash — a signal publish token from the urlsafe alphabet (one
    draw in ~64 opens with "-") was the witness that fired on
    main's CI. The entry folds such a value into the option's
    ``=`` form, but only where the command's own definition
    settles the reading; these specimens pin both halves.
    """

    def _registry(self) -> Registry:
        registry = Registry()
        registry.register(
            Command(
                name="publish",
                group="signal",
                help="A fake publish command.",
                handler="fake_toolset:handler",
                args=(
                    Arg("type", kind="positional"),
                    Arg("summary"),
                    Arg("token"),
                    Arg("url"),
                    Arg("verbose", kind="flag"),
                ),
            )
        )
        return registry

    def _parse(self, registry, argv):
        parser = cli.build_parser(registry)
        folded = cli._fold_dash_leading_values(registry, list(argv))
        return parser.parse_args(folded)

    def test_dash_leading_value_parses_as_the_value(self):
        registry = self._registry()
        args = self._parse(
            registry,
            ["signal", "publish", "worker.started",
             "--token", "-Kx9_token", "--summary", "-leading dash text"],
        )
        self.assertEqual(args.token, "-Kx9_token")
        self.assertEqual(args.summary, "-leading dash text")

    def test_plain_values_are_not_folded(self):
        registry = self._registry()
        argv = ["signal", "publish", "worker.started", "--token", "plain"]
        self.assertEqual(cli._fold_dash_leading_values(registry, argv), argv)
        args = self._parse(registry, argv)
        self.assertEqual(args.token, "plain")

    def test_an_option_string_in_value_position_is_not_folded(self):
        # The value is genuinely missing — the next token is the
        # command's own --url — so the fold stands down and
        # argparse's "expected one argument" remains the answer.
        registry = self._registry()
        argv = ["signal", "publish", "worker.started",
                "--token", "--url", "http://127.0.0.1:9"]
        self.assertEqual(cli._fold_dash_leading_values(registry, argv), argv)
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as caught:
                self._parse(registry, argv)
        self.assertEqual(caught.exception.code, 2)

    def test_unresolved_argv_is_untouched(self):
        registry = self._registry()
        for argv in (
            ["--version"],
            ["signal"],
            ["signal", "nope", "--token", "-Kx9_token"],
            ["dance", "publish", "--token", "-Kx9_token"],
        ):
            self.assertEqual(
                cli._fold_dash_leading_values(registry, list(argv)), argv)


class ArgparseHelpEscapingTests(unittest.TestCase):
    """A definition's help is the reader's text; argparse alone
    %-interpolates it (issue #1809).

    The media frames definition carries a bare percent ("25%").
    Handed to argparse as-is, the string kept the whole CLI from
    starting under Python 3.15, whose argparse validates help
    strings when the parser is built — and under the standing
    interpreters it died later, when that command's help was
    displayed. The escape lives at the boundary (cli._argparse_help):
    the parser builds, the help renders, and the percent reads
    single — while the listing, catalog and MCP surfaces, which
    print the definition raw, never see an escape at all.
    """

    def _registry(self) -> Registry:
        registry = Registry()
        registry.register(
            Command(
                name="frames",
                group="media",
                help="Sample stills from a clip (head/mid/tail by default; or 25%, 12.5s, f40) — one PNG and one manifest line per position.",
                handler="fake_toolset:frames",
                args=(
                    Arg("clip", kind="positional", help="The clip."),
                    Arg("at", many=True, help="Position: head, mid, tail, 25%, 12.5s or f40; repeatable."),
                ),
            )
        )
        return registry

    def test_bare_percent_help_builds_and_renders_single(self):
        parser = cli.build_parser(self._registry())
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            with self.assertRaises(SystemExit) as caught:
                parser.parse_args(["media", "frames", "--help"])
        self.assertEqual(caught.exception.code, 0)
        rendered = stream.getvalue()
        self.assertIn("25%", rendered)
        self.assertNotIn("25%%", rendered)

    def test_the_escape_doubles_bare_percents_only(self):
        self.assertEqual(cli._argparse_help("or 25%, 12.5s"), "or 25%%, 12.5s")
        self.assertEqual(cli._argparse_help("%(prog)s at 25%"), "%(prog)s at 25%%")
        self.assertEqual(cli._argparse_help("no percents"), "no percents")

    @requires_full_surface
    def test_every_registered_help_builds_and_renders(self):
        # The registry-wide specimen: the full parser builds and
        # every group and command help formats without raising,
        # so a bare percent in any definition — present or future —
        # is caught here rather than at a user's terminal.
        parser = cli.build_parser(load_registry())
        stack = [parser]
        rendered = []
        while stack:
            current = stack.pop()
            rendered.append(current.format_help())
            for action in current._actions:
                choices = getattr(action, "choices", None)
                if isinstance(choices, dict):
                    stack.extend(choices.values())
        joined = "".join(rendered)
        self.assertIn("25%", joined)
        self.assertNotIn("25%%", joined)


class WatchLandCheckoutRootSpellingTests(unittest.TestCase):
    """The landing crank's checkout-root flag answers to the one
    hyphenated spelling (issue #2815).

    The LandingConsumer cranks the act with ``--checkout-root``
    and the act's own help prose carries that spelling, but the
    registration stood as ``checkout_root``, so argparse built
    ``--checkout_root`` and every wired crank refused at the
    parser (DD #3131's deployment course). The registration now
    carries the hyphenated name; the parser's dest derives to
    ``checkout_root``, the attribute the handler reads. One
    spelling stands: the underscore form is retired, not kept
    beside it.
    """

    @requires_full_surface
    def test_help_carries_the_hyphenated_spelling_only(self):
        parser = cli.build_parser(load_registry())
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            with self.assertRaises(SystemExit) as caught:
                parser.parse_args(["watch", "land", "--help"])
        self.assertEqual(caught.exception.code, 0)
        rendered = stream.getvalue()
        self.assertIn("--checkout-root", rendered)
        self.assertNotIn("--checkout_root", rendered)

    @requires_full_surface
    def test_the_consumers_exact_invocation_parses(self):
        # The argv the LandingConsumer builds (domainconsume's
        # landing leg): gameright watch land --repo R --pr N
        # --state S --sink K --checkout-root ROOT.
        parser = cli.build_parser(load_registry())
        args = parser.parse_args(
            ["watch", "land",
             "--repo", "ViraXVespa/GameRight", "--pr", "2815",
             "--state", "/state/watch.json", "--sink", "/state/sink.jsonl",
             "--checkout-root", "/roots"])
        self.assertEqual(args.checkout_root, "/roots")

    @requires_full_surface
    def test_the_underscore_spelling_refuses(self):
        parser = cli.build_parser(load_registry())
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                parser.parse_args(
                    ["watch", "land",
                     "--repo", "ViraXVespa/GameRight", "--pr", "2815",
                     "--checkout_root", "/roots"])


if __name__ == "__main__":
    unittest.main()
