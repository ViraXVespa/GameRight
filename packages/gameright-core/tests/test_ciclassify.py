"""``gameright setup ci`` tests: the classify form (issue #1734).

The generator's adoption of the harness repo's own
hand-written classify job (issue #1399): where a tree's
affected-tests surface earns its job, a ``changes`` job
stands ahead of the jobs and classifies each pull
request's changed paths, and the suite-running job's
steps stand down inside it when the change stands
entirely in the no-tests class. The pins here: the job
stands exactly when the gated job stands; its one output
is the tests class; the gated job always runs (no
job-level condition — issue #1416) with its steps
conditioned and its closing step reporting the
stood-down sentence; no trigger ``paths:`` filter stands
anywhere; and the changes job invokes the tool's own
derivation (issue #1966: ``gameright prove classify`` —
no copied script stands in the render). The derivation's
behaviour — a words-only change stands the selection
down, and every doubt (a non-pull-request event, an
underivable or empty change set, a change to the
gating's own inputs) stands the full run — is pinned in
the prove suite, where the derivation lives.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core.ciform import HomeForm
from gameright.core.cisetup import render_workflow
from test_cisetup import ALL_SURFACES
from test_cisetup_steps import job_steps

SURFACES = [*ALL_SURFACES, "affected-tests"]
CLASSIFY_IF = "if: needs.changes.outputs.tests == 'true'"
CLASSIFY_DOWN_IF = "if: needs.changes.outputs.tests != 'true'"


def job_block(text: str, key: str) -> str:
    """One job's block from a rendered workflow."""
    steps = job_steps(text)
    assert key in steps
    return "\n".join(steps[key])


class ChangesJobRenderTests(unittest.TestCase):
    def test_the_changes_job_stands_with_the_gated_job(self):
        for form in (None, HomeForm()):
            with self.subTest(form=form):
                text = render_workflow(SURFACES, "9.9.9", form)
                self.assertIn("changes", job_steps(text))
                self.assertIn("affected-tests", job_steps(text))

    def test_no_changes_job_without_the_gated_job(self):
        text = render_workflow(ALL_SURFACES, "9.9.9", None)
        self.assertNotIn("changes", job_steps(text))
        self.assertNotIn("Classify the change set", text)

    def test_the_changes_job_carries_one_output(self):
        text = render_workflow(SURFACES, "9.9.9", None)
        self.assertIn("outputs:\n      tests: ${{ steps.classify.outputs.tests }}", text)
        self.assertNotIn("outputs:\n      docs:", text)

    def test_no_trigger_paths_filter_stands_anywhere(self):
        # No workflow line declares a paths filter (the
        # header's prose names the refused form; the pin
        # judges declaration lines, not mentions).
        for form in (None, HomeForm()):
            with self.subTest(form=form):
                text = render_workflow(SURFACES, "9.9.9", form)
                for line in text.splitlines():
                    self.assertFalse(
                        line.strip().startswith("paths:"), line
                    )

    def test_the_header_states_the_form(self):
        text = render_workflow(SURFACES, "9.9.9", None)
        self.assertIn("This workflow carries the classify form (issue #1734)", text)
        self.assertIn("issue #1416", text)


class GatedJobTests(unittest.TestCase):
    def assert_gated(self, text: str) -> None:
        block = job_block(text, "affected-tests")
        lines = text.splitlines()
        job_head = next(
            i for i, line in enumerate(lines) if line == "  affected-tests:"
        )
        # The job needs the classification, and no job-level
        # condition names it: within the events the job
        # serves it always runs, its steps standing down
        # inside it (issue #1416). The one job-level
        # condition the head may carry is the surface's
        # standing event gate (pull request or dispatch —
        # the gate the surface has always carried), which
        # is an event scope, not a classification skip.
        head = lines[job_head : job_head + 5]
        self.assertTrue(any("needs: changes" in line for line in head), head)
        for line in head:
            if line.strip().startswith("if:"):
                self.assertIn("github.event_name", line)
                self.assertNotIn("needs.changes", line)
        steps = job_steps(text)["affected-tests"]
        down = [s for s in steps if "Report the stood-down selection" in s]
        self.assertEqual(len(down), 1)
        self.assertIn(CLASSIFY_DOWN_IF, down[0])
        self.assertIn("stands down on the classification", down[0])
        for step in steps:
            if "Report the stood-down selection" in step:
                continue
            self.assertIn(CLASSIFY_IF, step, step.splitlines()[0])

    def test_the_published_form_is_gated(self):
        self.assert_gated(render_workflow(SURFACES, "9.9.9", None))

    def test_the_home_form_is_gated(self):
        self.assert_gated(render_workflow(SURFACES, "9.9.9", HomeForm()))


class ClassifyInvocationTests(unittest.TestCase):
    """The changes job invokes the tool's own derivation
    (issue #1966): no copied classify script stands in the
    rendered workflow. The derivation's behaviour is pinned
    in the prove suite (test_ciclassify there), where the
    derivation lives."""

    def test_the_changes_job_invokes_the_tool(self):
        for form in (None, HomeForm()):
            with self.subTest(form=form):
                text = render_workflow(SURFACES, "9.9.9", form)
                block = job_block(text, "changes")
                self.assertIn("run: gameright prove classify", block)
                self.assertIn("id: classify", block)

    def test_no_copied_script_stands_in_the_render(self):
        for form in (None, HomeForm()):
            with self.subTest(form=form):
                text = render_workflow(SURFACES, "9.9.9", form)
                self.assertNotIn("PYEOF", job_block(text, "changes"))
                self.assertNotIn("NO_TESTS = ", text)


if __name__ == "__main__":
    unittest.main()
