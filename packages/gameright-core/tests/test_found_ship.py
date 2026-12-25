from foundkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.core.found import (
    DEFAULT_CODE_ROOTS,
    RootRefusal,
    _root,
    boot_budgets,
    boot_max,
    code_roots,
    conflicts_with,
    fetch_ban,
    parse_routes,
    read_routes,
    routes_jobs,
    ship_config,
    stray_ok,
    task_owners,
)


class ShipConfigTests(unittest.TestCase):
    """Issue #112: the ship target a tree declares in design/routes.yaml
    (top-level ship) selects the ship group's export path. Undeclared
    means the pages default, byte-for-byte the demo-era behaviour; a
    broken declaration is a problem, never a silent default."""

    PAGES = {
        "target": "pages",
        "preset": "Web",
        "channel": "",
        "source": "",
        "music": None,
        "mip_dirs": None,
    }

    def _tree(self, td: str, routes_text: str | None) -> Path:
        root = Path(td)
        if routes_text is not None:
            (root / "design").mkdir(parents=True)
            (root / "design" / "routes.yaml").write_text(routes_text, encoding="utf-8")
        return root

    def test_no_routes_file_is_the_pages_default(self):
        with tempfile.TemporaryDirectory() as td:
            config, problem = ship_config(self._tree(td, None))
            self.assertEqual(problem, "")
            self.assertEqual(config, self.PAGES)

    def test_routes_without_ship_is_the_pages_default(self):
        with tempfile.TemporaryDirectory() as td:
            config, problem = ship_config(
                self._tree(td, "doors:\n  map:\n    file: design/code-map.md\n"))
            self.assertEqual(problem, "")
            self.assertEqual(config, self.PAGES)

    def test_itch_declaration(self):
        with tempfile.TemporaryDirectory() as td:
            config, problem = ship_config(self._tree(
                td,
                'ship:\n  target: itch\n  preset: "Windows Desktop"\n'
                "  channel: windows\n"))
            self.assertEqual(problem, "")
            self.assertEqual(
                config,
                {
                    "target": "itch",
                    "preset": "Windows Desktop",
                    "channel": "windows",
                    "source": "",
                    "music": None,
                    "mip_dirs": None,
                },
            )

    def test_pages_declaration_with_its_own_preset(self):
        with tempfile.TemporaryDirectory() as td:
            config, problem = ship_config(self._tree(
                td, "ship:\n  target: pages\n  preset: Web Small\n"))
            self.assertEqual(problem, "")
            self.assertEqual(config["target"], "pages")
            self.assertEqual(config["preset"], "Web Small")

    def test_unknown_target_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            config, problem = ship_config(self._tree(
                td, "ship:\n  target: steam\n"))
            self.assertIn("steam", problem)
            self.assertIn("pages", problem)

    def test_unknown_key_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            config, problem = ship_config(self._tree(
                td, "ship:\n  target: pages\n  butler: yes\n"))
            self.assertIn("butler", problem)

    def test_itch_without_preset_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            config, problem = ship_config(self._tree(
                td, "ship:\n  target: itch\n  channel: windows\n"))
            self.assertIn("preset", problem)
            self.assertEqual(config["preset"], "")

    def test_itch_without_channel_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            config, problem = ship_config(self._tree(
                td, 'ship:\n  target: itch\n  preset: "Windows Desktop"\n'))
            self.assertIn("channel", problem)

    def test_scalar_section_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            config, problem = ship_config(self._tree(td, "ship: itch\n"))
            self.assertIn("ship", problem)

    def test_list_value_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            config, problem = ship_config(self._tree(
                td, "ship:\n  target: [itch]\n"))
            self.assertIn("target", problem)

    def test_unreadable_routes_are_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._tree(td, None)
            (root / "design").mkdir()
            (root / "design" / "routes.yaml").mkdir()  # a directory, not a file
            config, problem = ship_config(root)
            self.assertNotEqual(problem, "")

    def test_content_declaration(self):
        with tempfile.TemporaryDirectory() as td:
            config, problem = ship_config(self._tree(
                td, "ship:\n  target: pages\n  source: site\n"))
            self.assertEqual(problem, "")
            self.assertEqual(config["target"], "pages")
            self.assertEqual(config["source"], "site")

    def test_content_declaration_needs_no_target_line(self):
        with tempfile.TemporaryDirectory() as td:
            config, problem = ship_config(self._tree(
                td, "ship:\n  source: site\n"))
            self.assertEqual(problem, "")
            self.assertEqual(config["target"], "pages")
            self.assertEqual(config["source"], "site")

    def test_content_source_trailing_slash_is_normalized(self):
        with tempfile.TemporaryDirectory() as td:
            config, problem = ship_config(self._tree(
                td, "ship:\n  source: site/\n"))
            self.assertEqual(problem, "")
            self.assertEqual(config["source"], "site")

    def test_source_on_an_itch_tree_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            config, problem = ship_config(self._tree(
                td,
                'ship:\n  target: itch\n  preset: "Windows Desktop"\n'
                "  channel: windows\n  source: site\n"))
            self.assertIn("source", problem)
            self.assertIn("pages", problem)

    def test_source_and_preset_together_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            config, problem = ship_config(self._tree(
                td, "ship:\n  target: pages\n  preset: Web\n  source: site\n"))
            self.assertIn("preset", problem)
            self.assertIn("source", problem)

    def test_source_outside_the_tree_is_a_problem(self):
        for declared in ("../site", "/tmp/site", "."):
            with tempfile.TemporaryDirectory() as td:
                config, problem = ship_config(self._tree(
                    td, f"ship:\n  source: {declared}\n"))
                self.assertIn("source", problem, declared)

    def test_music_declaration_block_list(self):
        with tempfile.TemporaryDirectory() as td:
            config, problem = ship_config(self._tree(
                td,
                "ship:\n  target: pages\n  music:\n"
                "    - assets/audio/music_dungeon.mp3\n"
                "    - assets/audio/music_hub.wav\n"))
            self.assertEqual(problem, "")
            self.assertEqual(
                config["music"],
                ("assets/audio/music_dungeon.mp3", "assets/audio/music_hub.wav"),
            )

    def test_music_declaration_flow_list(self):
        with tempfile.TemporaryDirectory() as td:
            config, problem = ship_config(self._tree(
                td, "ship:\n  music: [assets/audio/theme.mp3]\n"))
            self.assertEqual(problem, "")
            self.assertEqual(config["music"], ("assets/audio/theme.mp3",))

    def test_music_declared_empty_is_an_empty_tuple(self):
        with tempfile.TemporaryDirectory() as td:
            config, problem = ship_config(self._tree(
                td, "ship:\n  music: []\n"))
            self.assertEqual(problem, "")
            self.assertEqual(config["music"], ())

    def test_music_scalar_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            config, problem = ship_config(self._tree(
                td, "ship:\n  music: assets/audio/theme.mp3\n"))
            self.assertIn("music", problem)
            self.assertIn("list", problem)

    def test_music_entry_outside_the_tree_is_a_problem(self):
        for declared in ("../theme.mp3", "/tmp/theme.mp3"):
            with tempfile.TemporaryDirectory() as td:
                config, problem = ship_config(self._tree(
                    td, f"ship:\n  music: [{declared}]\n"))
                self.assertIn("music", problem, declared)

    def test_mip_dirs_declaration(self):
        with tempfile.TemporaryDirectory() as td:
            config, problem = ship_config(self._tree(
                td,
                "ship:\n  mip_dirs: [assets/textures, assets/world/]\n"))
            self.assertEqual(problem, "")
            self.assertEqual(
                config["mip_dirs"], ("assets/textures", "assets/world")
            )

    def test_mip_dirs_scalar_is_a_problem(self):
        with tempfile.TemporaryDirectory() as td:
            config, problem = ship_config(self._tree(
                td, "ship:\n  mip_dirs: assets/sprites\n"))
            self.assertIn("mip_dirs", problem)
            self.assertIn("list", problem)
