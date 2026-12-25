"""``gameright setup starter`` tests: the lay-down, the modules,
the refusals, the worksheet, and the dogfood.

The fixture trees are built per-test in temp dirs. Lay-down tests
need the doc toolset (the starter dispatches `doc roadmap` and
`doc task` through the CLI), so they skip when the registry has
no doc commands — the same house pattern as test_cisetup's
generated-command test. The refusal tests that can run without
the toolset (argument validation, the injected-availability
refusal) run everywhere.
"""
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import cli
from gameright.core.found import parse_routes, read_routes
from gameright.core.doclayout import tree_path
from gameright.core.mcp import command_writes
from gameright.core.registry import load_registry
from gameright.core.starter import build_starter, classify_tree

COMMAND_IDS = {c.id for c in load_registry().commands()}
DOC_AVAILABLE = {"doc roadmap", "doc task"} <= COMMAND_IDS

CORE_FILES = [
    "AGENTS.md",
    "README.md",
    "ROADMAP.md",
    "roadmap-badge.json",
    "documentation/design/README.md",
    "documentation/design/overview.md",
    "documentation/design/constraints.md",
    "documentation/design/routes.yaml",
    "documentation/design/prove_rules.yaml",
    "documentation/design/first-topic.md",
    "documentation/design/code-map.md",
    "documentation/design/tunables.md",
    "documentation/design/refs/README.md",
    "documentation/design/benchmarks/README.md",
    "documentation/design/roadmap.yaml",
    "documentation/design/tasks/README.md",
    "documentation/design/tasks/start-here.md",
    "documentation/protocol/README.md",
    "documentation/protocol/agent-protocol.md",
    "documentation/protocol/work-cycle.md",
    "documentation/protocol/handoff.md",
    "documentation/protocol/prove.md",
    "documentation/protocol/tools.md",
    "documentation/protocol/doc-library.md",
    "documentation/protocol/release.md",
    "changelog/README.md",
    "SETUP_NOTES.md",
    ".github/workflows/gameright.yml",
]


def run_cli(argv: list[str]) -> tuple[int, list[str]]:
    stream = io.StringIO()
    with tempfile.TemporaryDirectory() as logs:
        code = cli.main(argv, stream=stream, log_root=Path(logs))
    return code, stream.getvalue().splitlines()


def snapshot(root: Path) -> dict[str, bytes]:
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


@unittest.skipUnless(DOC_AVAILABLE, "the doc toolset is not installed")
class LayDownTests(unittest.TestCase):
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

    def test_rerun_is_idempotent(self):
        build_starter(self.root)
        before = snapshot(self.root)
        found = build_starter(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["written"], 0)
        self.assertEqual(snapshot(self.root), before)

    def test_constitution_carries_a_parseable_job_table(self):
        # Issue #274: the constitution's job table must be
        # machine-findable — a data block in the subset shape
        # parse_routes reads, with stable job ids, a goal
        # statement per job, and its serving tools. The prose
        # table and the block are one table in two renderings:
        # every goal in the block stands in the prose too.
        # The constitution is laid down under the cloud route
        # (issue #557 S2: it is the Cloud route's charter).
        build_starter(self.root, routes=["cloud"])
        text = (self.root / "documentation/protocol/refactorer.md").read_text(encoding="utf-8")
        self.assertIn("## The job table", text)
        self.assertIn("Builders never measure", text)
        blocks = [
            part.split("```", 1)[0]
            for part in text.split("```yaml\n")[1:]
        ]
        tables = [parse_routes(block) for block in blocks]
        tables = [table for table in tables if "jobs" in table]
        self.assertEqual(len(tables), 1, text)
        jobs = tables[0]["jobs"]
        self.assertEqual(
            sorted(jobs),
            ["docs-sweep", "extract", "relocate", "size-sweep", "warnscan"],
        )
        for job_id, entry in jobs.items():
            self.assertIsInstance(entry, dict, job_id)
            goal = entry["goal"]
            self.assertTrue(goal.endswith("."), (job_id, goal))
            self.assertIn(goal, text, job_id)
            tools = entry["tools"]
            self.assertIsInstance(tools, list, job_id)
            self.assertTrue(tools, job_id)
            for tool in tools:
                self.assertTrue(tool.startswith("gameright "), (job_id, tool))

    def test_refactor_recipe_carries_the_rule_level(self):
        # Issue #548: the starter's split-and-move recipe
        # stands at the rule level of the demo recipe it
        # replaces — the no-new-code enumeration with its
        # wiring list, the placement and naming rules, and
        # proof by line-multiset compare — generalized for
        # adopters, with the Godot-specific rules marked as
        # Godot's.
        build_starter(self.root, modules=["refactor"])
        text = (self.root / "documentation/protocol/refactor.md").read_text(encoding="utf-8")
        flat = " ".join(text.split())
        for phrase in (
            "## No new code",
            "No features, tunables, comments, renames, reformats or drive-by cleanups",
            "near-identical existing bodies",
            "Wiring is not new behaviour",
            "stays beside its folder",
            "Basenames are unique repo-wide",
            "Keep a qualifier",
            "helpers never load the facade",
            "line-multiset compare",
            "Godot:",
        ):
            self.assertIn(phrase, flat, phrase)

    def test_prove_rules_laid_down_with_the_default_selection(self):
        # Issue #277 rides the starter (issue #274): a new
        # adoption receives documentation/design/prove_rules.yaml declaring
        # the default selection in full — the class mapping
        # and the docs-size limit the umbrella would otherwise
        # keep as built-in habits.
        build_starter(self.root)
        data, problem = read_routes(self.root / "documentation/design/prove_rules.yaml")
        self.assertEqual(problem, "")
        checks = data["checks"]
        self.assertEqual(checks["contracts"]["classes"], ["drift"])
        self.assertEqual(checks["catalogs"]["classes"], ["drift"])
        self.assertEqual(checks["load-graph"]["classes"], ["claim", "drift"])
        self.assertEqual(checks["docs-size"]["limit"], "8000")
        for name in ("file-cap", "script-cap", "gd-load", "selftests"):
            self.assertEqual(checks[name], {}, name)

    def test_constitution_and_ruleset_follow_the_authored_discipline(self):
        # Scope 4 of issue #274: the two new files are
        # starter-managed authored files, not create-once —
        # an adopter's edit is never silently rewritten: the
        # re-run refuses in plain words naming the file, and
        # --force replaces it deliberately. (The constitution
        # rides the cloud route since issue #557 S2.)
        build_starter(self.root, routes=["cloud"])
        for rel in ("documentation/protocol/refactorer.md", "documentation/design/prove_rules.yaml"):
            target = self.root / rel
            original = target.read_text(encoding="utf-8")
            target.write_text(original + "\nThe adopter's own line.\n", encoding="utf-8")
            found = build_starter(self.root)
            self.assertEqual(found.status, "FAIL", rel)
            self.assertEqual(found.fields["error"], "files-differ", rel)
            self.assertIn(rel, "\n".join(found.lines), rel)
            self.assertIn("The adopter's own line.", target.read_text(encoding="utf-8"), rel)
            found = build_starter(self.root, force=True)
            self.assertEqual(found.status, "PASS", (rel, found.lines))
            self.assertEqual(target.read_text(encoding="utf-8"), original, rel)

    def test_create_once_files_carry_the_record(self):
        # Issue #234: the changelog scheme's local record and
        # the setup record are laid down with the starter.
        found = build_starter(self.root, modules=["graph"], code_roots=["src"])
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["create_once_written"], 2)
        self.assertEqual(found.fields["create_once_present"], 0)
        record = (self.root / "changelog/README.md").read_text(encoding="utf-8")
        self.assertIn("changelog/unreleased/", record)
        self.assertIn("bump:", record)
        self.assertIn("ship:", record)
        self.assertIn("**0.1.0**", record)
        self.assertIn("reset: 0.1.0", record)
        notes = (self.root / "SETUP_NOTES.md").read_text(encoding="utf-8")
        self.assertIn("## What was configured", notes)
        self.assertIn("## What was deliberately skipped, and why", notes)
        self.assertIn("## Layout seams found", notes)
        # The configured section is pre-filled from the run's
        # own facts: the module and code root it was given.
        self.assertIn("Opt-in modules: `graph`", notes)
        self.assertIn("Code roots: `src`", notes)
        self.assertIn("Actor surfaces: `default`", notes)
        for rel in ("changelog/README.md", "SETUP_NOTES.md"):
            self.assertTrue(
                any(line.startswith(f"create-once: {rel} written") for line in found.lines),
                found.lines,
            )

    def test_create_once_files_survive_an_edited_rerun(self):
        build_starter(self.root)
        notes = self.root / "SETUP_NOTES.md"
        record = self.root / "changelog/README.md"
        # The adopter's edit is surgical — prose appended to
        # the standing files, the machine-kept blocks left
        # standing: a wholesale replacement that dropped the
        # blocks would be a re-stated form of the tree, a
        # different act than the edit this test states
        # (issue #946's W1 witness).
        edited_notes = (
            notes.read_text(encoding="utf-8") + "\nEdited by the adopter.\n"
        )
        notes.write_text(edited_notes, encoding="utf-8", newline="\n")
        edited_record = (
            record.read_text(encoding="utf-8") + "\nThe anchor moved: 0.2.0.\n"
        )
        record.write_text(edited_record, encoding="utf-8", newline="\n")
        found = build_starter(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["written"], 0)
        self.assertEqual(found.fields["create_once_written"], 0)
        self.assertEqual(found.fields["create_once_present"], 2)
        self.assertEqual(notes.read_text(encoding="utf-8"), edited_notes)
        self.assertEqual(record.read_text(encoding="utf-8"), edited_record)
        for rel in ("changelog/README.md", "SETUP_NOTES.md"):
            self.assertTrue(
                any(
                    line.startswith(f"create-once: {rel} already exists")
                    for line in found.lines
                ),
                found.lines,
            )

    def test_create_once_files_survive_a_forced_rerun(self):
        build_starter(self.root)
        notes = self.root / "SETUP_NOTES.md"
        notes.write_text("# Edited notes\n", encoding="utf-8")
        managed = self.root / "documentation/design/overview.md"
        managed.write_text("# My own overview\n", encoding="utf-8")
        found = build_starter(self.root, force=True)
        self.assertEqual(found.status, "PASS", found.lines)
        # --force replaced the managed file, as it promises...
        self.assertIn("Status: current plan", managed.read_text(encoding="utf-8"))
        # ...and never reached the create-once file.
        self.assertEqual(notes.read_text(encoding="utf-8"), "# Edited notes\n")
        self.assertEqual(found.fields["create_once_written"], 0)
        self.assertEqual(found.fields["create_once_present"], 2)

    def test_create_once_missing_one_is_recreated_alone(self):
        build_starter(self.root)
        notes = self.root / "SETUP_NOTES.md"
        edited_notes = (
            notes.read_text(encoding="utf-8") + "\nEdited by the adopter.\n"
        )
        notes.write_text(edited_notes, encoding="utf-8", newline="\n")
        (self.root / "changelog/README.md").unlink()
        found = build_starter(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["create_once_written"], 1)
        self.assertEqual(found.fields["create_once_present"], 1)
        self.assertIn("**0.1.0**", (self.root / "changelog/README.md").read_text(encoding="utf-8"))
        self.assertEqual(notes.read_text(encoding="utf-8"), edited_notes)

    def test_absent_modules_leave_no_trace(self):
        build_starter(self.root)
        for rel in (
            "documentation/protocol/load-graph.md", "documentation/protocol/worker.md",
            "documentation/protocol/session-default.md", "documentation/protocol/refactor.md",
            "documentation/design/tools-code-map.md", "documentation/design/archives.md",
        ):
            self.assertFalse((self.root / rel).exists(), rel)
        routes = (self.root / "documentation/design/routes.yaml").read_text(encoding="utf-8")
        self.assertNotIn("load-graph", routes)
        index = (self.root / "documentation/protocol/README.md").read_text(encoding="utf-8")
        self.assertNotIn("session-", index)

    def test_each_module_lays_down_and_passes(self):
        cases = {
            "graph": ({}, ["documentation/protocol/load-graph.md"]),
            "sessions": ({}, ["documentation/protocol/session-default.md"]),
            "phases": ({}, [
                "documentation/protocol/session-default.md",
                "documentation/protocol/session-default-discuss.md",
                "documentation/protocol/session-default-plan.md",
                "documentation/protocol/session-default-implement.md",
                "documentation/protocol/session-default-verify.md",
            ]),
            "worker": ({}, ["documentation/protocol/worker.md", "documentation/protocol/worker-jobs/README.md"]),
            "language": ({"languages": ["python"]}, ["documentation/protocol/language-python.md"]),
            "refactor": ({}, ["documentation/protocol/refactor.md"]),
            "tools-code-map": ({}, ["documentation/design/tools-code-map.md"]),
            "tool-catalogues": ({"tool_areas": ["build"]}, ["documentation/protocol/tools-build.md"]),
            "machine": ({"machines": ["laptop"]}, ["documentation/protocol/machine-laptop.md"]),
            "media": ({}, ["documentation/protocol/media-generation.md"]),
            "coverage": ({}, ["documentation/protocol/coverage.md"]),
            "freeze": ({}, ["documentation/protocol/freeze.md"]),
            "archives": ({}, ["documentation/design/archives.md"]),
            "automation": ({}, ["documentation/protocol/automation.md"]),
            "skills": ({}, ["documentation/protocol/skills.md"]),
        }
        for module, (kwargs, files) in cases.items():
            with self.subTest(module=module):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    found = build_starter(root, modules=[module], **kwargs)
                    self.assertEqual(found.status, "PASS", found.lines)
                    for rel in files:
                        self.assertTrue((root / rel).is_file(), rel)

    def test_all_modules_together(self):
        found = build_starter(
            self.root,
            topic="navigation",
            surfaces=["build", "web"],
            code_roots=["src"],
            modules=[
                "graph", "phases", "worker", "language", "refactor",
                "tools-code-map", "tool-catalogues", "machine", "media",
                "coverage", "freeze", "archives", "automation", "skills",
            ],
            languages=["python", "gdscript"],
            machines=["laptop"],
            tool_areas=["build"],
        )
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue((self.root / "documentation/design/navigation.md").is_file())
        self.assertTrue((self.root / "documentation/protocol/session-web-verify.md").is_file())
        self.assertTrue((self.root / "documentation/protocol/language-gdscript.md").is_file())
        routes = (self.root / "documentation/design/routes.yaml").read_text(encoding="utf-8")
        self.assertIn("code_roots: [src]", routes)

    def test_phases_implies_sessions(self):
        found = build_starter(self.root, modules=["phases"])
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue(any("includes the sessions module" in line for line in found.lines))
        self.assertTrue((self.root / "documentation/protocol/session-default.md").is_file())

    def test_agents_md_merges_into_an_existing_file(self):
        (self.root / "AGENTS.md").write_text(
            "# Our agents file\n\nHouse rules live here.\n", encoding="utf-8"
        )
        found = build_starter(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        text = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("House rules live here.", text)
        self.assertIn("<!-- gameright-starter:begin -->", text)
        build_starter(self.root)
        text = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        self.assertEqual(text.count("<!-- gameright-starter:begin -->"), 1)

    def test_readme_prose_survives_and_markers_are_added(self):
        (self.root / "README.md").write_text(
            "# My project\n\nIt does things.\n", encoding="utf-8"
        )
        found = build_starter(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        text = (self.root / "README.md").read_text(encoding="utf-8")
        self.assertIn("It does things.", text)
        self.assertIn("<!-- roadmap:begin -->", text)

    def test_differing_file_refused_then_forced(self):
        build_starter(self.root)
        target = self.root / "documentation/design/overview.md"
        target.write_text("# My own overview\n", encoding="utf-8")
        found = build_starter(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "files-differ")
        self.assertEqual(target.read_text(encoding="utf-8"), "# My own overview\n")
        found = build_starter(self.root, force=True)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn("Status: current plan", target.read_text(encoding="utf-8"))

    def test_existing_corpus_refused(self):
        design = self.root / "design"
        design.mkdir()
        (design / "legacy.md").write_text("# Legacy\n\nStatus: current plan\n", encoding="utf-8")
        found = build_starter(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "existing-corpus")
        self.assertFalse((design / "routes.yaml").exists())

    def test_acceptance_flow(self):
        # Issue #139's acceptance, walked: the fresh fixture is
        # given a code-map row, a second task and a roadmap item
        # through the owning commands, and the checks still pass.
        build_starter(self.root)
        (self.root / "scripts").mkdir()
        (self.root / "scripts/main.py").write_text("print('hi')\n", encoding="utf-8")
        map_path = self.root / "documentation/design/code-map.md"
        map_path.write_text(
            map_path.read_text(encoding="utf-8") + "| Core loop | `scripts/main.py` |\n",
            encoding="utf-8",
        )
        code, lines = run_cli(["doc", "code-map", "check", "--root", str(self.root)])
        self.assertEqual(code, 0, lines)
        code, lines = run_cli([
            "doc", "task", "new", "--root", str(self.root),
            "--id", "second", "--owner", "build", "--title", "Second task",
            "--done-when", "it is done", "--resume", "start here",
        ])
        self.assertEqual(code, 0, lines)
        for argv in (
            ["doc", "roadmap", "milestone", "--id", "m1", "--title", "One"],
            ["doc", "roadmap", "add", "--milestone", "m1", "--id", "i1", "--title", "Item",
             "--manual", "fixture tree — no GitHub board"],
            ["doc", "roadmap", "render"],
        ):
            code, lines = run_cli(argv + ["--root", str(self.root)])
            self.assertEqual(code, 0, (argv, lines))
        for argv in (
            ["prove", "load-graph"],
            ["doc", "task", "check"],
            ["doc", "roadmap", "check"],
        ):
            code, lines = run_cli(argv + ["--root", str(self.root)])
            self.assertEqual(code, 0, (argv, lines))

    def test_handler_end_to_end(self):
        code, lines = run_cli(["setup", "starter", "--root", str(self.root)])
        self.assertEqual(code, 0, lines)
        self.assertTrue(any(line.startswith("RESULT PASS") for line in lines))
        code, lines = run_cli(["setup", "starter", "--classify", "--root", str(self.root)])
        self.assertEqual(code, 0, lines)
        self.assertTrue(any(line.startswith("RESULT INFO") for line in lines))


@unittest.skipUnless(DOC_AVAILABLE, "the doc toolset is not installed")
class PostureGenerationTests(unittest.TestCase):
    """Issue #1124: the starter's generation phase takes
    the posture's own behaviour — under local-git and none
    the CI render stands down by name and no workflow files
    are written; workflow files already standing from an
    earlier github run are left standing by name, never
    compared or removed; under github the generation
    renders exactly as it always has."""

    WORKFLOWS = [
        ".github/workflows/gameright.yml",
    ]

    # The retired auto-render workflow (issue #1308): no
    # generation writes it, but a copy standing from an
    # earlier era is a workflow file of the family — the
    # posture stand-down names it left standing like the
    # rest (cisetup's CI_WORKFLOW_RELS).
    RETIRED_WORKFLOW = ".github/workflows/gameright-autorender.yml"

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def test_local_git_laydown_renders_no_workflows(self):
        found = build_starter(self.root, source_control="local-git")
        self.assertEqual(found.status, "PASS", found.lines)
        for rel in self.WORKFLOWS:
            self.assertFalse((self.root / rel).exists(), rel)
        self.assertTrue(found.fields["ci_stood_down"])
        self.assertEqual(found.fields["ci_left_standing"], 0)
        text = "\n".join(found.lines)
        self.assertIn("The CI setup stands down", text)
        self.assertIn("local-git", text)
        self.assertIn("GitHub Actions workflows", text)
        self.assertEqual(found.fields["checks"], "5/5")

    def test_none_laydown_renders_no_workflows(self):
        found = build_starter(self.root, source_control="none")
        self.assertEqual(found.status, "PASS", found.lines)
        for rel in self.WORKFLOWS:
            self.assertFalse((self.root / rel).exists(), rel)
        self.assertTrue(found.fields["ci_stood_down"])
        text = "\n".join(found.lines)
        self.assertIn("The CI setup stands down", text)
        self.assertIn("posture is none", text)
        self.assertEqual(found.fields["checks"], "5/5")

    def test_github_laydown_renders_as_it_always_has(self):
        found = build_starter(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        for rel in self.WORKFLOWS:
            self.assertTrue((self.root / rel).is_file(), rel)
        self.assertNotIn("ci_stood_down", found.fields)
        self.assertNotIn("stands down", "\n".join(found.lines))

    def test_rerun_over_a_local_git_tree_is_idempotent(self):
        first = build_starter(self.root, source_control="local-git")
        self.assertEqual(first.status, "PASS", first.lines)
        before = snapshot(self.root)
        second = build_starter(self.root)
        self.assertEqual(second.status, "PASS", second.lines)
        # The recorded posture governs a run that names
        # nothing: the stand-down is named again and the
        # tree is byte-for-byte what the first run left.
        self.assertTrue(second.fields["ci_stood_down"])
        self.assertIn(
            "The CI setup stands down", "\n".join(second.lines))
        self.assertEqual(snapshot(self.root), before)

    def test_posture_flip_leaves_standing_workflows_untouched(self):
        first = build_starter(self.root)
        self.assertEqual(first.status, "PASS", first.lines)
        # A retired workflow standing from an earlier era
        # joins the family the stand-down leaves standing.
        retired = self.root / self.RETIRED_WORKFLOW
        retired.write_text("# from an earlier era\n", encoding="utf-8")
        standing = self.WORKFLOWS + [self.RETIRED_WORKFLOW]
        before = {
            rel: (self.root / rel).read_bytes() for rel in standing
        }
        flipped = build_starter(self.root, source_control="local-git")
        self.assertEqual(flipped.status, "PASS", flipped.lines)
        self.assertTrue(flipped.fields["ci_stood_down"])
        self.assertEqual(flipped.fields["ci_left_standing"], 2)
        text = "\n".join(flipped.lines)
        for rel in standing:
            self.assertIn(f"left standing: {rel}", text)
            self.assertEqual((self.root / rel).read_bytes(), before[rel])
        # And back: the github posture renders the checks
        # workflow again. The retired file is never
        # regenerated — and while it stands, the tree's own
        # `setup ci --check` fails on it as the retirement's
        # leftover (issue #1308: the file would error on
        # every push), so the flip back first takes the
        # check's named act and deletes it.
        blocked = build_starter(self.root, source_control="github")
        self.assertEqual(blocked.status, "FAIL", blocked.lines)
        self.assertIn(
            "error=autorender-retired", "\n".join(blocked.lines)
        )
        retired.unlink()
        back = build_starter(self.root, source_control="github")
        self.assertEqual(back.status, "PASS", back.lines)
        self.assertNotIn("ci_stood_down", back.fields)
        self.assertEqual(
            (self.root / self.WORKFLOWS[0]).read_bytes(),
            before[self.WORKFLOWS[0]],
        )


@unittest.skipUnless(DOC_AVAILABLE, "the doc toolset is not installed")
class RouteGenerationTests(unittest.TestCase):
    """Issue #557, slice S2: the starter takes the route
    declaration as plan inputs and renders the agent-facing
    files from it — the router table's Recognize column, one
    protocol file per route, per-profile incorporation and
    setup files, and the Refactorer constitution as the
    Cloud route's maintenance charter."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def _declared(self):
        data, problem = read_routes(tree_path(self.root, "design/routes.yaml"))
        self.assertEqual(problem, "")
        from gameright.core.routedecl import declared_routes
        return declared_routes(data)

    def test_no_routes_renders_no_route_family_and_no_refactorer(self):
        # The no-route default: today's starter shape minus the
        # absorbed Refactorer fixture — the constitution, its
        # router row, its index row and its gate are all gone,
        # and nothing of the route family stands.
        found = build_starter(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["routes"], "none")
        self.assertFalse((self.root / "documentation/protocol/refactorer.md").exists())
        self.assertEqual(list((self.root / "protocol").glob("route-*.md")), [])
        self.assertEqual(list((self.root / "protocol").glob("agent-*-setup.md")), [])
        for rel in ("AGENTS.md", "documentation/protocol/README.md",
                    "documentation/design/routes.yaml", "SETUP_NOTES.md"):
            text = (self.root / rel).read_text(encoding="utf-8")
            self.assertNotIn("efactorer", text, rel)
        # The Recognize column stands even with no routes: the
        # table's shape is the demo's, restored whole.
        agents = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("| Who is acting | Recognize | Start from |", agents)

    def test_local_renders_its_protocol_and_the_recognize_column(self):
        found = build_starter(self.root, routes=["local"])
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["checks"], "5/5")
        route_doc = (self.root / "documentation/protocol/route-local.md").read_text(encoding="utf-8")
        self.assertIn("The Local route", route_doc)
        self.assertIn("worktree the user opened", route_doc)
        agents = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("| Who is acting | Recognize | Start from |", agents)
        self.assertIn("You can write the checkout where you run", agents)
        self.assertIn("`documentation/protocol/route-local.md`", agents)
        # Local alone carries no Refactorer fixture.
        self.assertFalse((self.root / "documentation/protocol/refactorer.md").exists())
        routes, profiles = self._declared()
        self.assertEqual([r.name for r in routes], ["local"])
        self.assertEqual(profiles, [])

    def test_cloud_renders_the_charter(self):
        found = build_starter(self.root, routes=["cloud"])
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue((self.root / "documentation/protocol/refactorer.md").is_file())
        route_doc = (self.root / "documentation/protocol/route-cloud.md").read_text(encoding="utf-8")
        self.assertIn("chartered maintenance role", route_doc)
        self.assertIn("documentation/protocol/refactorer.md", route_doc)
        agents = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("The Refactorer (size and clutter work only)", agents)
        data, problem = read_routes(self.root / "documentation/design/routes.yaml")
        self.assertEqual(problem, "")
        self.assertIn("refactorer", data["gates"])
        # Cloud solo: no profile, so no setup docs.
        self.assertEqual(list((self.root / "protocol").glob("agent-*-setup.md")), [])

    def test_web_renders_the_emit_language(self):
        found = build_starter(self.root, routes=["web"])
        self.assertEqual(found.status, "PASS", found.lines)
        route_doc = (self.root / "documentation/protocol/route-web.md").read_text(encoding="utf-8")
        self.assertIn('"gates pass", not "proved"', route_doc)
        self.assertIn("cannot access or edit the", route_doc)
        self.assertFalse((self.root / "documentation/protocol/refactorer.md").exists())

    def test_grok_profile_renders_its_files_and_setup_doc(self):
        found = build_starter(self.root, routes=["local"], agents=["grok-build"])
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["profiles"], "grok-build")
        frame = (self.root / ".grok/config.toml").read_text(encoding="utf-8")
        self.assertIn("frame, not a finished config", frame)
        self.assertIn("What this file is: Grok's project config", frame)
        self.assertIn("owner section", frame)
        setup = (self.root / "documentation/protocol/agent-grok-build-setup.md").read_text(encoding="utf-8")
        self.assertIn("## What it may do without asking", setup)
        self.assertIn("## What it must ask for first", setup)
        self.assertIn("## The first message", setup)
        self.assertIn("`.grok/config.toml`", setup)
        agents = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("The grok-build agent (Local)", agents)
        # The declaration the tree carries is the declaration
        # the generation rendered from: the profile's facts
        # round-trip through the reader.
        _routes, profiles = self._declared()
        self.assertEqual(len(profiles), 1)
        profile = profiles[0]
        self.assertEqual(profile.name, "grok-build")
        self.assertEqual(profile.route, "local")
        self.assertEqual(
            profile.files,
            ((".grok/config.toml",
              "Grok's project config: the MCP server declaration "
              "and the permission allowlist Grok loads when the "
              "folder is trusted"),),
        )
        self.assertIn("a design decision", profile.ask)
        self.assertTrue(profile.boot.startswith("The user's first message"))

    def test_a_profiles_route_is_declared_with_it(self):
        # --agent alone: the profile's route joins the declared
        # routes, and its route file renders too.
        found = build_starter(self.root, agents=["grok-bot"])
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["routes"], "cloud")
        self.assertTrue((self.root / "documentation/protocol/route-cloud.md").is_file())
        self.assertTrue((self.root / "documentation/protocol/refactorer.md").is_file())
        self.assertTrue((self.root / "documentation/protocol/agent-grok-bot-setup.md").is_file())

    def test_routed_rerun_is_idempotent(self):
        build_starter(self.root, routes=["local"], agents=["grok-build"])
        before = snapshot(self.root)
        found = build_starter(self.root, routes=["local"], agents=["grok-build"])
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["written"], 0)
        self.assertEqual(snapshot(self.root), before)

    def test_dropped_declaration_reports_left_standing(self):
        # Lay down cloud, then replace the declaration with a
        # plain tree's (the owner's hand edit): the re-render
        # leaves the charter and the route file standing, and
        # reports both by name — never silently orphaned.
        build_starter(self.root, routes=["cloud"])
        with tempfile.TemporaryDirectory() as tmp:
            plain = Path(tmp)
            build_starter(plain)
            plain_routes = (plain / "documentation/design/routes.yaml").read_text(encoding="utf-8")
        (self.root / "documentation/design/routes.yaml").write_text(plain_routes, encoding="utf-8")
        found = build_starter(self.root, force=True)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["left_standing"], 2)
        named = "\n".join(found.lines)
        self.assertIn("left standing: documentation/protocol/refactorer.md", named)
        self.assertIn("left standing: documentation/protocol/route-cloud.md", named)
        self.assertTrue((self.root / "documentation/protocol/refactorer.md").is_file())
        # The protocol index stays truthful about what stands:
        # both files are indexed, marked as left standing, so
        # the tree still passes its own checks (5/5 above).
        index = (self.root / "documentation/protocol/README.md").read_text(encoding="utf-8")
        self.assertIn("documentation/protocol/refactorer.md", index)
        self.assertIn("left standing", index)

    def test_custom_route_declared_in_the_tree_renders(self):
        # A custom route (and a profile riding it, with facts)
        # declared by hand in design/routes.yaml: the starter
        # takes the file over with --force and renders the
        # route's file from the nearest preset's language, the
        # substitutions stated on its face.
        design = self.root / "design"
        design.mkdir()
        (design / "routes.yaml").write_text(
            "version: 1\n"
            "\n"
            "boot:\n"
            "  agents: AGENTS.md\n"
            "  paths:\n"
            "    default: protocol/work-cycle.md\n"
            "  routes:\n"
            "    review-tablet:\n"
            "      reach: none\n"
            "      code: emit\n"
            "      execution: none\n"
            "      persistence: session\n"
            "  profiles:\n"
            "    tablet-reviewer:\n"
            "      route: review-tablet\n"
            "      allow:\n"
            "        - a written review of the change it was handed\n",
            encoding="utf-8",
        )
        found = build_starter(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "files-differ")
        found = build_starter(self.root, force=True)
        self.assertEqual(found.status, "PASS", found.lines)
        route_doc = (self.root / "protocol/route-review-tablet.md").read_text(encoding="utf-8")
        self.assertIn("custom vector", route_doc)
        self.assertIn("nearest preset is Web", route_doc)
        self.assertIn("Execution is none", route_doc)
        setup = (self.root / "protocol/agent-tablet-reviewer-setup.md").read_text(encoding="utf-8")
        self.assertIn("a written review of the change it was handed", setup)
        routes, profiles = self._declared()
        self.assertEqual([r.name for r in routes], ["review-tablet"])
        self.assertEqual(profiles[0].route, "review-tablet")

    def test_profile_declaring_a_managed_path_is_refused(self):
        design = self.root / "design"
        design.mkdir()
        (design / "routes.yaml").write_text(
            "version: 1\n"
            "\n"
            "boot:\n"
            "  profiles:\n"
            "    squatter:\n"
            "      route: local\n"
            "      files:\n"
            "        SETUP_NOTES.md: the agent's own notes\n",
            encoding="utf-8",
        )
        found = build_starter(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "route-file-collision")
        self.assertIn("SETUP_NOTES.md", "\n".join(found.lines))
        self.assertFalse((self.root / "protocol/agent-protocol.md").exists())


class SelfCreatedRootTests(unittest.TestCase):
    """Issue #567: the starter creates its own root. Root
    resolution demands a project marker, and the starter is
    the command that creates the markers — so run bare in an
    empty directory (the documented clean case) it takes the
    working directory itself as the root and says so on its
    face. The exception is the starter handler's alone: a
    marked ancestor still wins, and every other command
    still refuses no-root."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self._cwd = os.getcwd()
        self.addCleanup(os.chdir, self._cwd)

    @unittest.skipUnless(DOC_AVAILABLE, "the doc toolset is not installed")
    def test_bare_starter_in_an_empty_directory_creates_its_own_root(self):
        os.chdir(self.root)
        code, lines = run_cli(["setup", "starter"])
        self.assertEqual(code, 0, lines)
        self.assertTrue(
            any("creates its own root" in line for line in lines), lines
        )
        result = [line for line in lines if line.startswith("RESULT")][-1]
        self.assertTrue(result.startswith("RESULT PASS"), result)
        self.assertIn("root_source=working-directory", result)
        # The starter tree stands in the directory itself.
        for rel in ("AGENTS.md", "SETUP_NOTES.md", "documentation/design/routes.yaml"):
            self.assertTrue((self.root / rel).is_file(), rel)

    @unittest.skipUnless(DOC_AVAILABLE, "the doc toolset is not installed")
    def test_bare_starter_under_a_marked_ancestor_resolves_to_it(self):
        (self.root / ".git").mkdir()
        nested = self.root / "inner" / "deeper"
        nested.mkdir(parents=True)
        os.chdir(nested)
        code, lines = run_cli(["setup", "starter"])
        self.assertEqual(code, 0, lines)
        self.assertFalse(
            any("creates its own root" in line for line in lines), lines
        )
        result = [line for line in lines if line.startswith("RESULT")][-1]
        self.assertNotIn("root_source", result)
        # The lay-down anchored at the marked ancestor, not
        # in the directory the command was run from.
        self.assertTrue((self.root / "documentation" / "design" / "routes.yaml").is_file())
        self.assertFalse((nested / "design").exists())

    def test_another_command_bare_in_an_empty_directory_still_refuses(self):
        os.chdir(self.root)
        code, lines = run_cli(["doc", "changelog", "next"])
        self.assertEqual(code, 1, lines)
        self.assertIn("error=no-root", lines[-1])
        self.assertEqual(list(self.root.iterdir()), [])


class RefusalTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def test_unknown_module_refused(self):
        found = build_starter(self.root, modules=["bogus"])
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "bad-arguments")
        self.assertTrue(any("graph" in line for line in found.lines))
        self.assertEqual(list(self.root.iterdir()), [])

    def test_unknown_route_refused(self):
        found = build_starter(self.root, routes=["sideways"])
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "bad-arguments")
        text = "\n".join(found.lines)
        self.assertIn("sideways", text)
        self.assertIn("local, cloud, web", text)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_unknown_agent_refused(self):
        found = build_starter(self.root, agents=["nobody"])
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "bad-arguments")
        text = "\n".join(found.lines)
        self.assertIn("nobody", text)
        self.assertIn("grok-bot, grok-build, human-operator, opencode", text)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_parameterised_module_without_its_parameter_refused(self):
        for module in ("language", "machine", "tool-catalogues"):
            with self.subTest(module=module):
                found = build_starter(self.root, modules=[module])
                self.assertEqual(found.status, "FAIL")
                self.assertEqual(found.fields["error"], "bad-arguments")
                self.assertEqual(list(self.root.iterdir()), [])

    def test_bad_topic_refused(self):
        found = build_starter(self.root, topic="Not A Slug")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "bad-arguments")

    def test_doc_toolset_missing_refused_before_writing(self):
        found = build_starter(self.root, available=set())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "doc-toolset-missing")
        self.assertEqual(list(self.root.iterdir()), [])

    def test_missing_root_is_an_honest_info(self):
        found = build_starter(self.root / "gone")
        self.assertEqual(found.status, "INFO")


class ClassifyTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        design = self.root / "design"
        protocol = self.root / "protocol"
        design.mkdir()
        protocol.mkdir()
        (design / "combat.md").write_text(
            "# Combat\n\nStatus: current plan\n", encoding="utf-8")
        (design / "build-tools.md").write_text(
            "# Build tools\n\nStatus: protocol\n", encoding="utf-8")
        (design / "refactor-plan.md").write_text(
            "# Refactor plan\n\nStatus: current plan\n", encoding="utf-8")
        (protocol / "old-law.md").write_text(
            "# Old law\n\nStatus: settled\n", encoding="utf-8")

    def test_worksheet_classifies_each_doc(self):
        found = classify_tree(self.root)
        self.assertEqual(found.status, "INFO", found.lines)
        self.assertEqual(found.fields["docs"], 4)
        by_rel = {line.split(" | ")[0]: line for line in found.lines}
        self.assertIn("class: design", by_rel["design/combat.md"])
        self.assertIn("class: protocol", by_rel["design/build-tools.md"])
        self.assertIn("-> protocol/build-tools.md", by_rel["design/build-tools.md"])
        self.assertIn("class: hybrid", by_rel["design/refactor-plan.md"])
        self.assertIn("class: protocol", by_rel["protocol/old-law.md"])
        self.assertIn("nothing was moved", found.lines[-1])

    def test_worksheet_writes_nothing(self):
        before = snapshot(self.root)
        classify_tree(self.root)
        self.assertEqual(snapshot(self.root), before)

    def test_empty_tree_classifies_to_the_laydown_pointer(self):
        with tempfile.TemporaryDirectory() as tmp:
            found = classify_tree(Path(tmp))
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["docs"], 0)
        self.assertTrue(any("no corpus yet" in line for line in found.lines))


class RegistryTests(unittest.TestCase):

    def test_mcp_access_classification(self):
        command = next(
            c for c in load_registry().commands() if c.id == "setup starter"
        )
        self.assertTrue(command_writes(command, {}))
        self.assertFalse(command_writes(command, {"classify": True}))


if __name__ == "__main__":
    unittest.main()
