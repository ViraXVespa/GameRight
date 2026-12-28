from ciformkit import *  # noqa: F401,F403
import unittest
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
from test_cisetup import ALL_SURFACES, FULL_TREE_FILES, job_names, make_tree, run_values
from ciformkit import FORM, GUARDS, ROOT_FIRST_FORM, job_block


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
        # Issue #2203: the coupled prove job also runs on a
        # push — its range there stands against the push's
        # own before, as the step's script derives it. The
        # changelog job keeps its pull-request gate.
        prove_block = job_block(text, "prove")
        self.assertIn(
            "if: github.event_name == 'pull_request'"
            " || github.event_name == 'push'",
            prove_block,
        )
        self.assertIn(
            '--range "$PUSH_BEFORE...HEAD"', prove_block
        )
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
