from clikit import *  # noqa: F401,F403
import tempfile
import unittest
from unittest import mock
from gameright.core import registry as registry_module
from gameright.core.registry import (
    GROUP_NAMES,
    GROUPS,
    Arg,
    Command,
    Registry,
    load_registry,
)
from clikit import FULL_PROVIDERS, GENERIC_PROVIDERS, run_cli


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
        # grows: 107 since status issue-file and issue-close (GR #3059) landed; 105 since status pr-submit (issue #3035) landed; 104 since setup hook-estate (issue #2903) landed; 103 since watch open (issue #2534) landed; 102 since status stop-check (issue #1953) landed on the tree merged with status probe; 101 since status probe (issue #963) landed; 100 since slice handoff (issue #1371) landed; 99 since watch compose (issue #2511) landed; 98 since prove tests (issue #2424) landed; 97 before
        # it; 96 since setup merge-render (issue #2027) landed; 88 since setup warm-venv was retired on its measurement (issue #1480); 89 since doc mcp-fresh (issue #1665); 88 since setup generate (issue #1505) landed; 87 since setup warm-venv and the status seat-span pair (issue #1480) landed; 84 since the slice group (issue #1334) landed; 78 since setup verify (issue #1307) landed; 76 since status record-append (issue #1049) landed on the tree merged with gate-check; 75 since gate-check (issue #1043) landed on the combined tree; 74 since the sweep pair (issue #1044) landed; 72 since status source-check (issue #1042) and status landing-receipt (issue #1041) landed; 70 since doc mcp-providers (issue #998) landed; 69 since sweep retire-act and retire-restore (issue #1048) landed; 67 since the Status Update flow (issue #961) landed; 65 since sweep retire-verify (issue #1047) landed; 64 since figures-check (issue #1046) landed; 63 since the claims-sweep pair (issue #837), the merge driver (issue #840) and the board-organization actors (issue #841) landed.
        self.assertEqual(lines[-1], "RESULT INFO commands=107")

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
