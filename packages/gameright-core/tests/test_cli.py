"""CLI tests: the parser is built from the registry and dispatch works."""
import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from unittest import mock

from gameright.core import __version__
from gameright.core import cli
from gameright.core import registry as registry_module
from gameright.core.registry import (
    GROUP_NAMES,
    GROUPS,
    Arg,
    Command,
    Registry,
    load_registry,
)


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


def _fake_provider(group, *names):
    """A registrar standing in for an installed toolset's provider."""

    def register(registry: Registry) -> None:
        for name in names:
            registry.register(
                Command(
                    name=name,
                    group=group,
                    help=f"A {group} command from a fake toolset.",
                    handler="fake_toolset:handler",
                )
            )

    return register


# The three documented install shapes, as provider sets over core's
# own commands: nothing extra (core-only), the generic toolsets'
# groups (doc/look/prove providers), and every group served (full).
GENERIC_PROVIDERS = [
    _fake_provider("doc", "about", "roadmap"),
    _fake_provider("look", "about", "context"),
    _fake_provider("prove", "about", "contracts"),
]
FULL_PROVIDERS = GENERIC_PROVIDERS + [
    _fake_provider("lint", "about", "split"),
    _fake_provider("shot", "about", "inspect"),
    _fake_provider("media", "about", "clip"),
    _fake_provider("img", "about", "info"),
    _fake_provider("ship", "about", "export"),
    _fake_provider("signal", "about", "setup"),
    _fake_provider("look", "scenes"),  # a second provider in one group
]


class PartialInstallTests(unittest.TestCase):
    """Partial installs (issue #115): the menu says what is installed,
    and reaching for a group the install does not carry degrades to a
    plain-words INFO naming the distribution that provides it — never
    an argparse rejection with an empty choice list."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.log_root = self._tmp.name

    def run_with(self, providers, argv):
        with mock.patch.object(
            registry_module, "_provider_registrars", return_value=list(providers)
        ):
            return run_cli(argv, self.log_root)

    @staticmethod
    def group_line(lines, group):
        return next(line for line in lines if line.startswith(f"  {group}"))

    # -- core-only: no providers at all ------------------------------

    def test_core_only_menu_marks_unserved_groups(self):
        code, lines = self.run_with([], [])
        self.assertEqual(code, 0)
        for group, dist in (
            ("look", "gameright-look"),
            ("lint", "gameright-godot"),
            ("shot", "gameright-godot-shot"),
            ("media", "gameright-media"),
            ("img", "gameright-img"),
            ("ship", "gameright-godot"),
        ):
            line = self.group_line(lines, group)
            self.assertIn("not installed", line, line)
            self.assertIn(f"pip install {dist}", line, line)
        for group in ("prove", "doc", "setup", "status", "flow", "watch", "slice"):
            self.assertNotIn("not installed", self.group_line(lines, group))
        # The core-only command count, hand-moved as the surface
        # grows: 88 since setup warm-venv was retired on its measurement (issue #1480); 89 since doc mcp-fresh (issue #1665); 88 since setup generate (issue #1505) landed; 87 since setup warm-venv and the status seat-span pair (issue #1480) landed; 84 since the slice group (issue #1334) landed; 78 since setup verify (issue #1307) landed; 76 since status record-append (issue #1049) landed on the tree merged with gate-check; 75 since gate-check (issue #1043) landed on the combined tree; 74 since the sweep pair (issue #1044) landed; 72 since status source-check (issue #1042) and status landing-receipt (issue #1041) landed; 70 since doc mcp-providers (issue #998) landed; 69 since sweep retire-act and retire-restore (issue #1048) landed; 67 since the Status Update flow (issue #961) landed; 65 since sweep retire-verify (issue #1047) landed; 64 since figures-check (issue #1046) landed; 63 since the claims-sweep pair (issue #837), the merge driver (issue #840) and the board-organization actors (issue #841) landed.
        self.assertEqual(lines[-1], "RESULT INFO commands=90")

    def test_core_only_missing_group_bare(self):
        code, lines = self.run_with([], ["look"])
        self.assertEqual(code, 0)
        self.assertTrue(
            any("The look toolset is not installed" in line for line in lines),
            lines,
        )
        self.assertTrue(any("pip install gameright-look" in line for line in lines))
        self.assertEqual(lines[-1], "RESULT INFO group=look missing=gameright-look")

    def test_core_only_missing_group_command_attempt(self):
        # The issue's exact repro shape: a command attempt under an
        # absent group must not die in argparse (exit 2, empty
        # choices) — it gets the same plain-words INFO as the bare
        # group invocation.
        code, lines = self.run_with([], ["look", "xref", "add_score", "--root", "."])
        self.assertEqual(code, 0)
        self.assertEqual(lines[-1], "RESULT INFO group=look missing=gameright-look")

    def test_core_only_missing_groups_name_their_distributions(self):
        for group, dist in (
            ("lint", "gameright-godot"),
            ("ship", "gameright-godot"),
            ("shot", "gameright-godot-shot"),
            ("media", "gameright-media"),
            ("img", "gameright-img"),
        ):
            with self.subTest(group=group):
                code, lines = self.run_with([], [group])
                self.assertEqual(code, 0)
                self.assertEqual(
                    lines[-1], f"RESULT INFO group={group} missing={dist}"
                )

    def test_core_only_installed_group_still_lists(self):
        code, lines = self.run_with([], ["setup"])
        self.assertEqual(code, 0)
        self.assertTrue(any("gameright setup ci" in line for line in lines))
        self.assertEqual(lines[-1], "RESULT INFO group=setup")

    # -- generic-only: doc/look/prove providers over core ------------

    def test_generic_only_menu_marks_only_the_absent_groups(self):
        code, lines = self.run_with(GENERIC_PROVIDERS, [])
        self.assertEqual(code, 0)
        for group in ("look", "prove", "doc", "setup", "status", "slice"):
            self.assertNotIn("not installed", self.group_line(lines, group))
        for group, dist in (
            ("lint", "gameright-godot"),
            ("shot", "gameright-godot-shot"),
            ("media", "gameright-media"),
            ("img", "gameright-img"),
            ("ship", "gameright-godot"),
        ):
            line = self.group_line(lines, group)
            self.assertIn("not installed", line, line)
            self.assertIn(f"pip install {dist}", line, line)

    def test_generic_only_missing_group_invocation(self):
        code, lines = self.run_with(GENERIC_PROVIDERS, ["media", "clip"])
        self.assertEqual(code, 0)
        self.assertEqual(lines[-1], "RESULT INFO group=media missing=gameright-media")

    def test_generic_only_installed_group_lists_its_commands(self):
        code, lines = self.run_with(GENERIC_PROVIDERS, ["look"])
        self.assertEqual(code, 0)
        self.assertTrue(any("gameright look context" in line for line in lines))
        self.assertEqual(lines[-1], "RESULT INFO group=look")

    # -- full: every group served ------------------------------------

    def test_full_menu_is_the_legacy_menu_byte_for_byte(self):
        code, lines = self.run_with(FULL_PROVIDERS, [])
        self.assertEqual(code, 0)
        expected = [
            "Phase groups (run `gameright <group>` to list a group's commands):"
        ]
        expected += [f"  {name:<6} {purpose}" for name, purpose in GROUPS]
        self.assertEqual(lines[:-1], expected)
        self.assertTrue(lines[-1].startswith("RESULT INFO commands="))

    def test_full_every_group_lists(self):
        for group in GROUP_NAMES:
            with self.subTest(group=group):
                code, lines = self.run_with(FULL_PROVIDERS, [group])
                self.assertEqual(code, 0)
                self.assertEqual(lines[-1], f"RESULT INFO group={group}")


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


if __name__ == "__main__":
    unittest.main()
