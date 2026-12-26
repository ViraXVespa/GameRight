from cisetupcarrykit import *  # noqa: F401,F403
import unittest
from gameright.core.cisetup import render_workflow
from test_cisetup import ALL_SURFACES
from test_cisetup_steps import WORK_STEP_CLASSES, job_steps, step_kind
from cisetupcarrykit import COUPLED_FORM, run_probe_script, stub_with_the_command, stub_without_the_command


class PlainJobCarryProbeTests(unittest.TestCase):
    """The carry probe on the plain jobs (issue #902): the
    generator derives it from the job's own command, so
    every plain job whose command is a prove subcommand
    carries one — and no other plain job does.
    """

    # Plain job -> the prove subcommand its command invokes.
    PROVE_JOBS = {
        "contracts": "contracts",
        "load-graph": "load-graph",
        "file-cap": "file-cap",
        "script-cap": "script-cap",
    }

    def published_steps(self, job: str) -> list[str]:
        text = render_workflow(ALL_SURFACES, "9.9.9")
        return job_steps(text)[job]

    def test_every_prove_plain_job_carries_its_probe(self):
        for job, subcommand in self.PROVE_JOBS.items():
            steps = self.published_steps(job)
            step_id = f"{subcommand.replace('-', '_')}_carry"
            carried_if = (
                f"if: steps.{step_id}.outputs.carried == 'true'"
            )
            with self.subTest(job=job):
                version = next(
                    i
                    for i, s in enumerate(steps)
                    if "pip show gameright" in s
                )
                probe = next(
                    i for i, s in enumerate(steps) if step_id in s
                )
                check = next(
                    i
                    for i, s in enumerate(steps)
                    if f"gameright prove {subcommand}" in s
                    and "--help" not in s
                )
                # The probe stands between the version report
                # and the check, and the check stands down on
                # its verdict.
                self.assertLess(version, probe)
                self.assertLess(probe, check)
                self.assertIn(carried_if, steps[check])
                # The stand-down is named on the job's face.
                self.assertIn(f"::warning::{job} stands down", steps[probe])
                self.assertIn(f"## {job}: standing down", steps[probe])
                self.assertIn("issue #902", steps[probe])
                self.assertIn(
                    f"gameright prove {subcommand} --help", steps[probe]
                )

    def test_non_prove_plain_jobs_carry_no_probe(self):
        for job in ("roadmap", "code-map"):
            steps = self.published_steps(job)
            with self.subTest(job=job):
                self.assertFalse(any("_carry" in s for s in steps))
                self.assertFalse(
                    any("outputs.carried" in s for s in steps)
                )

    def test_the_umbrella_and_changelog_jobs_carry_no_probe(self):
        # The prove umbrella's published step is paired with
        # the tree-build fallback as second judge (issue
        # #502) — a stand-down would defeat it; the
        # changelog job's command is a doc subcommand,
        # outside the class.
        for job in ("prove", "changelog"):
            steps = self.published_steps(job)
            with self.subTest(job=job):
                self.assertFalse(any("_carry" in s for s in steps))

    def test_a_plain_jobs_probe_stands_down_and_activates(self):
        # The behavioural witness on a plain job (file-cap):
        # the emitted probe script, run against the stub
        # builds — a build without the subcommand stands the
        # job down named and green; a build with it releases
        # the check.
        steps = self.published_steps("file-cap")
        proc, outputs, summary = run_probe_script(
            steps, "file_cap_carry", stub_without_the_command("file-cap")
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("carried=false", outputs)
        self.assertIn("::warning::file-cap stands down", proc.stdout)
        self.assertIn("gameright 0.3.2", proc.stdout)
        self.assertIn("## file-cap: standing down", summary)
        self.assertIn("issue #902", summary)
        proc, outputs, summary = run_probe_script(
            steps, "file_cap_carry", stub_with_the_command("file-cap")
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("carried=true", outputs)
        self.assertIn("carries prove file-cap", proc.stdout)
        self.assertNotIn("standing down", summary)

    def test_the_coupled_form_carries_no_probe_on_plain_jobs(self):
        text = render_workflow(ALL_SURFACES, "9.9.9", COUPLED_FORM)
        steps = job_steps(text)["contracts"]
        self.assertFalse(any("_carry" in s for s in steps))
        check = next(s for s in steps if "Check the CLI contracts" in s)
        self.assertNotIn("outputs.carried", check)
