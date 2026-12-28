from federationkit import *  # noqa: F401,F403
import unittest
from unittest import mock
from gameright.core import registry as registry_module
from gameright.core.registry import (
    ENTRY_POINT_GROUP,
    GROUP_NAMES,
    GROUP_PROVIDERS,
    Command,
    Registry,
    load_registry,
)
from federationkit import _fake_provider


class CoreOnlySurface(unittest.TestCase):
    def test_no_providers_means_cores_own_commands_only(self):
        with mock.patch.object(registry_module, "_provider_registrars", return_value=[]):
            registry = load_registry()
        ids = {c.id for c in registry.commands()}
        self.assertIn("doc changelog", ids)
        self.assertFalse(any(i.startswith(("signal ", "look ", "img ")) for i in ids))

    def test_provider_commands_merge_with_cores(self):
        with mock.patch.object(
            registry_module, "_provider_registrars", return_value=[_fake_provider]
        ):
            registry = load_registry()
        ids = {c.id for c in registry.commands()}
        self.assertIn("look frobnicate", ids)
        self.assertIn("doc changelog", ids)

    def test_duplicate_command_id_across_providers_is_a_hard_error(self):
        def clashing(registry: Registry) -> None:
            registry.register(
                Command(
                    name="changelog",
                    group="doc",
                    help="Tries to shadow core's own command.",
                    handler="fake_toolset:changelog",
                )
            )

        with mock.patch.object(
            registry_module, "_provider_registrars", return_value=[clashing]
        ):
            with self.assertRaises(ValueError):
                load_registry()


class GroupProviderTableTests(unittest.TestCase):
    """GROUP_PROVIDERS (registry/) names the distribution that
    provides each group — the CLI's install hint for a group a
    partial install does not carry (issue #115). The table is
    declared in core, so it is pinned against entry-point discovery:
    in a full install, each provider is loaded alone and the groups
    it registers must name its distribution in the table, and every
    distribution the table names must actually serve its group."""

    def test_table_covers_every_group(self):
        self.assertEqual(sorted(GROUP_PROVIDERS), sorted(GROUP_NAMES))
        for group, dists in GROUP_PROVIDERS.items():
            self.assertTrue(dists, group)

    def _attributions(self):
        """(group, distribution) pairs from core + each provider,
        each loaded into its own registry so the source is known."""
        from importlib.metadata import entry_points

        from gameright.core import definitions

        pairs = set()
        core_registry = Registry()
        definitions.register(core_registry)
        for command in core_registry.commands():
            pairs.add((command.group, "gameright-core"))
        dists = set()
        for ep in entry_points(group=ENTRY_POINT_GROUP):
            dist = ep.dist.name if ep.dist is not None else ep.name
            dists.add(dist)
            provider_registry = Registry()
            ep.load()(provider_registry)
            for command in provider_registry.commands():
                pairs.add((command.group, dist))
        return pairs, dists

    def test_table_matches_discovery(self):
        pairs, dists = self._attributions()
        named = {d for dists_ in GROUP_PROVIDERS.values() for d in dists_}
        if not (named - {"gameright-core"}) <= dists:
            self.skipTest("needs every toolset installed (full-install job)")
        for group, dist in pairs:
            self.assertIn(
                dist,
                GROUP_PROVIDERS[group],
                f"{dist} registers {group} commands but GROUP_PROVIDERS "
                f"does not name it for that group",
            )
        for group, group_dists in GROUP_PROVIDERS.items():
            for dist in group_dists:
                self.assertIn(
                    (group, dist),
                    pairs,
                    f"GROUP_PROVIDERS names {dist} for {group}, but no "
                    f"installed provider from {dist} registers there",
                )
