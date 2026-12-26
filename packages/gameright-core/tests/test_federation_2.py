from federationkit import *  # noqa: F401,F403
import sys
import unittest
from pathlib import Path
from gameright.core.registry import (
    ENTRY_POINT_GROUP,
    GROUP_NAMES,
    GROUP_PROVIDERS,
    Command,
    Registry,
    load_registry,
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
