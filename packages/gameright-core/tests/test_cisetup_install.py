"""``gameright setup ci`` tests: the latest-always install (issue #392).

Split from test_cisetup_steps.py (the file-cap extract): the
install step's shape and the resolved-version report that
replaced the consumer pin live here, sharing the step readers
by import.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core.cisetup import (
    AUTORENDER_WORKFLOW_REL,
    WORKFLOW_REL,
    render_autorender_workflow,
    render_workflow,
)
from test_cisetup import ALL_SURFACES
from test_cisetup_steps import job_steps, step_kind


class InstallStepTests(unittest.TestCase):
    """The latest-always install and its provenance (issue #392).

    No generated install step carries a == pin: a consumer
    frozen to its generating version was the staleness class
    the pin's abolition removes. In its place every job carries
    the resolved-version report immediately after the install:
    the run names the substrate it proved against, in the log
    and the step summary, before its check runs.
    """

    def workflows(self) -> dict[str, str]:
        return {
            WORKFLOW_REL: render_workflow(ALL_SURFACES, "9.9.9"),
            AUTORENDER_WORKFLOW_REL: render_autorender_workflow("9.9.9"),
        }

    def test_no_generated_workflow_pins_the_install(self):
        for rel, text in self.workflows().items():
            with self.subTest(workflow=rel):
                self.assertNotIn("gameright==", text)
                self.assertNotIn("Install gameright (pinned)", text)
                self.assertIn("Install gameright (latest)", text)
                self.assertIn("python3 -m pip install gameright", text)

    def test_every_job_reports_the_resolved_version_after_install(self):
        for rel, text in self.workflows().items():
            for job, steps in job_steps(text).items():
                kinds = [step_kind(step) for step in steps]
                with self.subTest(workflow=rel, job=job):
                    install_at = kinds.index("install")
                    report = steps[install_at + 1]
                    self.assertIn(
                        "Report the installed gameright version", report
                    )
                    self.assertIn("pip show gameright", report)
                    self.assertIn("GITHUB_STEP_SUMMARY", report)
