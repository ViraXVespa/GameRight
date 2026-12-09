"""``gameright setup ci`` tests: surface detection, generation, write discipline.

The fixture trees are built per-test in temp dirs. The YAML sanity
check is structural — indentation and job keys — because the suite
is stdlib-only like the package: no PyYAML anywhere.
"""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import __version__, cli
from gameright.core.cisetup import WORKFLOW_REL, build_ci, detect_surfaces, render_workflow
from gameright.core.registry import load_registry

FULL_TREE_FILES = {
    "CHANGELOG.md": "# Changelog\n\n## 0.1.0 — 2026-01-01\n\n- Start.\n",
    "deps.toml": '[git]\nkind = "program"\nrequired = true\n',
    "design/roadmap.yaml": "milestones: []\n",
    "design/code-map.md": "# Code map\n",
    "design/routes.yaml": "code_roots: [scripts]\n",
    "scripts/tool.py": "print('hi')\n",
}

ALL_SURFACES = ["changelog", "roadmap", "code-map", "contracts", "file-cap", "deps"]


def make_tree(files: dict[str, str]) -> tempfile.TemporaryDirectory:
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp


def job_names(workflow: str) -> list[str]:
    """Job keys in a generated workflow: two-space keys under `jobs:`."""
    lines = workflow.splitlines()
    start = lines.index("jobs:")
    names = []
    for line in lines[start + 1 :]:
        if line and not line.startswith(" "):
            break
        if line.startswith("  ") and not line.startswith("   ") and line.rstrip().endswith(":"):
            names.append(line.strip()[:-1])
    return names


class SurfaceDetectionTests(unittest.TestCase):
    def test_full_tree_carries_every_surface(self):
        with make_tree(FULL_TREE_FILES) as root:
            surfaces, problems = detect_surfaces(Path(root))
        self.assertEqual(problems, [])
        self.assertEqual(surfaces, ALL_SURFACES)

    def test_empty_tree_carries_none(self):
        with make_tree({}) as root:
            surfaces, problems = detect_surfaces(Path(root))
        self.assertEqual(problems, [])
        self.assertEqual(surfaces, [])

    def test_changelog_surface_from_unreleased_entries_alone(self):
        with make_tree({"changelog/unreleased/0.1.0-start.md": "bump: patch\n"}) as root:
            surfaces, _ = detect_surfaces(Path(root))
        self.assertEqual(surfaces, ["changelog"])

    def test_roadmap_surface(self):
        with make_tree({"design/roadmap.yaml": "milestones: []\n"}) as root:
            surfaces, _ = detect_surfaces(Path(root))
        self.assertEqual(surfaces, ["roadmap"])

    def test_code_map_surface_is_the_map_file(self):
        # doc code-map check INFO-skips over a missing map, so routes
        # alone do not earn the job — the map file is the surface.
        with make_tree({"design/routes.yaml": "code_roots: [scripts]\n"}) as root:
            surfaces, _ = detect_surfaces(Path(root))
        self.assertEqual(surfaces, ["contracts"])
        with make_tree({"design/code-map.md": "# Code map\n"}) as root:
            surfaces, _ = detect_surfaces(Path(root))
        self.assertEqual(surfaces, ["code-map"])

    def test_file_cap_needs_code_under_the_roots(self):
        # Routes declared but no code under them: file-cap would
        # INFO over the empty universe, so it earns no job.
        with make_tree({"design/routes.yaml": "code_roots: [scripts]\n"}) as root:
            surfaces, _ = detect_surfaces(Path(root))
        self.assertEqual(surfaces, ["contracts"])
        files = {
            "design/routes.yaml": "code_roots: [scripts]\n",
            "scripts/tool.py": "print('hi')\n",
        }
        with make_tree(files) as root:
            surfaces, _ = detect_surfaces(Path(root))
        self.assertEqual(surfaces, ["contracts", "file-cap"])

    def test_file_cap_uses_default_roots_and_types_undeclared(self):
        with make_tree({"scripts/game.gd": "extends Node\n"}) as root:
            surfaces, _ = detect_surfaces(Path(root))
        self.assertEqual(surfaces, ["file-cap"])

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
        self.assertEqual(surfaces, ["contracts", "file-cap"])
        # A .py file alone is not a configured type here.
        files.pop("src/main.rs")
        with make_tree(files) as root:
            surfaces, _ = detect_surfaces(Path(root))
        self.assertEqual(surfaces, ["contracts"])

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


class RenderTests(unittest.TestCase):
    def test_jobs_match_the_surface_set_exactly(self):
        text = render_workflow(ALL_SURFACES, "9.9.9")
        self.assertEqual(job_names(text), ALL_SURFACES)
        text = render_workflow(["roadmap"], "9.9.9")
        self.assertEqual(job_names(text), ["roadmap"])

    def test_yaml_structure_is_sound(self):
        # Structural sanity in place of a YAML parser: no tabs, even
        # indentation, the top-level keys in order, and the pin and
        # triggers the contract promises.
        text = render_workflow(ALL_SURFACES, "9.9.9")
        self.assertNotIn("\t", text)
        for line in text.splitlines():
            stripped = line.lstrip(" ")
            self.assertEqual((len(line) - len(stripped)) % 2, 0, line)
        for key in ("name: GameRight checks", "on:", "permissions:", "jobs:"):
            self.assertIn(key, text)
        self.assertIn("  pull_request:", text)
        self.assertIn("  workflow_dispatch:", text)
        self.assertIn('pip install "gameright==9.9.9"', text)
        self.assertIn("generated by `gameright setup ci` (gameright 9.9.9)", text.lower())

    def test_changelog_job_carries_the_pr_diff_plumbing(self):
        text = render_workflow(["changelog"], "9.9.9")
        self.assertIn("fetch-depth: 0", text)
        self.assertIn("if: github.event_name == 'pull_request'", text)
        self.assertIn('git diff --name-status "$BASE_REF...HEAD"', text)
        self.assertIn("gameright doc changelog check --root . --diff", text)
        self.assertIn('--base-ref "$BASE_REF"', text)

    def test_job_commands_are_the_real_cli_invocations(self):
        text = render_workflow(ALL_SURFACES, "9.9.9")
        for command in (
            "gameright doc roadmap check --root .",
            "gameright doc code-map check --root .",
            "gameright prove contracts",
            "gameright prove file-cap --root .",
            "gameright prove deps",
        ):
            self.assertIn(f"run: {command}", text)


class BuildTests(unittest.TestCase):
    def test_no_surfaces_is_a_plain_refusal(self):
        with make_tree({}) as root:
            found = build_ci(Path(root))
            self.assertFalse((Path(root) / WORKFLOW_REL).exists())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "no-surfaces")
        self.assertTrue(any("nothing to wire into CI" in line for line in found.lines))

    def test_unreadable_declaration_fails_without_writing(self):
        with make_tree({"design/routes.yaml": "just words, no entries\n"}) as root:
            found = build_ci(Path(root))
            self.assertFalse((Path(root) / WORKFLOW_REL).exists())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "surfaces-unreadable")

    def test_generate_writes_the_workflow(self):
        with make_tree(FULL_TREE_FILES) as root:
            found = build_ci(Path(root))
            written = (Path(root) / WORKFLOW_REL).read_text(encoding="utf-8")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["changed"], 1)
        self.assertEqual(found.fields["jobs"], len(ALL_SURFACES))
        self.assertEqual(written, render_workflow(ALL_SURFACES, __version__))

    def test_second_run_reports_already_set_up(self):
        with make_tree(FULL_TREE_FILES) as root:
            build_ci(Path(root))
            found = build_ci(Path(root))
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["changed"], 0)
        self.assertTrue(any("already set up" in line for line in found.lines))

    def test_differing_existing_workflow_is_a_refusal(self):
        files = {**FULL_TREE_FILES, WORKFLOW_REL: "name: Hand-written\n"}
        with make_tree(files) as root:
            found = build_ci(Path(root))
            kept = (Path(root) / WORKFLOW_REL).read_text(encoding="utf-8")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "workflow-differs")
        self.assertEqual(kept, "name: Hand-written\n")

    def test_force_overwrites_and_says_so(self):
        files = {**FULL_TREE_FILES, WORKFLOW_REL: "name: Hand-written\n"}
        with make_tree(files) as root:
            found = build_ci(Path(root), force=True)
            written = (Path(root) / WORKFLOW_REL).read_text(encoding="utf-8")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["changed"], 1)
        self.assertEqual(written, render_workflow(ALL_SURFACES, __version__))
        self.assertTrue(any("--force" in line for line in found.lines))

    def test_check_passes_on_a_fresh_generation(self):
        with make_tree(FULL_TREE_FILES) as root:
            build_ci(Path(root))
            found = build_ci(Path(root), check=True)
        self.assertEqual(found.status, "PASS")

    def test_check_fails_on_a_missing_workflow(self):
        with make_tree(FULL_TREE_FILES) as root:
            found = build_ci(Path(root), check=True)
            self.assertFalse((Path(root) / WORKFLOW_REL).exists())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "workflow-missing")

    def test_check_fails_on_a_stale_workflow(self):
        with make_tree(FULL_TREE_FILES) as root:
            build_ci(Path(root))
            target = Path(root) / WORKFLOW_REL
            target.write_text(target.read_text(encoding="utf-8") + "# a hand edit\n", encoding="utf-8")
            found = build_ci(Path(root), check=True)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "workflow-stale")

    def test_check_never_writes(self):
        files = {**FULL_TREE_FILES, WORKFLOW_REL: "name: Hand-written\n"}
        with make_tree(files) as root:
            build_ci(Path(root), check=True)
            kept = (Path(root) / WORKFLOW_REL).read_text(encoding="utf-8")
        self.assertEqual(kept, "name: Hand-written\n")


def run_cli(argv, log_root):
    stream = io.StringIO()
    code = cli.main(argv, stream=stream, log_root=Path(log_root))
    return code, stream.getvalue().splitlines()


class HandlerTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.log_root = self._tmp.name

    def test_setup_group_lists_the_command(self):
        code, lines = run_cli(["setup"], self.log_root)
        self.assertEqual(code, 0)
        self.assertTrue(any("gameright setup ci" in line for line in lines))
        self.assertTrue(lines[-1].startswith("RESULT INFO"))

    def test_ci_end_to_end_through_the_cli(self):
        with make_tree(FULL_TREE_FILES) as root:
            code, lines = run_cli(["setup", "ci", "--root", root], self.log_root)
            self.assertEqual(code, 0)
            self.assertTrue(lines[-1].startswith("RESULT PASS"))
            self.assertTrue((Path(root) / WORKFLOW_REL).is_file())
            code, lines = run_cli(["setup", "ci", "--root", root, "--check"], self.log_root)
            self.assertEqual(code, 0)
            self.assertTrue(lines[-1].startswith("RESULT PASS"))

    def test_generated_roadmap_job_command_runs_green(self):
        # One generated job's command line, run for real against the
        # fixture tree it was generated for: the roadmap job of a
        # tree whose only surface is its roadmap. Skips where the
        # doc toolset is not installed (a core-only install has no
        # roadmap command to run).
        ids = {c.id for c in load_registry().commands()}
        if "doc roadmap" not in ids:
            self.skipTest("doc toolset not installed in this environment")
        roadmap = (
            "milestones:\n"
            '  M1: "The first milestone"\n'
            "\n"
            "items:\n"
            "  - id: first-piece\n"
            "    title: First piece\n"
            "    milestone: M1\n"
            "    status: planned\n"
        )
        with make_tree({"design/roadmap.yaml": roadmap}) as root:
            found = build_ci(Path(root))
            self.assertEqual(found.status, "PASS")
            text = (Path(root) / WORKFLOW_REL).read_text(encoding="utf-8")
            self.assertIn("run: gameright doc roadmap check --root .", text)
            code, lines = run_cli(
                ["doc", "roadmap", "check", "--root", root], self.log_root
            )
        self.assertEqual(code, 0, lines)
        self.assertTrue(lines[-1].startswith("RESULT PASS"), lines)


if __name__ == "__main__":
    unittest.main()
