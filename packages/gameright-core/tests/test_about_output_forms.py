"""The group ``about`` listings' three forms (issue #2722).

The default serves the index — the header, carrying the pointer
to the whole form as its second sentence, then each command's
name and one-line purpose; a command's
name serves that command's standing prose line; ``--all`` serves
the standing listing whole. The planted specimens pin the forms on
a registry of this file's own; the full-surface specimens read the
real registry against the card's acceptance: every group's default
body fits whole inside the stdout budget and omits no command.
"""
import io
import unittest
from types import SimpleNamespace

from clikit import requires_full_surface
from gameright.core import definitions, statuspacket
from gameright.core.contract import Reporter
from gameright.core.contract.result import (
    DEFAULT_MAX_BYTES,
    DEFAULT_MAX_LINES,
)
from gameright.core.generate.render import job_line
from gameright.core.registry import (
    Command,
    Context,
    Registry,
    load_registry,
)


def _run(registry, group, **args):
    command = registry.get(group, "about")
    out = Reporter(io.StringIO())
    status, _fields = definitions.about(
        Context(command, SimpleNamespace(**args), out, registry)
    )
    return status, list(out.buffered)


def _planted(group="signal"):
    registry = Registry()
    registry.register(
        Command(
            name="alpha",
            group=group,
            help=(
                "Alpha's one-line charge stands first. The rest of "
                "alpha's prose follows at length, sentence after "
                "sentence, so the index and the prose read as two "
                "forms of one text."
            ),
            handler="planted:alpha",
            access="read",
        )
    )
    registry.register(
        Command(
            name="beta",
            group=group,
            help="Beta's charge. Beta's detail.",
            handler="planted:beta",
            access="read",
        )
    )
    definitions.register_about(registry, group)
    return registry


class PlantedFormTests(unittest.TestCase):
    def setUp(self):
        self.registry = _planted()

    def test_default_is_the_index(self):
        status, lines = _run(self.registry, "signal")
        self.assertEqual(status, "INFO")
        commands = self.registry.commands("signal")
        self.assertEqual(len(lines), len(commands) + 1)
        for cmd, line in zip(commands, lines[1:]):
            self.assertEqual(
                line, f"  gameright {cmd.id:<18} {job_line(cmd.help)}"
            )
        self.assertIn("gameright signal about --all", lines[0])
        body = "\n".join(lines)
        self.assertNotIn("sentence after sentence", body)
        self.assertLessEqual(len(lines), DEFAULT_MAX_LINES)
        self.assertLessEqual(
            len(body.encode("utf-8")), DEFAULT_MAX_BYTES
        )

    def test_scoped_serves_the_named_commands_prose_line(self):
        status, lines = _run(self.registry, "signal", name="alpha")
        self.assertEqual(status, "INFO")
        cmd = self.registry.get("signal", "alpha")
        self.assertEqual(
            lines, [f"  gameright {cmd.id:<18} {cmd.help}"]
        )

    def test_a_name_nothing_matches_fails_and_names_itself(self):
        status, lines = _run(self.registry, "signal", name="gamma")
        self.assertEqual(status, "FAIL")
        self.assertIn("'gamma'", lines[0])
        self.assertIn("alpha", lines[1])
        self.assertIn("beta", lines[1])

    def test_a_name_and_all_refuse_together(self):
        status, lines = _run(
            self.registry, "signal", name="alpha", all=True
        )
        self.assertEqual(status, "FAIL")
        self.assertEqual(len(lines), 1)
        self.assertIn("not both", lines[0])

    def test_whole_form_is_the_standing_listing(self):
        status, lines = _run(self.registry, "signal", all=True)
        self.assertEqual(status, "INFO")
        purpose = dict(self.registry.groups())["signal"]
        expected = [f"signal — {purpose}"]
        for cmd in self.registry.commands("signal"):
            expected.append(f"  gameright {cmd.id:<18} {cmd.help}")
        self.assertEqual(lines, expected)


class PlantedStatusTests(unittest.TestCase):
    """The status group's worked example rides the whole form only."""

    def setUp(self):
        self.registry = _planted("status")

    def test_whole_form_carries_the_example(self):
        _status, lines = _run(self.registry, "status", all=True)
        example = statuspacket.about_lines()
        self.assertEqual(lines[-len(example):], example)

    def test_default_pointer_names_the_example(self):
        _status, lines = _run(self.registry, "status")
        self.assertIn("worked example", lines[0])
        self.assertIn("gameright status about --all", lines[0])
        for line in statuspacket.about_lines():
            self.assertNotIn(line, lines)

    def test_scoped_form_does_not_carry_the_example(self):
        _status, lines = _run(self.registry, "status", name="alpha")
        self.assertEqual(len(lines), 1)


@requires_full_surface
class FullSurfaceTests(unittest.TestCase):
    """The card's acceptance, read against the real registry."""

    def setUp(self):
        self.registry = load_registry()

    def test_every_groups_default_fits_whole_and_omits_nothing(self):
        for group, _purpose in self.registry.groups():
            try:
                self.registry.get(group, "about")
            except KeyError:
                continue
            with self.subTest(group=group):
                status, lines = _run(self.registry, group)
                self.assertEqual(status, "INFO")
                self.assertLessEqual(len(lines), DEFAULT_MAX_LINES)
                body = "\n".join(lines)
                self.assertLessEqual(
                    len(body.encode("utf-8")), DEFAULT_MAX_BYTES
                )
                for cmd in self.registry.commands(group):
                    self.assertIn(f"gameright {cmd.id}", body)

    def test_status_whole_form_carries_the_example(self):
        _status, lines = _run(self.registry, "status", all=True)
        example = statuspacket.about_lines()
        self.assertEqual(lines[-len(example):], example)


if __name__ == "__main__":
    unittest.main()
