"""Federated registry tests: core's own definitions plus entry-point providers.

Core registers its own three commands directly; every toolset arrives
through the ``gameright.commands`` entry-point group. These tests pin
that split: with no providers discovered the surface is core's alone,
a provider's commands merge in, a duplicate id across providers is a
hard error, and discovery really is importlib.metadata over installed
distributions (a fake dist-info on the path is enough).

The last class extends the GROUP_PROVIDERS comparison to the human
index, ``packages/README.md``: the groups each distribution's
paragraph names must be the groups the table attributes to it.
"""
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import registry as registry_module
from gameright.core.registry import (
    ENTRY_POINT_GROUP,
    GROUP_NAMES,
    GROUP_PROVIDERS,
    Command,
    Registry,
    load_registry,
)


def _fake_provider(registry: Registry) -> None:
    registry.register(
        Command(
            name="frobnicate",
            group="look",
            help="A third-party toolset's command.",
            handler="fake_toolset:frobnicate",
        )
    )


class CoreOnlySurface(unittest.TestCase):
    def test_no_providers_means_cores_own_commands_only(self):
        with mock.patch.object(registry_module, "_provider_registrars", return_value=[]):
            registry = load_registry()
        self.assertEqual(
            sorted(c.id for c in registry.commands()),
            [
                "doc changelog", "doc mcp", "doc mcp-providers", "doc mcp-verify", "doc routes", "doc skills", "flow about",
                "flow check", "flow gather", "flow implement", "flow prove",
                "flow review", "flow steps",
                "flow understand", "prove deps", "setup about",
                "setup ci", "setup generate", "setup hooks", "setup install-check", "setup merge-driver", "setup proof", "setup starter", "setup verify", "setup warm-venv",
                "slice about", "slice adjust", "slice expand", "slice open", "slice plan", "slice start", "status about",
                "status active-check", "status bullets-gather",
                "status claim", "status claims-check", "status claims-event", "status claims-sweep", "status closure-sweep",
                "status decisions-check", "status dispatch", "status dispatch-check",
                "status figures-check", "status friction-scrape", "status gate-check",
                "status gates-check",
                "status gauges-check", "status generate", "status issue-event", "status issue-route", "status issue-sort", "status lag-check",
                "status landing-check", "status landing-receipt", "status mechanism-check",
                "status orient", "status packet", "status populate", "status pr-sweep", "status pr-verify", "status receipts-check",
                "status receipts-draft", "status record-append",
                "status report", "status rows-check",
                "status scripture-check", "status seat-span", "status seat-table", "status signal", "status source-check",
                "status verify-check",
                "sweep about", "sweep read-back", "sweep retire-act", "sweep retire-restore", "sweep retire-verify", "sweep stale", "sweep surface",
                "watch about", "watch label-check", "watch list", "watch queue", "watch reconcile", "watch reconcile-act",
                "watch register",
                "watch serve", "watch unregister", "watch verdict",
            ],
        )

    def test_provider_commands_merge_with_cores(self):
        with mock.patch.object(
            registry_module, "_provider_registrars", return_value=[_fake_provider]
        ):
            registry = load_registry()
        self.assertEqual(
            sorted(c.id for c in registry.commands()),
            [
                "doc changelog", "doc mcp", "doc mcp-providers", "doc mcp-verify", "doc routes", "doc skills", "flow about",
                "flow check", "flow gather", "flow implement", "flow prove",
                "flow review", "flow steps",
                "flow understand", "look frobnicate", "prove deps",
                "setup about", "setup ci", "setup generate", "setup hooks", "setup install-check", "setup merge-driver", "setup proof", "setup starter", "setup verify", "setup warm-venv",
                "slice about", "slice adjust", "slice expand", "slice open", "slice plan", "slice start", "status about",
                "status active-check", "status bullets-gather",
                "status claim", "status claims-check", "status claims-event", "status claims-sweep", "status closure-sweep",
                "status decisions-check", "status dispatch", "status dispatch-check",
                "status figures-check", "status friction-scrape", "status gate-check",
                "status gates-check",
                "status gauges-check", "status generate", "status issue-event", "status issue-route", "status issue-sort", "status lag-check",
                "status landing-check", "status landing-receipt", "status mechanism-check",
                "status orient", "status packet", "status populate", "status pr-sweep", "status pr-verify", "status receipts-check",
                "status receipts-draft", "status record-append",
                "status report", "status rows-check",
                "status scripture-check", "status seat-span", "status seat-table", "status signal", "status source-check",
                "status verify-check",
                "sweep about", "sweep read-back", "sweep retire-act", "sweep retire-restore", "sweep retire-verify", "sweep stale", "sweep surface",
                "watch about", "watch label-check", "watch list", "watch queue", "watch reconcile", "watch reconcile-act",
                "watch register",
                "watch serve", "watch unregister", "watch verdict",
            ],
        )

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
    """GROUP_PROVIDERS (registry.py) names the distribution that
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


class PackagesIndexGroupClaims(unittest.TestCase):
    """packages/README.md restates, per distribution, which command
    groups it serves — a hand-mirror of GROUP_PROVIDERS with, until
    now, no check against it (SSOT audit Domain 6, issue #289). The
    mirror has drifted twice: the ship group was missing from
    gameright-godot's paragraph from 0.1.6 until #266 restored the
    text, and the status group was missing from gameright-prove's
    paragraph (bot-status and cluster-report landed there after the
    paragraph was written) when this guard was built. GROUP_PROVIDERS
    is itself pinned against entry-point discovery by
    GroupProviderTableTests above, so pinning the index against the
    table pins it against discovery transitively.

    A paragraph names a group in the index's own phrasing — "the
    <group> group" / "the <group> group's", "the <group> toolset" /
    "the <group> toolset's" — so the parse looks for exactly those
    two shapes per group. The index's prose stays hand-written (its
    paragraphs carry history and caveats no generator should own);
    only the group claims are mechanical, so only they are guarded.
    """

    def _index(self):
        root = Path(__file__).resolve().parents[3]
        index = root / "packages" / "README.md"
        if not index.is_file():
            self.skipTest("needs the source tree (the index lives outside the package)")
        return root, index.read_text(encoding="utf-8")

    def _bullets(self, text):
        """Each ``- `name/` `` bullet's full text, continuations included."""
        bullets = {}
        current = None
        for line in text.splitlines():
            start = re.match(r"^- `([a-z0-9-]+)/`", line)
            if start:
                current = start.group(1)
                bullets[current] = [line]
            elif current is not None and line.startswith("  "):
                bullets[current].append(line)
            else:
                current = None
        return {name: "\n".join(lines) for name, lines in bullets.items()}

    def _claims(self, paragraph):
        return {
            group
            for group in GROUP_NAMES
            if re.search(rf"\b{group}\s+(?:group|toolset)\b", paragraph)
        }

    def _attributed(self):
        attributed = {}
        for group, dists in GROUP_PROVIDERS.items():
            for dist in dists:
                attributed.setdefault(dist, set()).add(group)
        return attributed

    def test_index_bullets_match_the_federation(self):
        root, text = self._index()
        bullets = self._bullets(text)
        on_disk = {
            path.name
            for path in (root / "packages").iterdir()
            if path.is_dir()
        }
        attributed = self._attributed()
        self.assertEqual(
            sorted(bullets),
            sorted(on_disk),
            "packages/README.md's bullets and the packages/ tree name "
            "different distributions — a package was added, renamed or "
            "removed without its index entry following",
        )
        self.assertEqual(
            sorted(bullets),
            sorted(attributed),
            "packages/README.md's bullets and GROUP_PROVIDERS name "
            "different distributions — the index and the federation "
            "table disagree about which distributions exist",
        )

    def test_index_group_claims_match_group_providers(self):
        _, text = self._index()
        bullets = self._bullets(text)
        attributed = self._attributed()
        for dist, paragraph in sorted(bullets.items()):
            claims = self._claims(paragraph)
            expected = attributed.get(dist, set())
            missing = sorted(expected - claims)
            extra = sorted(claims - expected)
            self.assertEqual(
                claims,
                expected,
                f"packages/README.md names groups {sorted(claims)} for "
                f"{dist}, but GROUP_PROVIDERS attributes "
                f"{sorted(expected)} to it"
                + (f"; the index does not name: {', '.join(missing)}" if missing else "")
                + (f"; the index names groups it does not serve: {', '.join(extra)}" if extra else ""),
            )


class EntryPointDiscovery(unittest.TestCase):
    def test_a_dist_info_on_the_path_registers_its_commands(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp)
            (site / "fake_toolset.py").write_text(
                "from gameright.core.registry import Command\n\n\n"
                "def register(registry):\n"
                "    registry.register(Command(\n"
                "        name='frobnicate', group='look',\n"
                "        help='From a fake installed toolset.',\n"
                "        handler='fake_toolset:frobnicate'))\n",
                encoding="utf-8",
            )
            dist_info = site / "fake_toolset-0.1.0.dist-info"
            dist_info.mkdir()
            (dist_info / "METADATA").write_text(
                "Metadata-Version: 2.1\nName: fake-toolset\nVersion: 0.1.0\n",
                encoding="utf-8",
            )
            (dist_info / "entry_points.txt").write_text(
                "[gameright.commands]\n"
                "fake = fake_toolset:register\n",
                encoding="utf-8",
            )
            sys.path.insert(0, str(site))
            try:
                registry = load_registry()
            finally:
                sys.path.remove(str(site))
                sys.modules.pop("fake_toolset", None)
        ids = sorted(c.id for c in registry.commands())
        self.assertIn("look frobnicate", ids)
        self.assertIn("doc changelog", ids)


if __name__ == "__main__":
    unittest.main()
