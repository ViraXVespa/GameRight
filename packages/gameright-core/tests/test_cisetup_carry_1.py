from cisetupcarrykit import *  # noqa: F401,F403
import unittest
from gameright.core.cisetup import render_workflow
from test_cisetup import ALL_SURFACES
from test_cisetup_steps import WORK_STEP_CLASSES, job_steps, step_kind
from cisetupcarrykit import COUPLED_FORM, run_probe_script, stub_with_the_command, stub_without_the_command


class AffectedTestsCarryProbeTests(unittest.TestCase):
    """The carry probe on the affected-tests job (issue
    #902; the job carried the first, hand-wired instance
    under issue #897).

    The job's command stands in the tree ahead of the
    release that carries it, and the published form
    installs the latest published build — so the generated
    job asks the installed build whether it carries the
    command before anything diff-driven runs, and stands
    down named on its face when it does not. The
    behavioural witnesses run the probe script the
    generator emits, under bash, against the stub builds
    above: the stand-down path and the active path, through
    the real generation path.
    """

    CARRIED_IF = (
        "if: steps.affected_tests_carry.outputs.carried == 'true'"
    )

    # ALL_SURFACES predates the surface and does not name
    # it; the job's witnesses render with it added.
    SURFACES = [*ALL_SURFACES, "affected-tests"]

    def published_steps(self) -> list[str]:
        text = render_workflow(self.SURFACES, "9.9.9")
        return job_steps(text)["affected-tests"]

    def test_the_probe_stands_between_the_version_report_and_the_fetch(self):
        steps = self.published_steps()
        version = next(
            i for i, s in enumerate(steps) if "pip show gameright" in s
        )
        probe = next(
            i for i, s in enumerate(steps) if "affected_tests_carry" in s
        )
        fetch = next(
            i for i, s in enumerate(steps) if "Fetch the base ref" in s
        )
        run = next(
            i for i, s in enumerate(steps) if "Run the affected tests" in s
        )
        self.assertLess(version, probe)
        self.assertLess(probe, fetch)
        self.assertLess(fetch, run)
        # The stand-down is named on the job's face: the
        # warning annotation and the summary section, the
        # missing command and the issue named in both.
        self.assertIn("::warning::affected-tests stands down", steps[probe])
        self.assertIn("## affected-tests: standing down", steps[probe])
        self.assertIn("issue #902", steps[probe])
        # The fetch and the run stand down on the probe's
        # verdict; the provisioning steps (issue #907, when
        # the render carries them) stand down with them —
        # this render passes no provisioning, so the job
        # here is the probe, the fetch and the run alone.
        # Since issue #1734 the condition is the combined
        # one: the classification releases the step too, so
        # the probe's verdict stands as the second conjunct
        # of the fetch's and the run's condition.
        combined = (
            "if: needs.changes.outputs.tests == 'true' && "
            "steps.affected_tests_carry.outputs.carried == 'true'"
        )
        self.assertIn(combined, steps[fetch])
        self.assertIn(combined, steps[run])
        # The step-ordering pin (issue #259) does not render
        # this surface, so it is kept here for this job:
        # every work step duration-classified exactly once,
        # shortest first — the probe classified with the
        # version report, ahead of the fetch and the run.
        classes = []
        for step in steps:
            if step_kind(step) != "work":
                continue
            matched = [
                seconds
                for needle, seconds in WORK_STEP_CLASSES.items()
                if needle in step
            ]
            self.assertEqual(len(matched), 1, step)
            classes += matched
        self.assertEqual(classes, sorted(classes))

    def test_a_build_without_the_command_stands_the_job_down_named(self):
        proc, outputs, summary = run_probe_script(
            self.published_steps(),
            "affected_tests_carry",
            stub_without_the_command("affected-tests"),
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("carried=false", outputs)
        self.assertIn("::warning::affected-tests stands down", proc.stdout)
        self.assertIn("gameright 0.3.2", proc.stdout)
        self.assertIn("## affected-tests: standing down", summary)
        self.assertIn("gameright 0.3.2", summary)
        self.assertIn("issue #902", summary)

    def test_a_build_with_the_command_runs_the_selection(self):
        proc, outputs, summary = run_probe_script(
            self.published_steps(),
            "affected_tests_carry",
            stub_with_the_command("affected-tests"),
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("carried=true", outputs)
        self.assertIn("carries prove affected-tests", proc.stdout)
        self.assertNotIn("standing down", summary)

    def test_the_coupled_form_carries_no_probe(self):
        # The coupled install is the tree itself, which
        # carries the command by construction: no probe, and
        # the run step stands unconditional.
        text = render_workflow(self.SURFACES, "9.9.9", COUPLED_FORM)
        steps = job_steps(text)["affected-tests"]
        self.assertFalse(any("affected_tests_carry" in s for s in steps))
        run = next(s for s in steps if "Run the affected tests" in s)
        self.assertNotIn(self.CARRIED_IF, run)


class GatedCarryProbeTests(unittest.TestCase):
    """The carry probe under the guard gate (issue #902): a
    gated plain job in the published form carries its probe
    as a post-gate step, and its check stands only when the
    gate and the probe both release it.
    """

    def test_the_gated_prove_job_carries_the_probe_under_the_gate(self):
        text = render_workflow(
            ["file-cap"], "9.9.9", None, frozenset({"file_cap"})
        )
        steps = job_steps(text)["file-cap"]
        probe = next(s for s in steps if "file_cap_carry" in s)
        check = next(s for s in steps if "Check the file caps" in s)
        gate_if = "if: steps.gate.outputs.run == 'true'"
        # The probe is a post-gate step: it carries the
        # gate's condition, like every step after the gate.
        self.assertIn(gate_if, probe)
        # The check carries the conjunction — gate and probe.
        self.assertIn(
            "if: steps.gate.outputs.run == 'true'"
            " && steps.file_cap_carry.outputs.carried == 'true'",
            check,
        )

    def test_the_gated_coupled_job_carries_no_probe(self):
        text = render_workflow(
            ALL_SURFACES, "9.9.9", COUPLED_FORM, frozenset({"file_cap"})
        )
        steps = job_steps(text)["file-cap"]
        self.assertFalse(any("_carry" in s for s in steps))
        check = next(s for s in steps if "Check the file caps" in s)
        self.assertNotIn("outputs.carried", check)
