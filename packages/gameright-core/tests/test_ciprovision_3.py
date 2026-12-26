from ciprovisionkit import *  # noqa: F401,F403
import unittest
from gameright.core.ciform import CoupledForm, HomeForm
from gameright.core.ciprovision import (
    EMPTY_PROVISIONING,
    GODOT_VERSION,
    Provisioning,
    provisioning_field,
    provisioning_head,
    provisioning_note,
    provisioning_steps,
    read_provisioning,
)
from gameright.core.cisetup import (
    WORKFLOW_REL,
    build_ci,
    regenerate_workflows,
    render_workflow,
)
from test_cisetup_home import home_step_kind
from test_cisetup_steps import WORK_STEP_CLASSES, job_steps, step_kind
from ciprovisionkit import CLASSIFY_CARRIED_IF, CLASSIFY_DOWN_IF, CLASSIFY_IF, COUPLED_FORM, SPEC, SURFACES, work_classes
from test_ciprovision_4 import Render_part2  # noqa: F401


class RenderTests(unittest.TestCase, Render_part2):
    def affected_steps(self, form=None, provisioning=SPEC) -> list[str]:
        text = render_workflow(
            SURFACES, "9.9.9", form, provisioning=provisioning
        )
        return job_steps(text)["affected-tests"]

    def names(self, steps: list[str]) -> list[str]:
        return [
            step.splitlines()[0].removeprefix("- name: ")
            for step in steps
        ]

    def test_the_home_job_provisions_between_report_and_run(self):
        steps = self.affected_steps(HomeForm())
        names = self.names(steps)
        self.assertEqual(
            names,
            [
                "- uses: actions/checkout@v4",
                "- uses: actions/setup-python@v5",
                "Restore the pip download cache",
                "Install gameright (this checkout)",
                "Report the installed gameright version",
                "Name the runner image (for the apt cache key)",
                "Fetch the base ref for the diff",
                "Restore the Godot archive cache",
                "Install Godot (deps.toml)",
                "Restore the apt package archive cache",
                "Install the declared external deps (deps.toml)",
                "Run the affected tests",
                "Report the stood-down selection",
            ],
        )
        # Conditioned on the classification, like the home
        # fetch and run (issue #1734): every step stands
        # down inside the job when the change stands in
        # the no-tests class, and the closing step reports
        # the stood-down sentence on the other side of the
        # same condition. Before the classify form this
        # loop asserted the steps unconditional; the home
        # form's no-probe doctrine stands — no condition
        # here names a probe's output.
        for step in steps[:-1]:
            self.assertIn(CLASSIFY_IF, step)
            self.assertNotIn("outputs.carried", step)
        self.assertIn(CLASSIFY_DOWN_IF, steps[-1])
        # The step-ordering pin over this job (issue #259).
        classes = work_classes(steps, home_step_kind)
        self.assertEqual(classes, sorted(classes))
        # The apt step installs exactly the derived set,
        # and the Godot step fetches the pin, verified.
        apt = next(s for s in steps if "apt-get install" in s)
        self.assertIn(
            "ffmpeg fontconfig tesseract-ocr xvfb", apt
        )
        godot = next(
            s for s in steps if "godotengine/godot/releases" in s
        )
        self.assertIn(f"{GODOT_VERSION}-stable", godot)
        self.assertIn("sha512sum -c", godot)
        self.assertIn("GODOT_BIN", godot)

    def test_the_published_job_stands_the_provisioning_down(self):
        steps = self.affected_steps()
        names = self.names(steps)
        probe = next(
            i for i, n in enumerate(names) if "Ask the installed" in n
        )
        head = next(
            i for i, n in enumerate(names) if "runner image" in n
        )
        fetch = next(
            i for i, n in enumerate(names) if "Fetch the base" in n
        )
        run = next(
            i for i, n in enumerate(names) if "Run the affected" in n
        )
        self.assertLess(probe, head)
        self.assertLess(head, fetch)
        self.assertLess(fetch, run)
        # Every provisioning step stands down on the probe —
        # since issue #1734 under the combined condition:
        # the classification releases the step too, so the
        # probe's verdict stands as the condition's second
        # conjunct. The closing stood-down step is the one
        # step past the run, on the classification's other
        # side.
        for step in steps[head:-1]:
            if "actions/checkout@" in step:
                continue
            self.assertIn(CLASSIFY_CARRIED_IF, step, step)
        self.assertIn("Report the stood-down selection", names[-1])
        self.assertIn(CLASSIFY_DOWN_IF, steps[-1])
        classes = work_classes(steps, step_kind)
        self.assertEqual(classes, sorted(classes))

    def test_the_coupled_job_provisions_on_the_classification(self):
        # This test stood as ..._provisions_unconditional
        # until issue #1734: the coupled job's steps carried
        # no condition because the coupled form has no carry
        # probe. The classify form conditions them on the
        # classification instead — the no-probe doctrine
        # this test guards stands (no step names a probe's
        # output), and the run carries the classify
        # condition like every step of the job.
        steps = self.affected_steps(COUPLED_FORM)
        text = "\n".join(steps)
        self.assertIn("apt-get install", text)
        self.assertIn("godotengine/godot/releases", text)
        self.assertNotIn("outputs.carried", text)
        run = next(s for s in steps if "Run the affected" in s)
        self.assertIn(CLASSIFY_IF, run)

    def test_no_provisioning_no_steps(self):
        for provisioning in (None, EMPTY_PROVISIONING):
            with self.subTest(provisioning=provisioning):
                text = render_workflow(
                    SURFACES, "9.9.9", provisioning=provisioning
                )
                self.assertNotIn("apt-get install", text)
                self.assertNotIn("godotengine/godot/releases", text)
                self.assertNotIn("runner-image", text)

    def test_partial_specs_emit_partial_blocks(self):
        godot_only = Provisioning((), GODOT_VERSION, ())
        steps = self.affected_steps(HomeForm(), godot_only)
        text = "\n".join(steps)
        self.assertIn("Install Godot (deps.toml)", text)
        self.assertNotIn("apt-get install", text)
        self.assertNotIn("runner-image", text)
        apt_only = Provisioning(("ffmpeg",), None, ())
        steps = self.affected_steps(HomeForm(), apt_only)
        text = "\n".join(steps)
        self.assertIn("runner-image", text)
        self.assertIn("apt-get install", text)
        self.assertNotIn("Install Godot (deps.toml)", text)

    # Issue #1435: the requirements step in the full
    # spec's home job — its place in the pinned name
    # order, last among the provisioning steps,
    # immediately before the run, and the ordering pin
    # over the job with the step standing.
    REQ_SPEC = Provisioning(
        SPEC.apt_packages, SPEC.godot_version, SPEC.unprovisioned,
        requirements="requirements.txt",
    )

    def test_the_home_job_installs_requirements_before_the_run(self):
        steps = self.affected_steps(HomeForm(), self.REQ_SPEC)
        names = self.names(steps)
        self.assertEqual(
            names,
            [
                "- uses: actions/checkout@v4",
                "- uses: actions/setup-python@v5",
                "Restore the pip download cache",
                "Install gameright (this checkout)",
                "Report the installed gameright version",
                "Name the runner image (for the apt cache key)",
                "Fetch the base ref for the diff",
                "Restore the Godot archive cache",
                "Install Godot (deps.toml)",
                "Restore the apt package archive cache",
                "Install the declared external deps (deps.toml)",
                "Install the tree's declared Python requirements "
                "(requirements.txt)",
                "Run the affected tests",
                "Report the stood-down selection",
            ],
        )
        step = next(s for s in steps if "pip install -r" in s)
        self.assertIn(CLASSIFY_IF, step)
        self.assertIn(
            "python3 -m pip install -r requirements.txt", step
        )
        classes = work_classes(steps, home_step_kind)
        self.assertEqual(classes, sorted(classes))
