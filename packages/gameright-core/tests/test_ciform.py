"""The coupled-tree form (issue #806): detection and generation.

A coupled consumer's standing workflow carried shapes the
published generation did not emit — the coupling installs,
the guard-gated jobs — so a regeneration at landing would
have reverted them silently. These tests pin the form's
two halves: the declarations are read from the tree's own
committed files (and a broken one refuses in plain words),
and the generation carries the form the declarations name.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import __version__
from gameright.core.ciform import CoupledForm, detect_ci_form, guard_name
from gameright.core.cisetup import (
    AUTORENDER_WORKFLOW_REL,
    WORKFLOW_REL,
    build_ci,
    regenerate_workflows,
    render_autorender_workflow,
    render_workflow,
)
from test_cisetup import ALL_SURFACES, FULL_TREE_FILES, job_names, make_tree, run_values

COUPLING_TOML = (
    "[[partner]]\n"
    'name = "gameright"\n'
    'url = "https://github.com/ViraXVespa/GameRight.git"\n'
    'dir = "GameRight"\n'
    'branch = "main"\n'
    'packages = ["packages/gameright-core", "packages/gameright-doc"]\n'
    'venv = "~/.venvs/gameright"\n'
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

FORM = CoupledForm(
    repository="ViraXVespa/GameRight",
    branch="main",
    checkout_path=".coupling/GameRight",
    version_dist="gameright-core",
    python="3.12",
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

    def test_ci_python_comes_from_the_declaration(self):
        files = {**COUPLED_FILES, "coupling.toml": COUPLING_TOML + '\n[ci]\npython = "3.13"\n'}
        with make_tree(files) as root:
            form, _guards, problems = detect_ci_form(Path(root))
        self.assertEqual(problems, [])
        self.assertEqual(form.python, "3.13")

    def test_advancement_only_partners_declare_no_form(self):
        # GameRight's own coupling shape: partners it consumes
        # no code from earn no coupled form, and its generation
        # stands in the published form as it always has.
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
                    "--current --no-config",
                    block,
                )
                self.assertIn("pip show gameright-core", block)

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

    def test_the_form_is_denominated_in_the_header(self):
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
        for job in ("contracts", "load-graph", "script-cap"):
            block = job_block(text, job)
            with self.subTest(job=job):
                self.assertNotIn("- id: gate", block)
                self.assertNotIn("checks: write", block)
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
            written, render_workflow(ALL_SURFACES, __version__, FORM, GUARDS)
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

    def test_regeneration_keeps_the_form(self):
        with make_tree(COUPLED_FILES) as root:
            self.assertEqual(
                build_ci(Path(root), auto_render=True).status, "PASS"
            )
            found = regenerate_workflows(Path(root))
            written = (Path(root) / WORKFLOW_REL).read_text(encoding="utf-8")
            auto = (Path(root) / AUTORENDER_WORKFLOW_REL).read_text(
                encoding="utf-8"
            )
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["changed"], 0)
        self.assertEqual(found.fields["form"], "coupled")
        self.assertEqual(
            written,
            render_workflow(
                ALL_SURFACES + ["workflows"], __version__, FORM, GUARDS
            ),
        )
        self.assertEqual(auto, render_autorender_workflow(__version__, FORM))
        self.assertIn("Install gameright (coupled tree)", auto)
        self.assertNotIn("pip install gameright", auto)


if __name__ == "__main__":
    unittest.main()
