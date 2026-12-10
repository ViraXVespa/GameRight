"""Wheelhouse smoke derivation tests (issue #335).

The wheelhouse job's expectation — how many commands it must find,
which groups it must exercise — is derived from the loaded registry,
never hardcoded in the workflow. These tests pin the derivation on
hand-built registries, so they hold in any install shape (the full
federation in the tests job, core alone in its independence leg): a
registry grown by a synthetic command is followed with no edit
anywhere, a group the federation declares but nothing serves fails
in plain words, and an empty registry is broken, not small.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core.registry import GROUP_NAMES, Command, Registry
from gameright.core.wheelsmoke import derive_expectation


def _command(group: str, name: str) -> Command:
    return Command(
        name=name,
        group=group,
        help="A synthetic command for the derivation tests.",
        handler="fake_toolset:run",
    )


def _full_registry() -> Registry:
    """One synthetic command per declared group — the full shape."""
    registry = Registry()
    for group in GROUP_NAMES:
        registry.register(_command(group, "synthetic"))
    return registry


class DeriveExpectation(unittest.TestCase):
    def test_full_shape_derives_every_group_in_display_order(self):
        count, groups = derive_expectation(_full_registry())
        self.assertEqual(count, len(GROUP_NAMES))
        self.assertEqual(groups, GROUP_NAMES)

    def test_growth_by_a_command_needs_no_edit_anywhere(self):
        registry = _full_registry()
        before, _ = derive_expectation(registry)
        registry.register(_command("media", "second"))
        after, groups = derive_expectation(registry)
        self.assertEqual(after, before + 1)
        self.assertEqual(groups, GROUP_NAMES)

    def test_a_group_gains_its_place_when_a_command_lands_in_it(self):
        registry = Registry()
        for group in GROUP_NAMES:
            if group != "media":
                registry.register(_command(group, "synthetic"))
        with self.assertRaises(AssertionError):
            derive_expectation(registry)
        registry.register(_command("media", "synthetic"))
        count, groups = derive_expectation(registry)
        self.assertIn("media", groups)
        self.assertEqual(count, len(GROUP_NAMES))

    def test_unserved_declared_group_fails_in_plain_words(self):
        registry = Registry()
        for group in GROUP_NAMES:
            if group != "media":
                registry.register(_command(group, "synthetic"))
        with self.assertRaises(AssertionError) as caught:
            derive_expectation(registry)
        self.assertIn("media", str(caught.exception))
        self.assertIn("missing", str(caught.exception))

    def test_empty_registry_is_broken_not_small(self):
        with self.assertRaises(AssertionError) as caught:
            derive_expectation(Registry())
        self.assertIn("no commands at all", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
