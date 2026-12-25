"""``gameright setup ci`` tests: surface detection, generation, write discipline.

Fixture trees are built per-test in temp dirs. The YAML sanity
check is structural — indentation and job keys — because the
suite is stdlib-only like the package: no PyYAML anywhere. The
auto-render runner's tests use fixture git repos with a local
bare remote, never the network.
"""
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
    WORKFLOW_REL,
    build_ci,
    detect_surfaces,
    discover_default_branch,
    job_surfaces,
    regenerate_workflows,
    render_workflow,
    renderable_surfaces,
)
from gameright.core.ciprove import _FALLBACK_SCRIPT
from gameright.core.registry import load_registry

FULL_TREE_FILES = {
    "CHANGELOG.md": "# Changelog\n\n## 0.1.0 — 2026-01-01\n\n- Start.\n",
    # A valid minimal manifest (issue #907): generation now
    # reads the tree's deps aggregate for the affected-tests
    # job's provisioning, under the deps system's own
    # validation — the stub must be a manifest, not a marker.
    "deps.toml": (
        '[git]\nkind = "program"\nrequired = true\n'
        'find = ["git"]\nneeded_by = "everything"\n'
        'get = "Install git."\n'
    ),
    "design/roadmap.yaml": "milestones: []\n",
    "design/code-map.md": "# Code map\n",
    "design/routes.yaml": (
        "code_roots: [scripts]\n"
        "doors:\n"
        "  overview:\n"
        "    file: design/overview.md\n"
        "    jobs: {}\n"
    ),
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


def run_values(workflow: str) -> list[str]:
    """Every step's `run` value in a generated workflow, in order.

    A small reader for the scalar shapes a workflow can carry —
    not a general YAML parser (the suite is stdlib-only). It
    models the two YAML rules that decide a run step's value: a
    literal block scalar (`run: |`) reads verbatim, and a plain
    scalar reads under the comment rule — the first ` #` starts
    a comment and the value ends there, the silent truncation
    DepthDriver's issue #906 hit.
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


# The resolved-version report step's script (issue #392), as
# the generator emits it after every install: provenance
# replaces the pin, so each job names the version it resolved
# before its check runs.
VERSION_SCRIPT = '''resolved="$(python3 -m pip show gameright | grep '^Version:' | cut -d ' ' -f 2)"
if [ -z "$resolved" ]; then
  echo "The installed gameright version could not be named, so this run proves against nothing it can cite." >&2
  exit 1
fi
echo "gameright $resolved — the latest published release, resolved at run time"
{
  echo "## gameright $resolved"
  echo "This job installed the latest published gameright at run time and proves against $resolved (issue #392: provenance replaces the pin)."
} >> "$GITHUB_STEP_SUMMARY"'''


# The base-ref fetch step's script (issue #337), as the
# generator emits it for the changelog job; the prove job's
# is the same minus the v* tag fetch line.
FETCH_SCRIPT = """base="origin/$BASE_BRANCH"
spec="+refs/heads/$BASE_BRANCH:refs/remotes/origin/$BASE_BRANCH"
git fetch --no-tags --depth=32 origin "$spec"
git fetch --no-tags --depth=1 origin "+refs/tags/v*:refs/tags/v*"
depth=32
prev=""
while true; do
  mb="$(git merge-base "$base" HEAD || true)"
  if [ -n "$mb" ] && [ "$mb" = "$prev" ]; then
    break
  fi
  if [ -z "$mb" ] && [ "$(git rev-parse --is-shallow-repository)" != "true" ]; then
    echo "No merge base between $base and HEAD even with full history." >&2
    exit 1
  fi
  prev="$mb"
  if [ "$(git rev-parse --is-shallow-repository)" = "true" ]; then
    depth=$((depth * 2))
    git fetch --no-tags --deepen=$depth origin "$spec"
    git fetch --no-tags --deepen=$depth origin "+$HEAD_REF:refs/remotes/origin/pr-head"
  fi
done
echo "merge-base $base...HEAD = $prev\""""


def carry_script(job: str, subcommand: str) -> str:
    """The carry probe's script (issue #902), as the generator
    emits it for a published-form prove-subcommand job: the
    pin's own copy — drift between this text and ciworkflow's
    fails the round-trip below."""
    return "\n".join(
        [
            f"if gameright prove {subcommand} --help >/dev/null 2>&1; then",
            '  echo "carried=true" >> "$GITHUB_OUTPUT"',
            f'  echo "The installed build ($(gameright --version)) carries prove {subcommand}: the check runs below."',
            "else",
            '  echo "carried=false" >> "$GITHUB_OUTPUT"',
            f'  echo "::warning::{job} stands down: the installed build ($(gameright --version)) does not carry prove {subcommand} yet (issue #902) — the check does not run on this change."',
            "  {",
            f'    echo "## {job}: standing down"',
            f'    echo "The build this job installed at run time — $(gameright --version), the latest published release, named in the version report above — does not carry \\`prove {subcommand}\\` yet: the command stands in the tree, ahead of the release that carries it, so the check cannot run and does not pretend to. The job activates itself, with no further change, on the first run whose installed release carries the command (issue #902)."',
            '  } >> "$GITHUB_STEP_SUMMARY"',
            "fi",
        ]
    )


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

    def test_registry_surface_needs_the_catalog_and_its_source(self):
        # Issue #732: the registry surface stands only where the
        # committed catalog and its generator stand together —
        # the registry's own source tree. Since issue #1747 the
        # machine-read catalogue (generated/mcp_tools.json) is
        # an unversioned instance and earns nothing either way:
        # the surface stands without it, and it alone (an
        # adopter's tree, a stray generated/ folder) earns
        # nothing.
        markers = {
            "generated/catalog.md": "# Command catalog\n",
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
        for missing in (
            "generated/catalog.md",
            "packages/gameright-core/src/gameright/core/generate/__init__.py",
        ):
            partial = {k: v for k, v in markers.items() if k != missing}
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
            "benchmarks/runner/record.py": "# recorder\n",
            "benchmarks/runner/packrecord.py": "# recorder\n",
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


class RenderTests(unittest.TestCase):
    def test_jobs_match_the_surface_set_exactly(self):
        # deps is a surface with no job (issue #361; the registry
        # surface, issue #732, is the other, and stands outside
        # this fixture set): the job set is the surface set minus it.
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

    def test_registry_renders_the_scoping_comment_not_a_job(self):
        # Issue #732: where a registry job of its own would
        # have stood, the workflow carries the scoping
        # comment; the surfaces are regenerated at commit
        # time and their freshness is the generated-surfaces
        # job's read (issue #1307) — and the deps comment
        # stays deps' own.
        text = render_workflow(["registry"], "9.9.9")
        self.assertEqual(job_names(text), [])
        self.assertIn("# No registry job of its own (issue #732)", text)
        self.assertIn("verify-only read renders every declared surface", text)
        self.assertNotIn("No deps job", text)
        text = render_workflow(["deps", "registry"], "9.9.9")
        self.assertIn("# No deps job, deliberately (issue #361)", text)
        self.assertIn("# No registry job of its own (issue #732)", text)

    def test_showcase_renders_the_scoping_comment_not_a_job(self):
        # Issue #736, carried by issue #1307: where a
        # showcase job of its own would have stood, the
        # workflow carries the scoping comment naming the
        # generated-surfaces job as the freshness read.
        text = render_workflow(["showcase"], "9.9.9")
        self.assertEqual(job_names(text), [])
        self.assertIn("# No showcase job of its own (issue #736)", text)
        self.assertIn("generated-surfaces job's read (issue #1307)", text)

    def test_benchmark_summaries_renders_no_comment_and_no_job(self):
        # Issue #1231: the retired surface leaves no trace in
        # the generated workflow — no job, and not even the
        # scoping comment that once stood where its job would
        # have stood.
        text = render_workflow(["benchmark-summaries"], "9.9.9")
        self.assertEqual(job_names(text), [])
        self.assertNotIn("benchmark-summaries", text)

    def test_load_graph_and_tasks_jobs_run_their_checks(self):
        # The starter's CI promise (#139/#141): the routing and
        # task checks run in CI from lay-down.
        text = render_workflow(["load-graph", "tasks"], "9.9.9")
        self.assertIn("run: |\n          gameright prove load-graph --root .", text)
        self.assertIn("run: |\n          gameright doc task check --root .", text)

    def test_yaml_structure_is_sound(self):
        # Structural sanity in place of a YAML parser: no tabs, even
        # indentation, and the install and triggers promised.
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
        # Issue #392: the install is the latest published
        # gameright, unpinned — the generating version survives
        # only in the header comment that names the generator.
        self.assertIn("pip install gameright", text)
        self.assertNotIn("gameright==", text)
        self.assertIn("generated by `gameright setup ci` (gameright 9.9.9)", text.lower())

    def test_one_trigger_discipline_no_event_guards(self):
        # Issue #1010, superseding issue #334's job-guard form:
        # the trigger alone decides which events draw runs. The
        # push trigger names the tree's default branch (the
        # standing name in a bare render; a discovered name
        # where the caller hands one in), so a push to a PR
        # branch draws no run and a PR head draws exactly one
        # run set — no plain job carries an event guard, so no
        # all-skipped twin can stand. The pull_request trigger
        # names no branch filter: a stacked PR draws the full
        # run set by design, and the header says so in the open.
        # The diff-driven jobs keep their event conditions —
        # they need a PR base ref — as before.
        text = render_workflow(ALL_SURFACES, "9.9.9")
        self.assertIn(
            "on:\n  pull_request:\n  push:\n    branches: [main]\n"
            "  workflow_dispatch:",
            text,
        )
        self.assertIn("Trigger discipline (issue #1010)", text)
        self.assertIn("stacked pull", text)
        guard = (
            "if: github.event_name != 'push' || "
            "github.ref_name == github.event.repository.default_branch"
        )
        self.assertNotIn(guard, text)
        plain_jobs = (
            "roadmap", "code-map", "contracts", "load-graph",
            "file-cap", "script-cap",
        )
        for job in plain_jobs:
            self.assertIn(f"  {job}:\n    runs-on:", text)
        # tasks is a plain job too; ALL_SURFACES carries no tasks
        # surface (the fixture tree has no task folder), so render
        # it on its own to pin its guard-free shape.
        tasks_text = render_workflow(["tasks"], "9.9.9")
        self.assertIn("  tasks:\n    runs-on:", tasks_text)
        for job in ("changelog", "prove"):
            self.assertIn(
                f"  {job}:\n    if: github.event_name == 'pull_request'"
                " || github.event_name == 'workflow_dispatch'",
                text,
            )
        # A discovered default branch is the one the trigger
        # and the header name.
        trunk = render_workflow(
            ["roadmap"], "9.9.9", default_branch="trunk"
        )
        self.assertIn("    branches: [trunk]", trunk)
        self.assertIn("default branch (trunk)", trunk)

    def test_changelog_job_carries_the_pr_diff_plumbing(self):
        text = render_workflow(["changelog"], "9.9.9")
        # Issue #337: no full-history checkout — a shallow one
        # plus the base-ref fetch step, whose deepen loop (not
        # a fixed depth) guarantees the diff's merge base.
        self.assertNotIn("fetch-depth: 0", text)
        self.assertIn("Fetch the base ref for the diff", text)
        self.assertIn('git merge-base "$base" HEAD', text)
        self.assertIn('"+refs/tags/v*:refs/tags/v*"', text)
        self.assertIn(
            "if: github.event_name == 'pull_request'"
            " || github.event_name == 'workflow_dispatch'",
            text,
        )
        self.assertIn('git diff --name-status "$BASE_REF...HEAD"', text)
        self.assertIn("gameright doc changelog check --root . --diff", text)
        self.assertIn('--base-ref "$BASE_REF"', text)

    def test_prove_job_carries_the_pr_range_plumbing(self):
        # Issue #283: the umbrella is diff-driven, so its job
        # is the changelog job's shape — pull-request first.
        # Issue #337: same base-ref fetch, minus the tags.
        # Issue #689: the gate also admits workflow_dispatch
        # (the watcher's re-trigger), and the base falls back
        # to the default branch where no base_ref stands.
        text = render_workflow(["prove"], "9.9.9")
        self.assertNotIn("fetch-depth: 0", text)
        self.assertIn("Fetch the base ref for the diff", text)
        self.assertIn('git merge-base "$base" HEAD', text)
        self.assertNotIn("+refs/tags/", text)
        self.assertIn(
            "if: github.event_name == 'pull_request'"
            " || github.event_name == 'workflow_dispatch'",
            text,
        )
        self.assertIn(
            "BASE_REF: origin/${{ github.base_ref || "
            "github.event.repository.default_branch }}",
            text,
        )
        self.assertIn(
            'run: |\n          gameright prove prove --root . '
            '--range "$BASE_REF...HEAD"',
            text,
        )

    def test_prove_job_carries_the_registry_divergence_fallback(self):
        # Issue #502: the published prove step keeps its verdict
        # on the run but no longer ends the job — it is
        # continue-on-error under a named id, and the fallback
        # step sits only on its failure outcome.
        text = render_workflow(["prove"], "9.9.9")
        self.assertIn("id: published_prove", text)
        self.assertIn("continue-on-error: true", text)
        self.assertIn(
            "Prove with the tree's build (the registry-divergence fallback)",
            text,
        )
        self.assertIn(
            "if: steps.published_prove.outcome == 'failure'", text
        )
        # The fallback's gates, in its own words: a tree with no
        # harness source stands the published verdict down, and
        # a tree build that also fails leaves the verdict FAIL.
        self.assertIn("no harness source (no packages/gameright-*)", text)
        self.assertIn("the published build's verdict stands", text)
        self.assertIn("unproven under both builds", text)
        # The registry states are named, never silent: ahead,
        # diverged, identical — each with its reason.
        self.assertIn("AHEAD OF PUBLISHED", text)
        self.assertIn("DIVERGED FROM PUBLISHED", text)
        self.assertIn("IDENTICAL", text)
        # The tree build installs from a copy of the tree in
        # one resolution (the internal pins resolve locally,
        # never against the index; the copy keeps the install's
        # build artefacts out of the tree the prove judges) and
        # proves the same range.
        self.assertIn(
            '( cd "$src" && "$venv/bin/python" -m pip install '
            './packages/gameright-*/ . )',
            text,
        )
        self.assertIn('cp -r packages "$src/"', text)
        self.assertIn(
            '"$tree_gameright" prove prove --root . --range "$BASE_REF...HEAD"',
            text,
        )
        # No other job carries the fallback: it is the prove
        # job's second judge, not a general shape.
        other = render_workflow(["changelog", "roadmap"], "9.9.9")
        self.assertNotIn("registry-divergence fallback", other)

    def test_prove_fallback_names_the_windows_venv_layout(self):
        # Issue #1092: under the Windows runner form the
        # fallback's venv invocation names the layout a
        # Windows venv actually lays down — Scripts, not
        # bin — stated from the tree's recorded platform,
        # so the second judge can sit on a Windows tree.
        # The Linux form's script stands byte for byte.
        text = render_workflow(["prove"], "9.9.9", platform="windows")
        self.assertIn("windows-latest", text)
        self.assertIn(
            '( cd "$src" && "$venv/Scripts/python" -m pip install '
            './packages/gameright-*/ . )',
            text,
        )
        self.assertIn('"$venv/Scripts/python" -c "$dump"', text)
        self.assertIn('tree_gameright="$venv/Scripts/gameright"', text)
        self.assertNotIn('"$venv/bin/', text)
        linux = render_workflow(["prove"], "9.9.9")
        self.assertIn('"$venv/bin/python"', linux)
        self.assertNotIn('"$venv/Scripts/', linux)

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


class RunScalarTests(unittest.TestCase):
    """The block-scalar pin (issue #272).

    Every emitted run step is a literal block scalar, so the
    command the runner receives is the command the generator
    wrote. DepthDriver's issue #906 is the failure this pins
    against: a plain-scalar run step whose text cites an issue
    is truncated by YAML's comment rule at the ` #`. These
    tests read the generated workflows back under the scalar
    rules (run_values) and check every run value against the
    intended command.
    """

    CITATION_COMMAND = (
        'echo "This change touches no roadmap input '
        "(tools/affected_tests.py GUARD_INPUTS, issue #894); the check "
        'runs in full on manual runs and the roadmap\'s own changes."'
    )

    def workflows(self) -> dict[str, str]:
        return {
            WORKFLOW_REL: render_workflow(ALL_SURFACES, "9.9.9"),
        }

    def test_no_run_step_is_a_plain_scalar(self):
        for rel, text in self.workflows().items():
            for line in text.splitlines():
                stripped = line.lstrip(" ")
                if stripped.startswith("run: "):
                    with self.subTest(workflow=rel, line=line):
                        self.assertEqual(stripped, "run: |")

    def test_run_values_round_trip_the_generated_workflows(self):
        install = "python3 -m pip install gameright"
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
        # Issue #392: every job's install is followed by the
        # resolved-version report (VERSION_SCRIPT) before its
        # work steps. Issue #337: the two diff-driven jobs
        # (changelog first, prove last) carry FETCH_SCRIPT
        # between the report and the check — the changelog
        # job's with the v* tag fetch, the prove job's without.
        # Issue #502: the prove job's check is followed by the
        # registry-divergence fallback's script, round-tripped
        # here against the generator's own constant (ciprove's
        # _FALLBACK_SCRIPT) — the round-trip is the pin; the
        # script's content is pinned by the RenderTests above.
        # Issue #902: a plain job whose command is a prove
        # subcommand carries its carry probe's script between
        # the report and the check.
        fetch_plain = "\n".join(
            line for line in FETCH_SCRIPT.splitlines() if "+refs/tags/" not in line
        )
        probes = {
            "gameright prove contracts": ("contracts", "contracts"),
            "gameright prove load-graph --root .": ("load-graph", "load-graph"),
            "gameright prove file-cap --root .": ("file-cap", "file-cap"),
            "gameright prove script-cap --root .": ("script-cap", "script-cap"),
        }
        expected = (
            [install, VERSION_SCRIPT, FETCH_SCRIPT, checks[0]]
            + [
                value
                for check in checks[1:-1]
                for value in (
                    install,
                    VERSION_SCRIPT,
                    *(
                        [carry_script(*probes[check])]
                        if check in probes
                        else []
                    ),
                    check,
                )
            ]
            + [install, VERSION_SCRIPT, fetch_plain, checks[-1], _FALLBACK_SCRIPT]
        )
        values = run_values(render_workflow(ALL_SURFACES, "9.9.9"))
        self.assertEqual([v.removesuffix("\n") for v in values], expected)

    def test_the_generated_job_runs_the_verify_read(self):
        # Issue #1307: with verify set, the checks workflow
        # carries the generated-surfaces job — the one
        # verify-only read, its step carrying the token the
        # roadmap render reads the board through. Without
        # verify, no such job stands.
        text = render_workflow(ALL_SURFACES, "9.9.9", verify=True)
        self.assertIn("generated", job_names(text))
        self.assertIn("GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}", text)
        plain = render_workflow(ALL_SURFACES, "9.9.9")
        self.assertNotIn("generated", job_names(plain))

    def test_the_generated_job_scopes_the_read_on_pull_requests(self):
        # Issue #1399: on a pull request the generated job
        # hands the read the change set's diff — the read
        # renders only the surfaces the change triggers —
        # and on any other event the unscoped read stands
        # as the backstop. The fetch of the base ref rides
        # the diff-driven jobs' standing step.
        text = render_workflow(ALL_SURFACES, "9.9.9", verify=True)
        values = [v.removesuffix("\n") for v in run_values(text)]
        scoped = [
            v for v in values if "gameright setup verify" in v
        ]
        self.assertEqual(len(scoped), 1, values)
        script = scoped[0]
        self.assertIn(
            'if [ "${{ github.event_name }}" = "pull_request" ]; then',
            script,
        )
        self.assertIn(
            'git diff --name-status "$BASE_REF...HEAD" '
            '> "$RUNNER_TEMP/change.diff"',
            script,
        )
        self.assertIn(
            'gameright setup verify --root . '
            '--diff "$RUNNER_TEMP/change.diff"',
            script,
        )
        self.assertIn("  gameright setup verify --root .\n", script)
        self.assertIn("Fetch the base ref for the diff", text)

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
            ),
            "",
        ]
        values = run_values("\n".join(lines))
        self.assertEqual(
            [v.removesuffix("\n") for v in values],
            [
                "python3 -m pip install gameright",
                VERSION_SCRIPT,
                self.CITATION_COMMAND,
            ],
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
            surfaces, _ = detect_surfaces(Path(root))
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["changed"], 1)
        # Nine check surfaces, eight jobs: deps is reported, not
        # wired — and the report says so (issue #361). The
        # generation also carries the workflows surface its own
        # presence earns and the generated-surfaces job the
        # tree's renderable surfaces earn (issue #1307), neither
        # of which the jobs field counts.
        self.assertEqual(found.fields["jobs"], len(ALL_SURFACES) - 1)
        self.assertEqual(
            written, render_workflow(surfaces, __version__, verify=True)
        )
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

    def test_first_recording_rewrites_the_generators_own_form(self):
        # Issue #946: a tree's CI generated while no platform
        # stood recorded is this generator's own form under the
        # unrecorded stated form. The run that records the
        # platform for the first time rewrites it under the
        # recorded stated form and names the re-stated form;
        # without the first-recording fact the same standing
        # file refuses as differing, as any differing file does.
        from datetime import date

        from gameright.core import platformfact

        with make_tree(FULL_TREE_FILES) as root:
            build_ci(Path(root))
            notes = Path(root) / "SETUP_NOTES.md"
            notes.write_text(
                "# Setup notes\n\n"
                + platformfact.render_block("windows", date.today().isoformat()),
                encoding="utf-8",
            )
            refused = build_ci(Path(root))
            self.assertEqual(refused.status, "FAIL")
            self.assertEqual(refused.fields["error"], "workflow-differs")
            found = build_ci(Path(root), first_recording=True)
            written = (Path(root) / WORKFLOW_REL).read_text(encoding="utf-8")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn("windows-latest", written)
        self.assertTrue(
            any("re-stated" in line for line in found.lines), found.lines
        )

    def test_force_overwrites_and_says_so(self):
        files = {**FULL_TREE_FILES, WORKFLOW_REL: "name: Hand-written\n"}
        with make_tree(files) as root:
            found = build_ci(Path(root), force=True)
            written = (Path(root) / WORKFLOW_REL).read_text(encoding="utf-8")
            surfaces, _ = detect_surfaces(Path(root))
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["changed"], 1)
        self.assertEqual(
            written, render_workflow(surfaces, __version__, verify=True)
        )
        self.assertTrue(any("--force" in line for line in found.lines))

    def test_check_passes_on_a_fresh_generation(self):
        with make_tree(FULL_TREE_FILES) as root:
            build_ci(Path(root))
            found = build_ci(Path(root), check=True)
        self.assertEqual(found.status, "PASS")

    def test_check_names_a_standing_autorender_file_as_the_leftover(self):
        # Issue #1308: the autorender workflow's authoring
        # role is retired — no generation produces the file,
        # and a standing copy is read by the check as the
        # retirement's leftover, never as drift against a
        # fresh generation.
        files = {
            **FULL_TREE_FILES,
            AUTORENDER_WORKFLOW_REL: "# the retired workflow\n",
        }
        with make_tree(files) as root:
            build_ci(Path(root))
            found = build_ci(Path(root), check=True)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "autorender-retired")
        report = "\n".join(found.lines)
        self.assertIn("authoring role is retired", report)
        self.assertIn("Delete the file", report)

    def test_check_passes_with_no_autorender_file(self):
        # The retirement's standing form: a tree that never
        # carried the file, or deleted it, checks clean.
        with make_tree(FULL_TREE_FILES) as root:
            build_ci(Path(root))
            found = build_ci(Path(root), check=True)
        self.assertEqual(found.status, "PASS", found.lines)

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


class WorkflowsSurfaceTests(unittest.TestCase):
    def test_the_checks_workflow_file_alone_detects_the_surface(self):
        # Issue #738, re-keyed by issue #1308: the workflows
        # surface stands on the generated checks workflow's
        # presence alone — the tree's standing CI setup is
        # the detection, the reading the drift check gives
        # the file. (The surface was earned by the
        # auto-render workflow's presence while that
        # workflow stood; its authoring role is retired.)
        files = {WORKFLOW_REL: "# the generated checks\n"}
        with make_tree(files) as root:
            surfaces, problems = detect_surfaces(Path(root))
        self.assertEqual(problems, [])
        self.assertIn("workflows", surfaces)

    def test_no_workflow_file_no_workflows_surface(self):
        with make_tree(FULL_TREE_FILES) as root:
            surfaces, _ = detect_surfaces(Path(root))
        self.assertNotIn("workflows", surfaces)

    def test_workflows_is_renderable_but_earns_no_job(self):
        self.assertIn("workflows", renderable_surfaces(["workflows", "deps"]))
        with_workflows = render_workflow(ALL_SURFACES + ["workflows"], "9.9.9")
        self.assertEqual(
            job_names(with_workflows),
            job_names(render_workflow(ALL_SURFACES, "9.9.9")),
        )

    def test_the_scoping_comment_renders_where_the_job_would_stand(self):
        text = render_workflow(ALL_SURFACES + ["workflows"], "9.9.9")
        self.assertIn("No workflows job of its own (issue #738)", text)
        self.assertLess(text.index("prove:"), text.index("No workflows job"))
        self.assertTrue(
            text.rstrip().endswith("the drift read for the checks workflow itself.")
        )

    def test_the_generation_is_self_consistent_from_birth(self):
        # A `setup ci` generation writes the checks workflow
        # carrying the workflows surface its own presence
        # states, so the drift check passes on it from its
        # first commit — the generator's own output owes no
        # settle commit.
        with make_tree(FULL_TREE_FILES) as root:
            found = build_ci(Path(root))
            self.assertEqual(found.status, "PASS", found.lines)
            self.assertIn("workflows", found.fields["surfaces"].split(","))
            checked = build_ci(Path(root), check=True)
        self.assertEqual(checked.status, "PASS", checked.lines)

    def test_regeneration_settles_a_stale_workflow(self):
        # The regeneration: a check-set change's PR carries
        # the generator's inputs; the workflow left behind
        # is regenerated from the tree's surfaces and
        # verified clean, and a second regeneration changes
        # nothing — the property the landed-tree check
        # reads. The tree carries a renderable surface (the
        # roadmap), so the regenerated workflow carries the
        # generated-surfaces job (verify=True).
        with make_tree(FULL_TREE_FILES) as root:
            build_ci(Path(root))
            checks = Path(root) / WORKFLOW_REL
            checks.write_text("name: Stale\n", encoding="utf-8")
            found = regenerate_workflows(Path(root))
            self.assertEqual(found.status, "PASS", found.lines)
            self.assertEqual(found.fields["changed"], 1)
            self.assertEqual(
                checks.read_text(encoding="utf-8"),
                render_workflow(
                    detect_surfaces(Path(root))[0], __version__, verify=True
                ),
            )
            again = regenerate_workflows(Path(root))
            self.assertEqual(again.status, "PASS", again.lines)
            self.assertEqual(again.fields["changed"], 0)

    def test_floor_check_surface_detected_from_a_declared_floor(self):
        # Issue #843: a pyproject whose requires-python
        # names a >= floor earns the surface; a tree
        # declaring no floor does not.
        files = dict(FULL_TREE_FILES)
        files["pyproject.toml"] = (
            '[project]\nname = "x"\nrequires-python = ">=3.11"\n'
        )
        with make_tree(files) as root:
            surfaces, problems = detect_surfaces(Path(root))
            self.assertEqual(problems, [])
            self.assertIn("floor-check", surfaces)
        with make_tree(FULL_TREE_FILES) as root:
            surfaces, _ = detect_surfaces(Path(root))
            self.assertNotIn("floor-check", surfaces)

    def test_floor_check_surface_detected_from_a_project_godot(self):
        files = dict(FULL_TREE_FILES)
        files["project.godot"] = 'config/features=PackedStringArray("4.2")\n'
        with make_tree(files) as root:
            surfaces, _ = detect_surfaces(Path(root))
            self.assertIn("floor-check", surfaces)

    def test_floor_check_job_is_wired(self):
        files = dict(FULL_TREE_FILES)
        files["pyproject.toml"] = (
            '[project]\nname = "x"\nrequires-python = ">=3.11"\n'
        )
        with make_tree(files) as root:
            surfaces, _ = detect_surfaces(Path(root))
            text = render_workflow(surfaces, __version__)
            self.assertIn("floor-check", job_names(text))
            self.assertIn("gameright prove floor-check", text)

    def test_pr_sweep_surface_detected_from_its_settings_file(self):
        # Issue #838: the sweep's settings file is the
        # tree's opt-in — its presence earns the surface,
        # and nothing else does.
        files = dict(FULL_TREE_FILES)
        files[cisetup.SWEEP_CONFIG_REL] = "label: ci-suppressed\n"
        with make_tree(files) as root:
            surfaces, problems = detect_surfaces(Path(root))
            self.assertEqual(problems, [])
            self.assertIn("pr-sweep", surfaces)
        with make_tree(FULL_TREE_FILES) as root:
            surfaces, _ = detect_surfaces(Path(root))
            self.assertNotIn("pr-sweep", surfaces)

    def test_pr_sweep_earns_no_job_in_the_checks_workflow(self):
        # The sweep is a scheduled actor, not a check: the
        # checks workflow carries the named comment where
        # its job would have stood, and no sweep job.
        files = dict(FULL_TREE_FILES)
        files[cisetup.SWEEP_CONFIG_REL] = "label: ci-suppressed\n"
        with make_tree(files) as root:
            surfaces, _ = detect_surfaces(Path(root))
            text = render_workflow(surfaces, __version__)
            self.assertIn("No pr-sweep job, deliberately", text)
            self.assertNotIn("pr-sweep:", job_names(text))

    def test_pr_sweep_workflow_is_generated_and_drift_read(self):
        files = dict(FULL_TREE_FILES)
        files[cisetup.SWEEP_CONFIG_REL] = "label: ci-suppressed\n"
        with make_tree(files) as root:
            found = build_ci(Path(root))
            self.assertEqual(found.status, "PASS", found.lines)
            sweep_file = Path(root) / cisetup.SWEEP_WORKFLOW_REL
            self.assertTrue(sweep_file.is_file())
            text = sweep_file.read_text(encoding="utf-8")
            self.assertEqual(
                text, cisetup.render_sweep_workflow(__version__)
            )
            self.assertIn('cron: "15 * * * *"', text)
            self.assertIn("gameright status pr-sweep", text)
            checked = build_ci(Path(root), check=True)
            self.assertEqual(checked.status, "PASS", checked.lines)
            sweep_file.write_text("name: Stale\n", encoding="utf-8")
            drifted = build_ci(Path(root), check=True)
            self.assertEqual(drifted.status, "FAIL")
            self.assertEqual(drifted.fields["error"], "sweep-stale")

    def test_pr_sweep_workflow_regenerates_at_landing(self):
        files = dict(FULL_TREE_FILES)
        files[cisetup.SWEEP_CONFIG_REL] = "label: ci-suppressed\n"
        with make_tree(files) as root:
            build_ci(Path(root))
            sweep_file = Path(root) / cisetup.SWEEP_WORKFLOW_REL
            sweep_file.write_text("name: Stale\n", encoding="utf-8")
            found = regenerate_workflows(Path(root))
            self.assertEqual(found.status, "PASS", found.lines)
            self.assertEqual(
                sweep_file.read_text(encoding="utf-8"),
                cisetup.render_sweep_workflow(__version__),
            )

    def test_regeneration_creates_no_autorender_file(self):
        # Issue #1308: the auto-render workflow's authoring
        # role is retired — no generation produces the file,
        # the regeneration included.
        with make_tree(FULL_TREE_FILES) as root:
            build_ci(Path(root))
            checks = Path(root) / WORKFLOW_REL
            checks.write_text("name: Stale\n", encoding="utf-8")
            found = regenerate_workflows(Path(root))
            self.assertEqual(found.status, "PASS", found.lines)
            self.assertFalse((Path(root) / AUTORENDER_WORKFLOW_REL).exists())


class DefaultBranchDiscoveryTests(unittest.TestCase):
    """Issue #1010: the default branch the generated push
    triggers name is discovered, never presumed — the
    remote's own pointer first, then the standing
    origin/main ref, then the checkout's own branch, and
    the standing name where nothing stands to read."""

    def _git(self, root: Path, *args: str) -> str:
        proc = subprocess.run(
            ["git", "-C", str(root), *args],
            check=True, capture_output=True, text=True,
        )
        return proc.stdout.strip()

    def _repo(self, branch: str) -> tempfile.TemporaryDirectory:
        tmp = tempfile.TemporaryDirectory()
        self._git(Path(tmp.name), "init", "-b", branch)
        return tmp

    def test_the_remote_pointer_wins(self):
        with self._repo("trunk") as root:
            self._git(
                Path(root), "symbolic-ref",
                "refs/remotes/origin/HEAD", "refs/remotes/origin/trunk",
            )
            self.assertEqual(discover_default_branch(Path(root)), "trunk")

    def test_origin_main_stands_next(self):
        with self._repo("trunk") as root:
            self._git(
                Path(root), "-c", "user.name=t", "-c", "user.email=t@t",
                "commit", "--allow-empty", "-m", "one",
            )
            sha = self._git(Path(root), "rev-parse", "HEAD")
            self._git(
                Path(root), "update-ref", "refs/remotes/origin/main", sha
            )
            self.assertEqual(discover_default_branch(Path(root)), "main")

    def test_the_checkout_branch_stands_next(self):
        with self._repo("dev") as root:
            self.assertEqual(discover_default_branch(Path(root)), "dev")

    def test_no_repo_reads_the_standing_name(self):
        with tempfile.TemporaryDirectory() as root:
            self.assertEqual(discover_default_branch(Path(root)), "main")


if __name__ == "__main__":
    unittest.main()
