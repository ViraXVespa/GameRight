from starterkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.core.found import parse_routes, read_routes
from gameright.core.starter import build_starter, classify_tree
from starterkit import CORE_FILES, DOC_AVAILABLE, run_cli
from test_starter_2 import LayDown_part2  # noqa: F401
from test_starter_3 import LayDown_part3  # noqa: F401
from test_starter_4 import LayDown_part4  # noqa: F401


@unittest.skipUnless(DOC_AVAILABLE, "the doc toolset is not installed")
class LayDownTests(unittest.TestCase, LayDown_part2, LayDown_part3, LayDown_part4):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def test_core_laydown_writes_the_whole_core(self):
        found = build_starter(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        for rel in CORE_FILES:
            self.assertTrue((self.root / rel).is_file(), rel)
        self.assertTrue((self.root / "changelog/unreleased").is_dir())
        self.assertEqual(found.fields["checks"], "5/5")
        self.assertEqual(found.fields["modules"], "none")

    def test_laid_down_tree_passes_its_own_checks_via_the_cli(self):
        # The dogfood, at the surface a user runs: the starter's
        # output passes the starter's checkers.
        build_starter(self.root)
        for argv in (
            ["prove", "load-graph"],
            ["doc", "code-map", "check"],
            ["doc", "task", "check"],
            ["doc", "roadmap", "check"],
            ["setup", "ci", "--check"],
        ):
            code, lines = run_cli(argv + ["--root", str(self.root)])
            self.assertEqual(code, 0, (argv, lines))

    def test_laid_down_tree_passes_its_declared_buckets(self):
        # Issue #187 dogfood: the starter's routes buckets are
        # enforced by prove load-graph, so a laid-down tree that
        # declares them with honest sample values passes its own
        # check — and the enforcement bites when a declaration is
        # broken. (Appending a bucket below the skeleton's empty
        # one replaces it: the routes parser reads the last
        # declaration of a key.)
        build_starter(self.root)
        routes_path = self.root / "documentation/design/routes.yaml"
        boot_files = [
            "AGENTS.md",
            "documentation/protocol/work-cycle.md",
            "documentation/protocol/agent-protocol.md",
            "documentation/design/constraints.md",
        ]
        caps = {
            rel: (self.root / rel).stat().st_size + 100 for rel in boot_files
        }
        lines = [
            "",
            "conflicts_with:",
            "  overview:",
            "    - first-topic",
            "boot_max:",
            "  default:",
            *[f"    - {rel}" for rel in boot_files],
            "boot_budgets:",
            "  files:",
            *[f"    {rel}: {caps[rel]}" for rel in boot_files],
            "  sets:",
            "    default_boot:",
            f"      bytes: {sum(caps.values()) + 1000}",
            "      files: [AGENTS.md, documentation/protocol/work-cycle.md]",
            "fetch_ban:",
            "  documentation/design/overview.md:",
            "    - a phrase the overview does not carry",
        ]
        routes_path.write_text(
            routes_path.read_text(encoding="utf-8") + "\n".join(lines) + "\n",
            encoding="utf-8",
        )
        code, out = run_cli(["prove", "load-graph", "--root", str(self.root)])
        self.assertEqual(code, 0, out)
        overview = self.root / "documentation/design/overview.md"
        overview.write_text(
            overview.read_text(encoding="utf-8")
            + "\na phrase the overview does not carry\n",
            encoding="utf-8",
        )
        code, out = run_cli(["prove", "load-graph", "--root", str(self.root)])
        self.assertEqual(code, 1, out)
        self.assertTrue(any("fetch_ban" in line for line in out))

    def test_routes_skeleton_keeps_the_role_taxonomy(self):
        build_starter(self.root)
        data, problem = read_routes(self.root / "documentation/design/routes.yaml")
        self.assertEqual(problem, "")
        for key in (
            "boot", "requires", "indexes", "doors", "gates", "recipes",
            "worker_jobs", "skills", "human", "exempt",
            "conflicts_with", "boot_max", "fetch_ban",
        ):
            self.assertIn(key, data)
        self.assertEqual(data["version"], "1")
        # The budget declaration's shape is discoverable from the
        # skeleton itself (issue #187): commented out, so the laid
        # tree declares no budgets until its owner writes real ones.
        routes_text = (self.root / "documentation/design/routes.yaml").read_text(encoding="utf-8")
        self.assertIn("# boot_budgets:", routes_text)

    def test_routes_skeleton_states_its_jobs_in_the_carried_form(self):
        # Issue #1232: the skeleton writes the map in the carried
        # form — no bare empty axis. The two frame doors state
        # their jobs empty with the reason at the entry (the
        # overview is one body read whole; the topic door is a
        # frame whose jobs are the owner's to name), and with no
        # cloud route no charter stands in the tree, so the
        # standing-jobs section states its reason too.
        build_starter(self.root)
        data, problem = read_routes(self.root / "documentation/design/routes.yaml")
        self.assertEqual(problem, "")
        for door in ("overview", "first-topic"):
            self.assertIn("jobs", data["doors"][door], door)
            self.assertEqual(data["doors"][door]["jobs"], {}, door)
        self.assertEqual(data["worker_jobs"], {})
        routes_text = (self.root / "documentation/design/routes.yaml").read_text(encoding="utf-8")
        self.assertIn("# jobs: none — one body, read whole", routes_text)
        self.assertIn("# jobs: none — a frame, not yet a design", routes_text)
        self.assertIn("# worker_jobs: the standing maintenance jobs stand", routes_text)

    def test_cloud_routes_carry_the_standing_jobs(self):
        # Issue #1232: when the run lays the constitution down
        # (the cloud route), the skeleton's worker_jobs section
        # stands filled from the same source the constitution's
        # job table renders from — the five standing jobs, each
        # naming the charter — and the laid-down tree's own
        # routing check resolves them.
        build_starter(self.root, routes=["cloud"])
        data, problem = read_routes(self.root / "documentation/design/routes.yaml")
        self.assertEqual(problem, "")
        self.assertEqual(
            data["worker_jobs"],
            {
                "size-sweep": "documentation/protocol/refactorer.md",
                "extract": "documentation/protocol/refactorer.md",
                "relocate": "documentation/protocol/refactorer.md",
                "docs-sweep": "documentation/protocol/refactorer.md",
                "warnscan": "documentation/protocol/refactorer.md",
            },
        )
        code, out = run_cli(["prove", "load-graph", "--root", str(self.root)])
        self.assertEqual(code, 0, out)

    def test_generated_surfaces_come_from_their_generators(self):
        build_starter(self.root)
        tasks_index = (self.root / "documentation/design/tasks/README.md").read_text(encoding="utf-8")
        self.assertIn("<!-- tasks:begin -->", tasks_index)
        self.assertIn("start-here", tasks_index)
        readme = (self.root / "README.md").read_text(encoding="utf-8")
        self.assertIn("<!-- roadmap:begin -->", readme)
        roadmap = (self.root / "documentation/design/roadmap.yaml").read_text(encoding="utf-8")
        self.assertIn("mode: milestones", roadmap)

    def test_ci_workflow_carries_the_load_graph_and_tasks_jobs(self):
        # Issue #141's lesson, wired: the routing check and the
        # task check run in CI from day one.
        build_starter(self.root)
        workflow = (self.root / ".github/workflows/gameright.yml").read_text(encoding="utf-8")
        self.assertIn("run: |\n          gameright prove load-graph --root .", workflow)
        self.assertIn("run: |\n          gameright doc task check --root .", workflow)
