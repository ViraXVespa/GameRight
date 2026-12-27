from cisetupkit import *  # noqa: F401,F403
import unittest
from pathlib import Path
from gameright.core import cisetup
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
from cisetupkit import ALL_SURFACES, FULL_TREE_FILES, make_tree
from test_cisetup_2 import SurfaceDetection_part2  # noqa: F401


class SurfaceDetectionTests(unittest.TestCase, SurfaceDetection_part2):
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

    def test_registry_surface_needs_its_source(self):
        # Issue #732: the registry surface stands only in the
        # registry's own source tree. While the outputs stood
        # committed, the catalog witnessed that tree beside
        # the generator; under the publish form (GR #2027)
        # the generator's source alone is the witness. Since
        # issue #1747 the
        # machine-read catalogue (generated/mcp_tools.json) is
        # an unversioned instance and earns nothing either way:
        # the surface stands without it, and it alone (an
        # adopter's tree, a stray generated/ folder) earns
        # nothing.
        # Since issue #1811 the generator's committed surfaces
        # are the catalog and the job index together; detection
        # still keys on the catalog and the generator's source,
        # so the index stands in the fixture as furniture —
        # present in the tree, earning nothing itself.
        markers = {
            "generated/catalog.md": "# Command catalog\n",
            "generated/jobs.md": "# Job index\n",
            "generated/mcp_tools.json": "{}\n",
            "packages/gameright-core/src/gameright/core/generate/__init__.py": "# gen\n",
        }
        with make_tree(markers) as root:
            surfaces, problems = detect_surfaces(Path(root))
        self.assertEqual(problems, [])
        self.assertEqual(surfaces, ["registry"])
        without_mcp = {
            k: v for k, v in markers.items() if "mcp_tools" not in k
        }
        with make_tree(without_mcp) as root:
            surfaces, _ = detect_surfaces(Path(root))
        self.assertIn("registry", surfaces)
        # The publish form (GR #2027): the outputs never stand
        # in the source tree, so the generator's source alone
        # earns the surface — the catalog's absence costs
        # nothing where the source stands.
        without_catalog = {
            k: v for k, v in markers.items() if k != "generated/catalog.md"
        }
        with make_tree(without_catalog) as root:
            surfaces, _ = detect_surfaces(Path(root))
        self.assertIn("registry", surfaces)
        # The source's absence still costs the surface: a
        # committed catalog without its generator is an
        # adopter's tree, not the registry's own.
        partial = {
            k: v
            for k, v in markers.items()
            if k
            != "packages/gameright-core/src/gameright/core/generate/__init__.py"
        }
        with make_tree(partial) as root:
            surfaces, _ = detect_surfaces(Path(root))
        self.assertNotIn("registry", surfaces)

    def test_registry_is_renderable_but_gets_no_job(self):
        # Issue #732: the auto-render keeps the registry surfaces
        # fresh at landing; no job judges them on a PR.
        self.assertEqual(renderable_surfaces(["registry"]), ["registry"])
        self.assertEqual(job_surfaces(["registry"]), [])

    def test_benchmark_summaries_surface_is_retired(self):
        # Issue #1231: the benchmark summaries' standing form
        # retired on the Author's verdict over the record — a
        # tree carrying the recorders and a committed summary
        # earns no surface for them, and no machinery renders
        # them. The rows and the recorders are the runner's
        # own record, untouched; they simply earn nothing here.
        markers = {
            "state/benchmarks/runner/record.py": "# recorder\n",
            "state/benchmarks/runner/packrecord.py": "# recorder\n",
            "state/benchmarks/results/packs.jsonl": "{}\n",
            "state/benchmarks/results/OTHER-SUMMARY.md": "# Other\n",
        }
        with make_tree(markers) as root:
            surfaces, problems = detect_surfaces(Path(root))
        self.assertEqual(problems, [])
        self.assertEqual(surfaces, [])
        recorders_only = {
            k: v for k, v in markers.items() if not k.endswith("SUMMARY.md")
        }
        with make_tree(recorders_only) as root:
            surfaces, _ = detect_surfaces(Path(root))
        self.assertNotIn("benchmark-summaries", surfaces)
        with make_tree(
            {"state/benchmarks/results/OTHER-SUMMARY.md": "# Other\n"}
        ) as root:
            surfaces, _ = detect_surfaces(Path(root))
        self.assertNotIn("benchmark-summaries", surfaces)

    def test_benchmark_summaries_is_not_renderable(self):
        # Issue #1231: the retired surface stands in no
        # render set — naming it renders nothing. (Its old
        # no-job carve-out is gone with it: the name is in
        # no declaration set at all, so nothing anywhere
        # singles it out.)
        self.assertEqual(renderable_surfaces(["benchmark-summaries"]), [])
        self.assertNotIn("benchmark-summaries", cisetup.SURFACE_ORDER)
        self.assertNotIn("benchmark-summaries", cisetup.NO_JOB_SURFACES)

    def test_code_map_surface_is_the_map_file(self):
        # doc code-map check INFO-skips over a missing map, so
        # routes alone do not earn the job — the map file is the
        # surface, and the exact set asserted here pins it.
        with make_tree({"design/routes.yaml": "code_roots: [scripts]\n"}) as root:
            surfaces, _ = detect_surfaces(Path(root))
        self.assertEqual(surfaces, [])
        with make_tree({"design/code-map.md": "# Code map\n"}) as root:
            surfaces, _ = detect_surfaces(Path(root))
        self.assertEqual(surfaces, ["code-map"])
        # The split form (GR #2027): the map renders at the
        # publish from its authored rows, so the rows earn
        # the surface where the map itself does not stand.
        with make_tree({"design/code-map-rows.md": "# Code map rows\n"}) as root:
            surfaces, _ = detect_surfaces(Path(root))
        self.assertEqual(surfaces, ["code-map"])

    def test_routing_surfaces_are_earned_by_doors_not_the_file(self):
        # Issue #339: routes.yaml is also where the caps layer
        # reads code_roots / file_types, so a tree that declares
        # the file for the caps alone — the game tree's position,
        # its doors adoption declined on the record — earns
        # neither routing surface. Declared doors earn both
        # (#139/#141: the routing check is a CI citizen from
        # lay-down). An empty or misshapen doors section
        # declares no doors.
        caps_only = {
            "design/routes.yaml": "code_roots: [scripts]\n",
            "scripts/tool.py": "print('hi')\n",
            "design/notes.md": "# Notes\n",
        }
        with make_tree(caps_only) as root:
            surfaces, problems = detect_surfaces(Path(root))
        self.assertEqual(problems, [])
        self.assertEqual(surfaces, ["file-cap"])
        for routes in (
            "boot:\n  agents: README.md\n",
            "code_roots: [scripts]\ndoors: {}\n",
            "code_roots: [scripts]\ndoors: [a, b]\n",
        ):
            with make_tree({"design/routes.yaml": routes}) as root:
                surfaces, problems = detect_surfaces(Path(root))
            self.assertEqual(problems, [])
            self.assertNotIn("contracts", surfaces)
            self.assertNotIn("load-graph", surfaces)
        doors = {
            "design/routes.yaml": (
                "code_roots: [scripts]\n"
                "doors:\n"
                "  overview:\n"
                "    file: design/overview.md\n"
                "    jobs: {}\n"
            ),
        }
        with make_tree(doors) as root:
            surfaces, problems = detect_surfaces(Path(root))
        self.assertEqual(problems, [])
        self.assertEqual(surfaces, ["contracts", "load-graph"])

    def test_tasks_surface_is_the_tasks_folder(self):
        # doc task check fails over a missing folder, so the
        # folder's presence is the surface.
        with make_tree({"design/tasks/README.md": "# Tasks\n"}) as root:
            surfaces, _ = detect_surfaces(Path(root))
        self.assertEqual(surfaces, ["tasks"])

    def test_file_cap_needs_code_under_the_roots(self):
        # Routes declared but no code under them: file-cap would
        # INFO over the empty universe, so no job. (The routes
        # here declare no doors, so no routing surface stands
        # beside it either — issue #339.)
        with make_tree({"design/routes.yaml": "code_roots: [scripts]\n"}) as root:
            surfaces, _ = detect_surfaces(Path(root))
        self.assertEqual(surfaces, [])
        files = {
            "design/routes.yaml": "code_roots: [scripts]\n",
            "scripts/tool.py": "print('hi')\n",
        }
        with make_tree(files) as root:
            surfaces, _ = detect_surfaces(Path(root))
        self.assertEqual(surfaces, ["file-cap"])
