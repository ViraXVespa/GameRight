from foundkit import *  # noqa: F401,F403
import tempfile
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


class ShipConfig_part2:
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
