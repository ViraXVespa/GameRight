"""``gameright setup ci`` tests: surface detection, generation, write discipline.

The fixture trees are built per-test in temp dirs. The YAML sanity
check is structural — indentation and job keys — because the suite
is stdlib-only like the package: no PyYAML anywhere. The
auto-render runner's tests use fixture git repos with a local bare
remote, never the network.
"""
import contextlib
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import __version__, cli
from gameright.core import cisetup
from gameright.core.cisetup import (
    AUTORENDER_WORKFLOW_REL,
    COMMIT_MESSAGE,
    WORKFLOW_REL,
    auto_render_run,
    build_ci,
    detect_surfaces,
    render_autorender_workflow,
    render_workflow,
)
from gameright.core.registry import load_registry

FULL_TREE_FILES = {
    "CHANGELOG.md": "# Changelog\n\n## 0.1.0 — 2026-01-01\n\n- Start.\n",
    "deps.toml": '[git]\nkind = "program"\nrequired = true\n',
    "design/roadmap.yaml": "milestones: []\n",
    "design/code-map.md": "# Code map\n",
    "design/routes.yaml": "code_roots: [scripts]\n",
    "design/prove_rules.yaml": "checks: {}\n",
    "scripts/tool.py": "print('hi')\n",
    "scripts/game.gd": "extends Node\n",
}

ALL_SURFACES = [
    "changelog", "roadmap", "code-map", "contracts", "load-graph",
    "file-cap", "script-cap", "deps", "prove",
]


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


def job_steps(workflow: str) -> dict[str, list[str]]:
    """{job: [step text, ...]} for a generated workflow, in order.

    Structural parse, indentation-based like job_names: job keys
    sit at two spaces under `jobs:`, a step opens with six spaces
    and a dash, and its text runs until the next step or job.
    """
    lines = workflow.splitlines()
    start = lines.index("jobs:")
    jobs: dict[str, list[list[str]]] = {}
    job: str | None = None
    step: list[str] | None = None
    for line in lines[start + 1 :]:
        if line and not line.startswith(" "):
            break
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip(" "))
        if indent == 2 and line.rstrip().endswith(":"):
            job = line.strip()[:-1]
            jobs[job] = []
            step = None
        elif indent == 6 and line.startswith("      - ") and job is not None:
            step = [line.strip()]
            jobs[job].append(step)
        elif indent > 6 and step is not None:
            step.append(line.strip())
    return {
        name: ["\n".join(parts) for parts in steps] for name, steps in jobs.items()
    }


def step_kind(step: str) -> str:
    """The ordering class of one emitted step: checkout /
    setup-python / install are the setup prefix, in
    dependency-rank order; anything else is a work step.
    """
    if "actions/checkout@" in step:
        return "checkout"
    if "actions/setup-python@" in step:
        return "setup-python"
    if "pip install" in step:
        return "install"
    return "work"


def run_values(workflow: str) -> list[str]:
    """Every step's `run` value in a generated workflow, in order.

    A small reader for the scalar shapes a workflow can carry —
    not a general YAML parser (the suite is stdlib-only, like the
    package). It models the two YAML rules that decide a run
    step's value: a literal block scalar (`run: |`) reads
    verbatim, and a plain scalar reads under the comment rule —
    the first ` #` starts a comment and the value ends there,
    the silent truncation DepthDriver's issue #906 hit.
    """
    values: list[str] = []
    lines = workflow.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.lstrip(" ")
        if not stripped.startswith("run: "):
            i += 1
            continue
        indent = len(line) - len(stripped)
        rest = stripped[len("run: ") :]
        if rest != "|":
            cut = rest.find(" #")
            if cut != -1:
                rest = rest[:cut]
            values.append(rest.rstrip())
            i += 1
            continue
        block: list[str] = []
        i += 1
        while i < len(lines):
            inner = lines[i]
            inner_indent = len(inner) - len(inner.lstrip(" "))
            if inner.strip() and inner_indent <= indent:
                break
            block.append(inner[indent + 2 :] if inner.strip() else "")
            i += 1
        while block and not block[-1]:
            block.pop()
        values.append("\n".join(block) + "\n" if block else "")
    return values


# The work steps the generator emits, duration-classified
# (issue #259). Classes are seconds, as orders of magnitude
# rather than false precision: each command is a local scan or
# validation, complete in seconds in this repo's own CI. A work
# step matching no entry here is unclassified, and the ordering
# tests fail on it.
WORK_STEP_CLASSES = {
    "gameright doc changelog check": 60,  # reads the PR diff, validates its entries
    "gameright doc roadmap check": 30,
    "gameright doc code-map check": 30,
    "gameright prove contracts": 30,
    "gameright prove load-graph": 30,
    "gameright doc task check": 30,
    "gameright prove file-cap": 60,  # walks every file under the code roots
    "gameright prove script-cap": 30,
    "gameright prove prove": 60,  # selects from the diff, then runs the selected checks
    "gameright.core.cisetup autorender": 60,  # renders, then a git commit/push
}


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
        # doc code-map check INFO-skips over a missing map, so
        # routes alone do not earn the job.
        with make_tree({"design/routes.yaml": "code_roots: [scripts]\n"}) as root:
            surfaces, _ = detect_surfaces(Path(root))
        self.assertEqual(surfaces, ["contracts", "load-graph"])
        with make_tree({"design/code-map.md": "# Code map\n"}) as root:
            surfaces, _ = detect_surfaces(Path(root))
        self.assertEqual(surfaces, ["code-map"])

    def test_load_graph_surface_rides_the_routes_file(self):
        # The routing check's universe is the routes file itself:
        # readable routes earn the job beside contracts (#139/#141).
        with make_tree({"design/routes.yaml": "code_roots: [scripts]\n"}) as root:
            surfaces, _ = detect_surfaces(Path(root))
        self.assertIn("load-graph", surfaces)

    def test_tasks_surface_is_the_tasks_folder(self):
        # doc task check fails over a missing folder, so the
        # folder's presence is the surface.
        with make_tree({"design/tasks/README.md": "# Tasks\n"}) as root:
            surfaces, _ = detect_surfaces(Path(root))
        self.assertEqual(surfaces, ["tasks"])

    def test_file_cap_needs_code_under_the_roots(self):
        # Routes declared but no code under them: file-cap would
        # INFO over the empty universe, so no job.
        with make_tree({"design/routes.yaml": "code_roots: [scripts]\n"}) as root:
            surfaces, _ = detect_surfaces(Path(root))
        self.assertEqual(surfaces, ["contracts", "load-graph"])
        files = {
            "design/routes.yaml": "code_roots: [scripts]\n",
            "scripts/tool.py": "print('hi')\n",
        }
        with make_tree(files) as root:
            surfaces, _ = detect_surfaces(Path(root))
        self.assertEqual(surfaces, ["contracts", "load-graph", "file-cap"])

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
        self.assertEqual(surfaces, ["contracts", "load-graph", "file-cap"])
        # A .py file alone is not a configured type here.
        files.pop("src/main.rs")
        with make_tree(files) as root:
            surfaces, _ = detect_surfaces(Path(root))
        self.assertEqual(surfaces, ["contracts", "load-graph"])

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
        # deps is the one surface with no job (issue #361): the
        # job set is the surface set minus it.
        text = render_workflow(ALL_SURFACES, "9.9.9")
        self.assertEqual(
            job_names(text), [s for s in ALL_SURFACES if s != "deps"]
        )
        text = render_workflow(["roadmap"], "9.9.9")
        self.assertEqual(job_names(text), ["roadmap"])

    def test_deps_renders_the_scoping_comment_not_a_job(self):
        # Issue #361: where the deps job would have stood, the
        # workflow carries the scoping comment; no step runs it.
        text = render_workflow(["deps"], "9.9.9")
        self.assertEqual(job_names(text), [])
        self.assertIn("# No deps job, deliberately (issue #361)", text)
        self.assertIn("stock CI runner is never that", text)
        self.assertFalse(
            any("prove deps" in value for value in run_values(text))
        )

    def test_load_graph_and_tasks_jobs_run_their_checks(self):
        # The starter's CI promise (#139/#141): the routing and
        # task checks run in CI from lay-down.
        text = render_workflow(["load-graph", "tasks"], "9.9.9")
        self.assertIn("run: |\n          gameright prove load-graph --root .", text)
        self.assertIn("run: |\n          gameright doc task check --root .", text)

    def test_yaml_structure_is_sound(self):
        # Structural sanity in place of a YAML parser: no tabs, even
        # indentation, and the pin and triggers promised.
        text = render_workflow(ALL_SURFACES, "9.9.9")
        self.assertNotIn("\t", text)
        for line in text.splitlines():
            stripped = line.lstrip(" ")
            self.assertEqual((len(line) - len(stripped)) % 2, 0, line)
        for key in ("name: GameRight checks", "on:", "permissions:", "jobs:"):
            self.assertIn(key, text)
        self.assertIn("  pull_request:", text)
        self.assertIn("  push:", text)
        self.assertIn("  workflow_dispatch:", text)
        self.assertIn('pip install "gameright==9.9.9"', text)
        self.assertIn("generated by `gameright setup ci` (gameright 9.9.9)", text.lower())

    def test_push_trigger_runs_plain_jobs_on_the_default_branch_only(self):
        # Issue #334: the workflow fires on push, so a direct push
        # to the default branch runs the tree checks instead of
        # landing unchecked. The plain jobs carry the auto-render
        # workflow's default-branch guard — a push to a PR branch
        # skips them (its pull_request runs cover it) — while the
        # diff-driven jobs stay pull_request-only, as before.
        text = render_workflow(ALL_SURFACES, "9.9.9")
        guard = (
            "if: github.event_name != 'push' || "
            "github.ref_name == github.event.repository.default_branch"
        )
        plain_jobs = (
            "roadmap", "code-map", "contracts", "load-graph",
            "file-cap", "script-cap",
        )
        for job in plain_jobs:
            self.assertIn(f"  {job}:\n    {guard}", text)
        # tasks is a plain job too; ALL_SURFACES carries no tasks
        # surface (the fixture tree has no task folder), so render
        # it on its own to pin its guard.
        tasks_text = render_workflow(["tasks"], "9.9.9")
        self.assertIn(f"  tasks:\n    {guard}", tasks_text)
        for job in ("changelog", "prove"):
            self.assertIn(
                f"  {job}:\n    if: github.event_name == 'pull_request'",
                text,
            )
        self.assertNotIn(f"  changelog:\n    {guard}", text)
        self.assertNotIn(f"  prove:\n    {guard}", text)

    def test_changelog_job_carries_the_pr_diff_plumbing(self):
        text = render_workflow(["changelog"], "9.9.9")
        self.assertIn("fetch-depth: 0", text)
        self.assertIn("if: github.event_name == 'pull_request'", text)
        self.assertIn('git diff --name-status "$BASE_REF...HEAD"', text)
        self.assertIn("gameright doc changelog check --root . --diff", text)
        self.assertIn('--base-ref "$BASE_REF"', text)

    def test_prove_job_carries_the_pr_range_plumbing(self):
        # Issue #283: the umbrella is diff-driven, so its job is
        # the changelog job's shape — pull-request only.
        text = render_workflow(["prove"], "9.9.9")
        self.assertIn("fetch-depth: 0", text)
        self.assertIn("if: github.event_name == 'pull_request'", text)
        self.assertIn("BASE_REF: origin/${{ github.base_ref }}", text)
        self.assertIn(
            'run: |\n          gameright prove prove --root . '
            '--range "$BASE_REF...HEAD"',
            text,
        )

    def test_job_commands_are_the_real_cli_invocations(self):
        text = render_workflow(ALL_SURFACES, "9.9.9")
        for command in (
            "gameright doc roadmap check --root .",
            "gameright doc code-map check --root .",
            "gameright prove contracts",
            "gameright prove file-cap --root .",
            "gameright prove script-cap --root .",
            'gameright prove prove --root . --range "$BASE_REF...HEAD"',
        ):
            self.assertIn(f"run: |\n          {command}", text)
        # deps is wired as no job at all (issue #361): its command
        # appears in the scoping comment, never as a run step.
        self.assertNotIn("run: |\n          gameright prove deps", text)


class StepOrderingTests(unittest.TestCase):
    """The shortest-first pin (issue #259).

    The CI direction: within a job, steps that are not
    order-dependent run shortest first; dependent steps keep
    their order. Every job the generator emits today is a pure
    dependent chain — checkout, setup-python, the pinned install,
    then the job's one work step — so the first test pins the
    chain exactly as emitted, and the second arms the direction
    for the future: every work step must be duration-classified
    in WORK_STEP_CLASSES.
    """

    RANKS = {"checkout": 0, "setup-python": 1, "install": 2, "work": 3}

    def workflows(self) -> dict[str, str]:
        return {
            WORKFLOW_REL: render_workflow(ALL_SURFACES, "9.9.9"),
            AUTORENDER_WORKFLOW_REL: render_autorender_workflow("9.9.9"),
        }

    def test_setup_prefix_is_the_chain_in_order(self):
        for rel, text in self.workflows().items():
            for job, steps in job_steps(text).items():
                kinds = [step_kind(step) for step in steps]
                with self.subTest(workflow=rel, job=job):
                    self.assertEqual(
                        kinds[:3], ["checkout", "setup-python", "install"]
                    )
                    ranks = [self.RANKS[kind] for kind in kinds]
                    self.assertEqual(ranks, sorted(ranks))
                    self.assertIn("work", kinds)

    def test_work_steps_are_classified_and_shortest_first(self):
        for rel, text in self.workflows().items():
            for job, steps in job_steps(text).items():
                classes = []
                for step in steps:
                    if step_kind(step) != "work":
                        continue
                    matched = [
                        seconds
                        for needle, seconds in WORK_STEP_CLASSES.items()
                        if needle in step
                    ]
                    with self.subTest(workflow=rel, job=job, step=step):
                        self.assertEqual(
                            len(matched),
                            1,
                            "work step is not duration-classified: "
                            "classify it in WORK_STEP_CLASSES (issue #259)",
                        )
                    classes += matched
                with self.subTest(workflow=rel, job=job):
                    self.assertEqual(classes, sorted(classes))


class RunScalarTests(unittest.TestCase):
    """The block-scalar pin (issue #272).

    Every emitted run step is a literal block scalar, so the
    command the runner receives is the command the generator
    wrote. DepthDriver's issue
    #906 is the failure this pins against: a plain-scalar run
    step whose text cites an issue is truncated by YAML's
    comment rule at the ` #`. These tests read the generated
    workflows back under the scalar rules (run_values) and check
    every run value against the intended command.
    """

    CITATION_COMMAND = (
        'echo "This change touches no roadmap input '
        "(tools/affected_tests.py GUARD_INPUTS, issue #894); the check "
        'runs in full on manual runs and the roadmap\'s own changes."'
    )

    def workflows(self) -> dict[str, str]:
        return {
            WORKFLOW_REL: render_workflow(ALL_SURFACES, "9.9.9"),
            AUTORENDER_WORKFLOW_REL: render_autorender_workflow("9.9.9"),
        }

    def test_no_run_step_is_a_plain_scalar(self):
        for rel, text in self.workflows().items():
            for line in text.splitlines():
                stripped = line.lstrip(" ")
                if stripped.startswith("run: "):
                    with self.subTest(workflow=rel, line=line):
                        self.assertEqual(stripped, "run: |")

    def test_run_values_round_trip_the_generated_workflows(self):
        install = 'python3 -m pip install "gameright==9.9.9"'
        checks = [
            'git diff --name-status "$BASE_REF...HEAD" > "$RUNNER_TEMP/change.diff"\n'
            'gameright doc changelog check --root . --diff "$RUNNER_TEMP/change.diff" '
            '--base-ref "$BASE_REF"',
            "gameright doc roadmap check --root .",
            "gameright doc code-map check --root .",
            "gameright prove contracts",
            "gameright prove load-graph --root .",
            "gameright prove file-cap --root .",
            "gameright prove script-cap --root .",
            'gameright prove prove --root . --range "$BASE_REF...HEAD"',
        ]
        expected = [value for check in checks for value in (install, check)]
        values = run_values(render_workflow(ALL_SURFACES, "9.9.9"))
        self.assertEqual([v.removesuffix("\n") for v in values], expected)
        values = run_values(render_autorender_workflow("9.9.9"))
        self.assertEqual(
            [v.removesuffix("\n") for v in values],
            [
                install,
                'python3 -m gameright.core.cisetup autorender '
                '--root . --branch "$BRANCH"',
            ],
        )

    def test_issue_citing_step_text_round_trips_byte_complete(self):
        # The #906 shape: a step whose text cites an issue must
        # reach the runner whole.
        lines = [
            "name: GameRight checks",
            "",
            "jobs:",
            *cisetup._plain_job(
                "roadmap",
                "Surface not touched by this change",
                self.CITATION_COMMAND,
                "9.9.9",
            ),
            "",
        ]
        values = run_values("\n".join(lines))
        self.assertEqual(
            [v.removesuffix("\n") for v in values],
            ['python3 -m pip install "gameright==9.9.9"', self.CITATION_COMMAND],
        )

    def test_the_reader_models_the_comment_rule(self):
        # The rig is not vacuous: handed a plain scalar of the
        # pre-#272 shape, it reads the truncated value YAML would
        # read — so the round-trip tests above would catch it.
        text = (
            "      - name: Surface not touched by this change\n"
            f"        run: {self.CITATION_COMMAND}\n"
        )
        self.assertEqual(
            run_values(text),
            ['echo "This change touches no roadmap input '
            "(tools/affected_tests.py GUARD_INPUTS, issue"],
        )
        text = "      - name: Check\n        run: gameright prove deps\n"
        self.assertEqual(run_values(text), ["gameright prove deps"])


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
        # Nine surfaces, eight jobs: deps is reported, not wired —
        # and the report says so (issue #361).
        self.assertEqual(found.fields["jobs"], len(ALL_SURFACES) - 1)
        self.assertEqual(written, render_workflow(ALL_SURFACES, __version__))
        self.assertTrue(any("no job was wired" in line for line in found.lines))

    def test_deps_only_tree_is_a_refusal_that_names_deps(self):
        # Issue #361: a tree whose only surface is its deps.toml
        # gets no workflow, and the refusal says why, in plain words.
        with make_tree({"deps.toml": FULL_TREE_FILES["deps.toml"]}) as root:
            found = build_ci(Path(root))
            self.assertFalse((Path(root) / WORKFLOW_REL).exists())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "no-surfaces")
        self.assertTrue(any("only check surface" in line for line in found.lines))
        self.assertTrue(any("no job was wired" in line for line in found.lines))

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
        # One generated job's command line, run for real against
        # its fixture tree. Skips where the doc toolset is absent.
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
            "    manual: fixture tree — no GitHub board\n"
            "    status: planned\n"
        )
        with make_tree({"design/roadmap.yaml": roadmap}) as root:
            found = build_ci(Path(root))
            self.assertEqual(found.status, "PASS")
            text = (Path(root) / WORKFLOW_REL).read_text(encoding="utf-8")
            self.assertIn("run: |\n          gameright doc roadmap check --root .", text)
            code, lines = run_cli(
                ["doc", "roadmap", "check", "--root", root], self.log_root
            )
        self.assertEqual(code, 0, lines)
        self.assertTrue(lines[-1].startswith("RESULT PASS"), lines)


class AutoRenderRenderTests(unittest.TestCase):
    def test_autorender_yaml_structure_is_sound(self):
        text = render_autorender_workflow("9.9.9")
        self.assertNotIn("\t", text)
        for line in text.splitlines():
            stripped = line.lstrip(" ")
            self.assertEqual((len(line) - len(stripped)) % 2, 0, line)
        for key in ("name: GameRight auto-render", "on:", "permissions:", "jobs:"):
            self.assertIn(key, text)
        self.assertIn("  push:", text)
        self.assertIn('pip install "gameright==9.9.9"', text)
        self.assertIn("generated by `gameright setup ci --auto-render` (gameright 9.9.9)", text.lower())

    def test_autorender_is_the_only_workflow_that_writes(self):
        auto = render_autorender_workflow("9.9.9")
        checks = render_workflow(ALL_SURFACES, "9.9.9")
        self.assertIn("contents: write", auto)
        self.assertNotIn("contents: write", checks)
        self.assertIn("contents: read", checks)

    def test_autorender_triggers_on_the_default_branch_only(self):
        text = render_autorender_workflow("9.9.9")
        # No branch name is baked in at generation time: the job
        # runs only when the pushed ref IS the default branch.
        self.assertIn("github.event.repository.default_branch", text)
        self.assertIn("github.ref_name", text)
        self.assertIn(
            "python3 -m gameright.core.cisetup autorender --root .", text
        )


class AutoRenderBuildTests(unittest.TestCase):
    def test_auto_render_writes_both_files(self):
        with make_tree(FULL_TREE_FILES) as root:
            found = build_ci(Path(root), auto_render=True)
            auto = (Path(root) / AUTORENDER_WORKFLOW_REL).read_text(encoding="utf-8")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["changed"], 2)
        self.assertEqual(auto, render_autorender_workflow(__version__))

    def test_auto_render_needs_a_renderable_surface(self):
        files = {"design/routes.yaml": "code_roots: [scripts]\n"}
        with make_tree(files) as root:
            found = build_ci(Path(root), auto_render=True)
            self.assertFalse((Path(root) / AUTORENDER_WORKFLOW_REL).exists())
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["changed"], 1)
        self.assertTrue(any("no surface with a render" in line for line in found.lines))

    def test_auto_render_pair_refusal_writes_neither(self):
        with make_tree(FULL_TREE_FILES) as root:
            build_ci(Path(root), auto_render=True)
            target = Path(root) / AUTORENDER_WORKFLOW_REL
            target.write_text(target.read_text(encoding="utf-8") + "# a hand edit\n", encoding="utf-8")
            checks_before = (Path(root) / WORKFLOW_REL).read_text(encoding="utf-8")
            found = build_ci(Path(root), auto_render=True)
            auto_after = target.read_text(encoding="utf-8")
            checks_after = (Path(root) / WORKFLOW_REL).read_text(encoding="utf-8")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "autorender-differs")
        self.assertTrue(auto_after.endswith("# a hand edit\n"))
        self.assertEqual(checks_after, checks_before)

    def test_auto_render_force_regenerates_the_pair(self):
        with make_tree(FULL_TREE_FILES) as root:
            build_ci(Path(root), auto_render=True)
            for rel in (WORKFLOW_REL, AUTORENDER_WORKFLOW_REL):
                target = Path(root) / rel
                target.write_text("name: Hand-written\n", encoding="utf-8")
            found = build_ci(Path(root), auto_render=True, force=True)
            auto = (Path(root) / AUTORENDER_WORKFLOW_REL).read_text(encoding="utf-8")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["changed"], 2)
        self.assertEqual(auto, render_autorender_workflow(__version__))

    def test_plain_run_leaves_an_installed_autorender_alone(self):
        with make_tree(FULL_TREE_FILES) as root:
            build_ci(Path(root), auto_render=True)
            target = Path(root) / AUTORENDER_WORKFLOW_REL
            target.write_text("name: Hand-written\n", encoding="utf-8")
            found = build_ci(Path(root))
            kept = target.read_text(encoding="utf-8")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(kept, "name: Hand-written\n")

    def test_check_reads_an_installed_autorender_without_the_flag(self):
        with make_tree(FULL_TREE_FILES) as root:
            build_ci(Path(root), auto_render=True)
            target = Path(root) / AUTORENDER_WORKFLOW_REL
            target.write_text(target.read_text(encoding="utf-8") + "# a hand edit\n", encoding="utf-8")
            found = build_ci(Path(root), check=True)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "autorender-stale")

    def test_check_with_the_flag_reports_a_missing_autorender(self):
        with make_tree(FULL_TREE_FILES) as root:
            build_ci(Path(root))
            found = build_ci(Path(root), check=True, auto_render=True)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "autorender-missing")

    def test_check_passes_with_both_files_fresh(self):
        with make_tree(FULL_TREE_FILES) as root:
            build_ci(Path(root), auto_render=True)
            plain = build_ci(Path(root), check=True)
            flagged = build_ci(Path(root), check=True, auto_render=True)
        self.assertEqual(plain.status, "PASS")
        self.assertEqual(flagged.status, "PASS")


ROADMAP_YAML = (
    "milestones:\n"
    '  M1: "The first milestone"\n'
    "\n"
    "items:\n"
    "  - id: first-piece\n"
    "    title: First piece\n"
    "    milestone: M1\n"
    "    status: planned\n"
)

README_WITH_MARKERS = "# Fixture\n\n<!-- roadmap:begin -->\n<!-- roadmap:end -->\n"


def git(cwd, *args):
    proc = subprocess.run(
        ["git", "-C", str(cwd), *args], capture_output=True, text=True
    )
    if proc.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {proc.stderr}")
    return proc.stdout.strip()


class GitTree:
    """A fixture repo on branch main, pushed to a bare remote."""

    def __init__(self, files):
        self._tmp = tempfile.TemporaryDirectory()
        base = Path(self._tmp.name)
        self.work = base / "work"
        self.remote = base / "remote.git"
        self.work.mkdir()
        git(self.work, "init", "-b", "main")
        for rel, text in files.items():
            path = self.work / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        git(self.work, "add", "-A")
        git(
            self.work,
            "-c", "user.name=Fixture", "-c", "user.email=fixture@localhost",
            "commit", "-m", "Start",
        )
        git(base, "init", "--bare", "-b", "main", str(self.remote))
        git(self.work, "remote", "add", "origin", str(self.remote))
        git(self.work, "push", "origin", "main")

    def close(self):
        self._tmp.cleanup()

    def remote_subject(self):
        return git(self.remote, "log", "-1", "--format=%s", "main")

    def remote_count(self):
        return int(git(self.remote, "rev-list", "--count", "main"))


class AutoRenderRunTests(unittest.TestCase):
    def setUp(self):
        ids = {c.id for c in load_registry().commands()}
        if "doc roadmap" not in ids:
            self.skipTest("doc toolset not installed in this environment")
        self._trees = []
        self.addCleanup(self._close_trees)

    def _close_trees(self):
        for tree in self._trees:
            tree.close()

    def make_git_tree(self, files):
        tree = GitTree(files)
        self._trees.append(tree)
        return tree

    def roadmap_tree(self):
        return self.make_git_tree(
            {"design/roadmap.yaml": ROADMAP_YAML, "README.md": README_WITH_MARKERS}
        )

    def test_stale_tree_is_committed_and_pushed(self):
        tree = self.roadmap_tree()
        self.assertFalse((tree.work / "ROADMAP.md").exists())
        found = auto_render_run(tree.work, branch="main")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["committed"], 1)
        self.assertEqual(tree.remote_subject(), COMMIT_MESSAGE)
        self.assertTrue((tree.work / "ROADMAP.md").is_file())
        self.assertTrue((tree.work / "roadmap-badge.json").is_file())
        self.assertEqual(cisetup._changed_paths(tree.work), [])

    def test_second_run_noops_loop_safety(self):
        # The bot's own push re-triggers the workflow; the re-run
        # must produce no further commit.
        tree = self.roadmap_tree()
        first = auto_render_run(tree.work, branch="main")
        self.assertEqual(first.fields["committed"], 1)
        count = tree.remote_count()
        second = auto_render_run(tree.work)  # branch read off the checkout
        self.assertEqual(second.status, "PASS", second.lines)
        self.assertEqual(second.fields["committed"], 0)
        self.assertEqual(tree.remote_count(), count)

    def test_fresh_tree_noops(self):
        tree = self.roadmap_tree()
        stream = io.StringIO()
        code = cli.main(
            ["doc", "roadmap", "render", "--root", str(tree.work)],
            stream=stream,
            log_root=tree.work,
        )
        self.assertEqual(code, 0, stream.getvalue())
        git(tree.work, "add", "-A")
        git(
            tree.work,
            "-c", "user.name=Fixture", "-c", "user.email=fixture@localhost",
            "commit", "-m", "Render by hand",
        )
        git(tree.work, "push", "origin", "main")
        count = tree.remote_count()
        found = auto_render_run(tree.work, branch="main")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["committed"], 0)
        self.assertEqual(tree.remote_count(), count)

    def test_dirty_tree_is_a_refusal(self):
        tree = self.roadmap_tree()
        head_before = git(tree.work, "rev-parse", "HEAD")
        (tree.work / "README.md").write_text(
            README_WITH_MARKERS + "\nUncommitted scratch.\n", encoding="utf-8"
        )
        found = auto_render_run(tree.work, branch="main")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "tree-dirty")
        self.assertEqual(git(tree.work, "rev-parse", "HEAD"), head_before)
        self.assertEqual(tree.remote_count(), 1)
        self.assertFalse((tree.work / "ROADMAP.md").exists())

    def test_tree_without_a_renderable_surface_fails_plainly(self):
        tree = self.make_git_tree({"deps.toml": FULL_TREE_FILES["deps.toml"]})
        found = auto_render_run(tree.work, branch="main")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "nothing-to-render")

    def test_module_main_dispatches_the_run(self):
        tree = self.roadmap_tree()
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            code = cisetup.main(
                ["autorender", "--root", str(tree.work), "--branch", "main"]
            )
        self.assertEqual(code, 0, stream.getvalue())
        self.assertIn("RESULT PASS", stream.getvalue())
        self.assertEqual(tree.remote_subject(), COMMIT_MESSAGE)


if __name__ == "__main__":
    unittest.main()
