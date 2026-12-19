"""The coupled-tree form (issue #806): detection and generation.

A coupled consumer's standing workflow carried shapes the
published generation did not emit — the coupling installs,
the guard-gated jobs — so a regeneration at landing would
have reverted them silently. These tests pin the form's
two halves: the declarations are read from the tree's own
committed files (and a broken one refuses in plain words),
and the generation carries the form the declarations name.
"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import __version__
from gameright.core.ciform import (
    CoupledForm,
    HomeForm,
    detect_ci_form,
    guard_name,
)
from gameright.core.cisetup import (
    WORKFLOW_REL,
    build_ci,
    job_surfaces,
    regenerate_workflows,
    render_workflow,
)
from gameright.core.commitrender import verify_generated
from gameright.core.ciworkflow import (
    SURFACE_TOOLSETS,
    gated_surfaces,
    surface_command,
    unwired_surfaces,
)
from test_cisetup import ALL_SURFACES, FULL_TREE_FILES, job_names, make_tree, run_values

COUPLING_TOML = (
    "[[partner]]\n"
    'name = "gameright"\n'
    'url = "https://github.com/ViraXVespa/GameRight.git"\n'
    'dir = "GameRight"\n'
    'branch = "main"\n'
    'packages = ["packages/gameright-core", "packages/gameright-doc", '
    '"packages/gameright-prove"]\n'
    'venv = "~/.venvs/gameright"\n'
)

# WhatDwellsBelow's consumption shape (issue #849): the
# dists it consumes are the meta package at the partner's
# root — declared as "." — and the partner's package trees.
ROOT_FIRST_COUPLING_TOML = (
    "[[partner]]\n"
    'name = "gameright"\n'
    'url = "https://github.com/ViraXVespa/GameRight.git"\n'
    'dir = "GameRight"\n'
    'branch = "main"\n'
    'packages = [".", "packages/gameright-core", '
    '"packages/gameright-doc", "packages/gameright-prove"]\n'
    'venv = "~/.venvs/gameright"\n'
)

ROOT_FIRST_FORM = CoupledForm(
    repository="ViraXVespa/GameRight",
    branch="main",
    checkout_path=".coupling/GameRight",
    version_dist="gameright",
    python="3.12",
    packages=frozenset(
        {"gameright", "gameright-core", "gameright-doc", "gameright-prove"}
    ),
    partner_name="gameright",
)

GUARD_TOOL = (
    'GUARD_INPUTS = {\n'
    '    "roadmap": ("design/roadmap.yaml",),\n'
    '    "code_map": ("design/code-map.md",),\n'
    '    "file_cap": ("scripts/",),\n'
    "}\n"
)

COUPLED_FILES = {
    **FULL_TREE_FILES,
    "coupling.toml": COUPLING_TOML,
    "tools/coupling.py": "# the tree's coupling tool\n",
    "tools/affected_tests.py": GUARD_TOOL,
}

ROOT_FIRST_FILES = {
    **FULL_TREE_FILES,
    "coupling.toml": ROOT_FIRST_COUPLING_TOML,
    "tools/coupling.py": "# the tree's coupling tool\n",
    "tools/affected_tests.py": GUARD_TOOL,
}

FORM = CoupledForm(
    repository="ViraXVespa/GameRight",
    branch="main",
    checkout_path=".coupling/GameRight",
    version_dist="gameright-core",
    python="3.12",
    packages=frozenset({"gameright-core", "gameright-doc", "gameright-prove"}),
    partner_name="gameright",
)
GUARDS = frozenset({"roadmap", "code_map", "file_cap"})


def job_block(workflow: str, job: str) -> str:
    """One job's text in a generated workflow."""
    lines = workflow.splitlines()
    start = lines.index(f"  {job}:")
    block = []
    for line in lines[start:]:
        if block and line.startswith("  ") and not line.startswith("   "):
            break
        block.append(line)
    return "\n".join(block)


class DetectionTests(unittest.TestCase):
    def test_coupled_consumer_reads_from_its_declaration(self):
        with make_tree(COUPLED_FILES) as root:
            form, guards, problems = detect_ci_form(Path(root))
        self.assertEqual(problems, [])
        self.assertEqual(form, FORM)
        self.assertEqual(guards, GUARDS)

    def test_root_package_names_the_partner_itself(self):
        # Issue #849: a declaration whose first package is
        # the partner's root (".") states the partner's
        # own distribution — the one its root install
        # carries — never the path's ".".
        with make_tree(ROOT_FIRST_FILES) as root:
            form, _guards, problems = detect_ci_form(Path(root))
        self.assertEqual(problems, [])
        self.assertEqual(form, ROOT_FIRST_FORM)
        self.assertNotIn(".", form.packages)

    def test_root_package_without_a_partner_name_refuses(self):
        files = {
            **ROOT_FIRST_FILES,
            "coupling.toml": ROOT_FIRST_COUPLING_TOML.replace(
                'name = "gameright"\n', ""
            ),
        }
        with make_tree(files) as root:
            form, _guards, problems = detect_ci_form(Path(root))
        self.assertIsNone(form)
        self.assertEqual(len(problems), 1)
        self.assertIn("root package", problems[0])

    def test_consuming_partner_without_a_name_refuses(self):
        # Issue #1004: the install step binds its checkout
        # path to the partner by name, so a consuming partner
        # that declares no name leaves the generated pass
        # speaking about whatever tree the path happens to
        # hold — the form refuses instead of emitting it.
        files = {
            **COUPLED_FILES,
            "coupling.toml": COUPLING_TOML.replace(
                'name = "gameright"\n', ""
            ),
        }
        with make_tree(files) as root:
            form, _guards, problems = detect_ci_form(Path(root))
        self.assertIsNone(form)
        self.assertEqual(len(problems), 1)
        self.assertIn("no name", problems[0])

    def test_ci_python_comes_from_the_declaration(self):
        files = {**COUPLED_FILES, "coupling.toml": COUPLING_TOML + '\n[ci]\npython = "3.13"\n'}
        with make_tree(files) as root:
            form, _guards, problems = detect_ci_form(Path(root))
        self.assertEqual(problems, [])
        self.assertEqual(form.python, "3.13")

    def test_harness_source_earns_the_home_form(self):
        # Issue #902: a tree carrying the harness source is
        # the harness's own tree — its form is the home form,
        # read from the tree itself; no declaration is needed
        # and none is consulted for it.
        files = {
            **FULL_TREE_FILES,
            "packages/gameright-core/pyproject.toml": "[project]\n",
        }
        with make_tree(files) as root:
            form, guards, problems = detect_ci_form(Path(root))
        self.assertEqual(problems, [])
        self.assertEqual(form, HomeForm())
        self.assertEqual(guards, frozenset())

    def test_the_home_form_stands_ahead_of_a_coupling_declaration(self):
        # A tree carrying the harness source is the partner
        # every coupling names, never a consumer of itself:
        # even a consuming declaration does not make it a
        # coupled consumer. The declaration's guards still
        # read — the forms are independent on that axis.
        files = {
            **COUPLED_FILES,
            "packages/gameright-core/pyproject.toml": "[project]\n",
        }
        with make_tree(files) as root:
            form, guards, problems = detect_ci_form(Path(root))
        self.assertEqual(problems, [])
        self.assertEqual(form, HomeForm())
        self.assertEqual(guards, GUARDS)

    def test_advancement_only_partners_declare_no_form(self):
        # GameRight's own coupling shape: partners it consumes
        # no code from earn no coupled form. This fixture
        # carries no harness source, so no home form stands
        # either (issue #902), and its generation stands in
        # the published form as it always has.
        files = {
            **FULL_TREE_FILES,
            "coupling.toml": (
                "[[partner]]\n"
                'name = "depthdriver"\n'
                'url = "https://github.com/ViraXVespa/DepthDriver.git"\n'
                'dir = "DepthDriver"\n'
                'branch = "main"\n'
            ),
        }
        with make_tree(files) as root:
            form, guards, problems = detect_ci_form(Path(root))
        self.assertEqual(problems, [])
        self.assertIsNone(form)
        self.assertEqual(guards, frozenset())

    def test_no_declarations_no_form(self):
        with make_tree(FULL_TREE_FILES) as root:
            form, guards, problems = detect_ci_form(Path(root))
        self.assertEqual((form, guards, problems), (None, frozenset(), []))

    def test_ssh_url_names_the_same_repository(self):
        files = {
            **COUPLED_FILES,
            "coupling.toml": COUPLING_TOML.replace(
                "https://github.com/ViraXVespa/GameRight.git",
                "git@github.com:ViraXVespa/GameRight.git",
            ),
        }
        with make_tree(files) as root:
            form, _guards, problems = detect_ci_form(Path(root))
        self.assertEqual(problems, [])
        self.assertEqual(form.repository, "ViraXVespa/GameRight")

    def test_consuming_partner_without_the_coupling_tool_refuses(self):
        files = {k: v for k, v in COUPLED_FILES.items() if k != "tools/coupling.py"}
        with make_tree(files) as root:
            form, _guards, problems = detect_ci_form(Path(root))
        self.assertIsNone(form)
        self.assertEqual(len(problems), 1)
        self.assertIn("tools/coupling.py", problems[0])

    def test_unreadable_coupling_declaration_refuses(self):
        files = {**COUPLED_FILES, "coupling.toml": "[[partner]\nname = "}
        with make_tree(files) as root:
            form, _guards, problems = detect_ci_form(Path(root))
        self.assertIsNone(form)
        self.assertEqual(len(problems), 1)
        self.assertIn("coupling.toml", problems[0])

    def test_misshapen_ci_python_refuses(self):
        files = {
            **COUPLED_FILES,
            "coupling.toml": COUPLING_TOML + '\n[ci]\npython = "3"\n',
        }
        with make_tree(files) as root:
            form, _guards, problems = detect_ci_form(Path(root))
        self.assertIsNone(form)
        self.assertEqual(len(problems), 1)
        self.assertIn("python", problems[0])

    def test_guard_tool_without_a_registry_refuses(self):
        files = {**COUPLED_FILES, "tools/affected_tests.py": "# no registry\n"}
        with make_tree(files) as root:
            _form, guards, problems = detect_ci_form(Path(root))
        self.assertEqual(guards, frozenset())
        self.assertEqual(len(problems), 1)
        self.assertIn("GUARD_INPUTS", problems[0])

    def test_guard_name_spelling(self):
        self.assertEqual(guard_name("code-map"), "code_map")
        self.assertEqual(guard_name("roadmap"), "roadmap")


class CoupledRenderTests(unittest.TestCase):
    def render(self, surfaces=ALL_SURFACES, form=FORM, guards=GUARDS):
        return render_workflow(surfaces, "9.9.9", form, guards)

    def test_every_job_installs_from_the_coupled_tree(self):
        text = self.render()
        self.assertNotIn("pip install gameright", text)
        self.assertNotIn("actions/cache@", text)
        for job in job_names(text):
            if job == "deps":
                continue
            block = job_block(text, job)
            with self.subTest(job=job):
                self.assertIn("repository: ViraXVespa/GameRight", block)
                self.assertIn("path: .coupling/GameRight", block)
                self.assertIn(
                    "python3 tools/coupling.py setup "
                    "--partner-path .coupling/GameRight "
                    "--partner gameright "
                    "--current --no-config",
                    block,
                )
                self.assertIn("pip show gameright-core", block)

    def test_root_first_declaration_reports_the_partners_version(self):
        # Issue #849: the version report in a root-first
        # coupled tree names the partner's own distribution.
        # A report standing on "." names a distribution no
        # install carries, so every job fails at the report
        # step in a tree whose root is not that dist's
        # project (WhatDwellsBelow's Godot tree).
        text = self.render(form=ROOT_FIRST_FORM)
        self.assertNotIn("pip show .", text)
        for job in job_names(text):
            if job == "deps":
                continue
            with self.subTest(job=job):
                self.assertIn(
                    "pip show gameright |", job_block(text, job)
                )

    def test_the_declared_python_stands_in_every_job(self):
        form = CoupledForm(**{**FORM.__dict__, "python": "3.13"})
        text = self.render(form=form)
        self.assertIn('python-version: "3.13"', text)
        self.assertNotIn('python-version: "3.12"', text)

    def test_diff_jobs_take_the_coupled_shape(self):
        text = self.render()
        for job in ("changelog", "prove"):
            block = job_block(text, job)
            with self.subTest(job=job):
                self.assertIn("fetch-depth: 0", block)
                self.assertIn(
                    "if: github.event_name == 'pull_request'", block
                )
                self.assertNotIn("Fetch the base ref", block)
                self.assertIn("BASE_REF: origin/${{ github.base_ref }}", block)
        # The fallback's premise is a published judge; the
        # coupled form keeps no published-copy route.
        self.assertNotIn("published_prove", text)
        self.assertNotIn("prove-tree-venv", text)

    def test_the_form_is_stated_in_the_header(self):
        text = self.render()
        self.assertIn("This tree is a coupled consumer (coupling.toml)", text)
        self.assertIn("This tree declares its guards", text)


class GatedRenderTests(unittest.TestCase):
    def render(self, form=FORM, guards=GUARDS):
        return render_workflow(ALL_SURFACES, "9.9.9", form, guards)

    def test_gated_jobs_carry_the_gate_and_the_skip_verdict(self):
        text = self.render()
        for job, guard in (
            ("roadmap", "roadmap"),
            ("code-map", "code_map"),
            ("file-cap", "file_cap"),
        ):
            block = job_block(text, job)
            with self.subTest(job=job):
                self.assertIn("fetch-depth: 2", block)
                self.assertIn("- id: gate", block)
                self.assertIn(f"--guard {guard}", block)
                self.assertIn(
                    "if: steps.gate.outputs.run == 'false'", block
                )
                self.assertIn(f"{job} — SKIPPED (not run)", block)
                self.assertIn('"completed", conclusion: "skipped"', block)
                self.assertIn("checks: write", block)
                # Every step after the gate carries its condition.
                gated_steps = block.split("- id: gate", 1)[1]
                self.assertIn(
                    "if: steps.gate.outputs.run == 'true'", gated_steps
                )

    def test_board_read_job_carries_issues_read_and_the_token(self):
        block = job_block(self.render(), "roadmap")
        self.assertIn("issues: read", block)
        self.assertIn("GH_TOKEN: ${{ github.token }}", block)
        code_map = job_block(self.render(), "code-map")
        self.assertNotIn("issues: read", code_map)

    def test_ungated_surfaces_stay_plain(self):
        text = self.render()
        for job in ("contracts", "load-graph"):
            block = job_block(text, job)
            with self.subTest(job=job):
                self.assertNotIn("- id: gate", block)
                self.assertNotIn("checks: write", block)
        # script-cap has no job block in this form at all:
        # the declaration consumes no gameright-godot, so the
        # surface is unwired (issue #826, pinned in
        # ToolsetEarningTests below).
        # The diff-driven jobs are never gated either.
        for job in ("changelog", "prove"):
            self.assertNotIn("- id: gate", job_block(text, job))

    def test_concurrency_stands_only_with_a_gate(self):
        self.assertIn("concurrency:", self.render())
        ungated = render_workflow(ALL_SURFACES, "9.9.9", FORM, frozenset())
        self.assertNotIn("concurrency:", ungated)
        self.assertNotIn("- id: gate", ungated)

    def test_gated_shape_stands_without_the_coupling(self):
        # A tree may declare its guards and no coupling: the
        # gate stands, and the gated steps install the
        # published form under the gate's condition.
        text = render_workflow(ALL_SURFACES, "9.9.9", None, GUARDS)
        block = job_block(text, "roadmap")
        self.assertIn("- id: gate", block)
        self.assertIn("pip install gameright", block)
        self.assertIn("actions/cache@", block)
        self.assertIn(
            "- name: Install gameright (latest)\n"
            "        if: steps.gate.outputs.run == 'true'",
            block,
        )

    def test_skip_script_round_trips_byte_complete(self):
        # Every run value in the gated render is a literal
        # block scalar's content, whole — the #272 discipline
        # the plain form's suite pins, over the form whose
        # scripts cite the guard registry.
        values = run_values(self.render())
        skips = [v for v in values if "SKIPPED (not run)" in v]
        self.assertEqual(len(skips), 3)
        for value in skips:
            self.assertIn('conclusion: "skipped"', value)
            self.assertIn("could not be posted", value)


class BuildFormTests(unittest.TestCase):
    def test_build_writes_the_coupled_gated_render(self):
        with make_tree(COUPLED_FILES) as root:
            found = build_ci(Path(root))
            written = (Path(root) / WORKFLOW_REL).read_text(encoding="utf-8")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["form"], "coupled")
        self.assertEqual(found.fields["gated"], "roadmap,code-map,file-cap")
        self.assertEqual(
            written,
            render_workflow(
                ALL_SURFACES + ["workflows"], __version__, FORM, GUARDS,
                verify=True,
            ),
        )
        report = "\n".join(found.lines)
        self.assertIn("coupled form:", report)
        self.assertIn("guard gate:", report)

    def test_check_reads_the_written_form_as_no_drift(self):
        with make_tree(COUPLED_FILES) as root:
            self.assertEqual(build_ci(Path(root)).status, "PASS")
            checked = build_ci(Path(root), check=True)
        self.assertEqual(checked.status, "PASS")

    def test_published_render_standing_in_a_coupled_tree_is_drift(self):
        with make_tree(COUPLED_FILES) as root:
            standing = render_workflow(ALL_SURFACES, __version__)
            target = Path(root) / WORKFLOW_REL
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(standing, encoding="utf-8")
            checked = build_ci(Path(root), check=True)
        self.assertEqual(checked.status, "FAIL")
        self.assertEqual(checked.fields["error"], "workflow-stale")

    def test_broken_declaration_blocks_the_build(self):
        files = {k: v for k, v in COUPLED_FILES.items() if k != "tools/coupling.py"}
        with make_tree(files) as root:
            found = build_ci(Path(root))
            self.assertFalse((Path(root) / WORKFLOW_REL).exists())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "surfaces-unreadable")

    def test_regeneration_keeps_the_root_first_form(self):
        # Issue #849: the drift surfaces judge the root-first
        # render clean — a regeneration of the tree that
        # declares "." first stands byte-for-byte.
        with make_tree(ROOT_FIRST_FILES) as root:
            self.assertEqual(build_ci(Path(root)).status, "PASS")
            found = regenerate_workflows(Path(root))
            written = (Path(root) / WORKFLOW_REL).read_text(
                encoding="utf-8"
            )
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["changed"], 0)
        self.assertEqual(found.fields["form"], "coupled")
        self.assertIn("pip show gameright |", written)
        self.assertNotIn("pip show .", written)

    def test_regeneration_keeps_the_form(self):
        with make_tree(COUPLED_FILES) as root:
            self.assertEqual(build_ci(Path(root)).status, "PASS")
            found = regenerate_workflows(Path(root))
            written = (Path(root) / WORKFLOW_REL).read_text(encoding="utf-8")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["changed"], 0)
        self.assertEqual(found.fields["form"], "coupled")
        self.assertEqual(
            written,
            render_workflow(
                ALL_SURFACES + ["workflows"], __version__, FORM, GUARDS,
                verify=True,
            ),
        )
        self.assertIn("Install gameright (coupled tree)", written)
        self.assertNotIn("pip install gameright", written)


ALL_TOOLSETS = frozenset(
    {"gameright-core", "gameright-doc", "gameright-prove", "gameright-godot"}
)


def form_with(packages) -> CoupledForm:
    """A coupled form consuming exactly ``packages``."""
    return CoupledForm(
        repository="ViraXVespa/GameRight",
        branch="main",
        checkout_path=".coupling/GameRight",
        version_dist="gameright-core",
        python="3.12",
        packages=frozenset(packages),
        partner_name="gameright",
    )


# DepthDriver's consumption shape (DD #2199): the six generic
# toolsets, gameright-godot not among them — the declaration
# whose generated script-cap job stood red from its first run.
def _git(cwd, *args):
    proc = subprocess.run(
        ["git", "-C", str(cwd), *args], capture_output=True, text=True
    )
    if proc.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {proc.stderr}")
    return proc.stdout.strip()


class GitTree:
    """A fixture repo on branch main, pushed to a bare remote.

    Moved here from the retired auto-render run's tests
    (issue #1308): the verify read's coupled-skip test is
    the rig's surviving consumer — the read judges a
    committed tree, so its fixtures are committed trees.
    """

    def __init__(self, files):
        self._tmp = tempfile.TemporaryDirectory()
        base = Path(self._tmp.name)
        self.work = base / "work"
        self.remote = base / "remote.git"
        self.work.mkdir()
        _git(self.work, "init", "-b", "main")
        for rel, text in files.items():
            path = self.work / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        _git(self.work, "add", "-A")
        _git(
            self.work,
            "-c", "user.name=Fixture", "-c", "user.email=fixture@localhost",
            "commit", "-m", "Start",
        )
        _git(base, "init", "--bare", "-b", "main", str(self.remote))
        _git(self.work, "remote", "add", "origin", str(self.remote))
        _git(self.work, "push", "origin", "main")

    def close(self):
        self._tmp.cleanup()

    def remote_count(self):
        return int(_git(self.remote, "rev-list", "--count", "main"))


DD_COUPLING_TOML = (
    "[[partner]]\n"
    'name = "gameright"\n'
    'url = "https://github.com/ViraXVespa/GameRight.git"\n'
    'dir = "GameRight"\n'
    'branch = "main"\n'
    'packages = ["packages/gameright-core", "packages/gameright-look", '
    '"packages/gameright-prove", "packages/gameright-doc", '
    '"packages/gameright-media", "packages/gameright-img"]\n'
    'venv = "~/.venvs/gameright"\n'
    '\n[ci]\npython = "3.13"\n'
)

DD_FILES = {
    **FULL_TREE_FILES,
    "coupling.toml": DD_COUPLING_TOML,
    "tools/coupling.py": "# the tree's coupling tool\n",
}


class ToolsetEarningTests(unittest.TestCase):
    """Issue #826: in coupled form a surface is earned only
    when the install that must run its command is consumed."""

    def test_detection_carries_the_declared_packages(self):
        with make_tree(COUPLED_FILES) as root:
            form, _guards, problems = detect_ci_form(Path(root))
        self.assertEqual(problems, [])
        self.assertEqual(form.packages, FORM.packages)

    def test_every_job_surface_stands_on_its_toolset(self):
        # The audit, pinned whole: for every job surface, a
        # form consuming every toolset wires its job, and a
        # form missing only the surface's own toolset leaves
        # it unwired — no surface's command is carried by an
        # install that does not consume its owner.
        for key, owner in SURFACE_TOOLSETS.items():
            with self.subTest(surface=key):
                wired = render_workflow([key], "9.9.9", form_with(ALL_TOOLSETS))
                self.assertIn(key, job_names(wired))
                lacking = form_with(ALL_TOOLSETS - {owner})
                self.assertEqual(unwired_surfaces([key], lacking), [key])
                text = render_workflow([key], "9.9.9", lacking)
                self.assertNotIn(key, job_names(text))
                self.assertIn(f"# No {key} job, deliberately (issue #826)", text)
                self.assertIn(surface_command(key), text)
                self.assertIn(owner, text)

    def test_the_published_form_wires_every_surface(self):
        # No form, no earning rule: the umbrella install
        # carries every toolset, so every surface wires.
        self.assertEqual(unwired_surfaces(ALL_SURFACES, None), [])
        self.assertEqual(
            job_surfaces(ALL_SURFACES),
            [key for key in ALL_SURFACES if key != "deps"],
        )

    def test_dd_shape_build_leaves_script_cap_unwired(self):
        with make_tree(DD_FILES) as root:
            found = build_ci(Path(root))
            written = (Path(root) / WORKFLOW_REL).read_text(encoding="utf-8")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["unwired"], "script-cap")
        self.assertNotIn("script-cap", job_names(written))
        self.assertIn("# No script-cap job, deliberately (issue #826)", written)
        self.assertIn("gameright-godot", written)
        # The jobs field counts the per-surface jobs; the
        # workflow carries one more — the generated-surfaces
        # job (issue #1307), which no surface owns.
        self.assertIn("generated", job_names(written))
        self.assertEqual(
            found.fields["jobs"], len(job_names(written)) - 1
        )
        report = "\n".join(found.lines)
        self.assertIn("script-cap: the tree carries the surface", report)
        self.assertIn("gameright-godot", report)
        # The consumed toolsets' surfaces all stand wired.
        for job in ("changelog", "roadmap", "code-map", "contracts",
                    "load-graph", "file-cap", "prove"):
            self.assertIn(job, job_names(written))

    def test_consuming_godot_wires_script_cap(self):
        files = {
            **DD_FILES,
            "coupling.toml": DD_COUPLING_TOML.replace(
                '"packages/gameright-img"]',
                '"packages/gameright-img", "packages/gameright-godot"]',
            ),
        }
        with make_tree(files) as root:
            found = build_ci(Path(root))
            written = (Path(root) / WORKFLOW_REL).read_text(encoding="utf-8")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["unwired"], "")
        self.assertIn("script-cap", job_names(written))
        block = job_block(written, "script-cap")
        self.assertIn("gameright prove script-cap", block)

    def test_an_unwired_surface_is_never_gated(self):
        lacking = form_with({"gameright-core", "gameright-doc"})
        self.assertEqual(
            gated_surfaces(ALL_SURFACES, GUARDS, lacking),
            ["roadmap", "code-map"],
        )
        text = render_workflow(ALL_SURFACES, "9.9.9", lacking, GUARDS)
        self.assertNotIn("file-cap", job_names(text))
        prove_only = form_with({"gameright-prove"})
        self.assertEqual(
            gated_surfaces(ALL_SURFACES, GUARDS, prove_only), ["file-cap"]
        )
        godot_only = form_with({"gameright-godot"})
        self.assertEqual(gated_surfaces(ALL_SURFACES, GUARDS, godot_only), [])
        text = render_workflow(ALL_SURFACES, "9.9.9", godot_only, GUARDS)
        self.assertNotIn("concurrency:", text)
        self.assertNotIn("This tree declares its guards", text)

    def test_no_wired_job_at_all_is_a_word_not_a_workflow(self):
        # A coupled tree whose earned surfaces (file-cap and
        # script-cap, from the one .gd file) belong entirely
        # to unconsumed toolsets: generation names the state
        # and writes nothing, like the deps-only tree.
        files = {
            "scripts/game.gd": "extends Node\n",
            "coupling.toml": (
                "[[partner]]\n"
                'name = "gameright"\n'
                'url = "https://github.com/ViraXVespa/GameRight.git"\n'
                'dir = "GameRight"\n'
                'branch = "main"\n'
                'packages = ["packages/gameright-core", '
                '"packages/gameright-look"]\n'
            ),
            "tools/coupling.py": "# the tree's coupling tool\n",
        }
        with make_tree(files) as root:
            found = build_ci(Path(root))
            self.assertFalse((Path(root) / WORKFLOW_REL).exists())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "no-surfaces")
        report = "\n".join(found.lines)
        self.assertIn("none of them wires a job", report)
        self.assertIn("gameright-godot", report)
        self.assertIn("gameright-prove", report)

    def test_check_read_names_the_unwired_surface(self):
        with make_tree(DD_FILES) as root:
            self.assertEqual(build_ci(Path(root)).status, "PASS")
            checked = build_ci(Path(root), check=True)
        self.assertEqual(checked.status, "PASS")
        self.assertIn(
            "script-cap: the tree carries the surface",
            "\n".join(checked.lines),
        )

    def test_the_verify_read_skips_an_unconsumed_render(self):
        # Issue #826, carried to the verify read (issue
        # #1307): a coupled tree carrying a roadmap but
        # consuming no gameright-doc — the render's command
        # is not in the coupled install, so the read names
        # the surface not verified instead of failing it,
        # and the judged tree stands exactly as committed.
        files = {
            "design/roadmap.yaml": (
                "milestones:\n"
                '  M1: "The first milestone"\n'
                "\n"
                "items:\n"
                "  - id: first-piece\n"
                "    title: First piece\n"
                "    milestone: M1\n"
                "    status: planned\n"
            ),
            "README.md": (
                "# Fixture\n\n<!-- roadmap:begin -->\n"
                "<!-- roadmap:end -->\n"
            ),
            "coupling.toml": DD_COUPLING_TOML.replace(
                ', "packages/gameright-doc"', ""
            ),
            "tools/coupling.py": "# the tree's coupling tool\n",
        }
        tree = GitTree(files)
        try:
            found = verify_generated(tree.work)
            roadmap_rendered = (tree.work / "ROADMAP.md").exists()
            commits = tree.remote_count()
        finally:
            tree.close()
        self.assertFalse(roadmap_rendered)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(commits, 1)
        report = "\n".join(found.lines)
        self.assertIn("not verified: the roadmap surface", report)
        self.assertIn("gameright-doc", report)


if __name__ == "__main__":
    unittest.main()
