"""Federated registry tests: core's own definitions plus entry-point providers.

Core registers its own three commands directly; every toolset arrives
through the ``gameright.commands`` entry-point group. These tests pin
that split: with no providers discovered the surface is core's alone,
a provider's commands merge in, a duplicate id across providers is a
hard error, and discovery really is importlib.metadata over installed
distributions (a fake dist-info on the path is enough).
"""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import registry as registry_module
from gameright.core.registry import Command, Registry, load_registry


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
                "doc changelog", "doc mcp", "prove deps", "setup about",
                "setup ci", "setup starter", "status about", "status packet",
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
                "doc changelog", "doc mcp", "look frobnicate", "prove deps",
                "setup about", "setup ci", "setup starter", "status about", "status packet",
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
