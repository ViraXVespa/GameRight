from cisetupkit import *  # noqa: F401,F403
from pathlib import Path
from gameright.core.cisetup import (
    AUTORENDER_WORKFLOW_REL,
    WORKFLOW_REL,
    build_ci,
    detect_surfaces,
    discover_default_branch,
    job_surfaces,
    regenerate_workflows,
    render_workflow,
    renderable_surfaces,
)
from cisetupkit import FULL_TREE_FILES, make_tree


class SurfaceDetection_part2:
    def test_file_cap_uses_default_roots_and_types_undeclared(self):
        with make_tree({"scripts/game.gd": "extends Node\n"}) as root:
            surfaces, _ = detect_surfaces(Path(root))
        self.assertEqual(surfaces, ["file-cap", "script-cap"])

    def test_script_cap_surface_is_any_gd_file(self):
        # Issue #283: a tree carrying scripts earns the script-cap
        # job wherever they live, and a tree with none earns no
        # vacuous green.
        with make_tree({"examples/sample/game.gd": "extends Node\n"}) as root:
            surfaces, _ = detect_surfaces(Path(root))
        self.assertEqual(surfaces, ["script-cap"])
        with make_tree({"scripts/tool.py": "print('hi')\n"}) as root:
            surfaces, _ = detect_surfaces(Path(root))
        self.assertEqual(surfaces, ["file-cap"])

    def test_prove_surface_is_the_declared_ruleset(self):
        # Issue #283: the umbrella job exists because the tree
        # declared its ruleset; the file is the surface.
        with make_tree({"design/prove_rules.yaml": "checks: {}\n"}) as root:
            surfaces, _ = detect_surfaces(Path(root))
        self.assertEqual(surfaces, ["prove"])
        with make_tree({"design/roadmap.yaml": "milestones: []\n"}) as root:
            surfaces, _ = detect_surfaces(Path(root))
        self.assertEqual(surfaces, ["roadmap"])

    def test_file_cap_honours_declared_types(self):
        files = {
            "design/routes.yaml": (
                "code_roots: [src]\n"
                "file_types:\n"
                "  rust:\n"
                "    extensions: [.rs]\n"
            ),
            "src/main.rs": "fn main() {}\n",
            "src/tool.py": "print('not a configured type')\n",
        }
        with make_tree(files) as root:
            surfaces, _ = detect_surfaces(Path(root))
        self.assertEqual(surfaces, ["file-cap"])
        # A .py file alone is not a configured type here.
        files.pop("src/main.rs")
        with make_tree(files) as root:
            surfaces, _ = detect_surfaces(Path(root))
        self.assertEqual(surfaces, [])

    def test_deps_surface_is_a_carried_manifest(self):
        with make_tree({"deps.toml": FULL_TREE_FILES["deps.toml"]}) as root:
            surfaces, _ = detect_surfaces(Path(root))
        self.assertEqual(surfaces, ["deps"])

    def test_unreadable_routes_is_a_problem_not_a_surface(self):
        with make_tree({"design/routes.yaml": "just words, no entries\n"}) as root:
            surfaces, problems = detect_surfaces(Path(root))
        self.assertEqual(surfaces, [])
        self.assertEqual(len(problems), 1)
        self.assertIn("routes", problems[0])
