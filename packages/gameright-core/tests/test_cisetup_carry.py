"""``gameright setup ci`` tests: the carry probe (issue #902).

Split from test_cisetup_steps.py at the file cap (issue #897's
own extract, when the probe was the affected-tests job's alone):
the probe's structural and behavioural witnesses live here,
sharing the step readers and the duration table by import.
Since issue #902 the probe is the generator's, derived from
each job's own command — the witnesses pin it for
prove-subcommand jobs generally, with the affected-tests job
(the first carrier) kept as the diff-driven instance.
"""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core.ciform import CoupledForm
from gameright.core.cisetup import render_workflow
from test_cisetup import ALL_SURFACES
from test_cisetup_steps import WORK_STEP_CLASSES, job_steps, step_kind


# Stub `gameright` builds for the carry-probe witnesses: the
# two shapes mirror the two real builds' verified answers —
# a build carrying the command answers its --help with exit
# 0, and the published 0.3.2 (which predates the commands
# the probe guards) answers with argparse's invalid-choice
# exit 2. Both were read live against the real installs when
# the probe was built; the stub keeps the suite hermetic.
def stub_without_the_command(subcommand: str) -> str:
    return f"""#!/bin/sh
if [ "$1" = "--version" ]; then
  echo "gameright 0.3.2"
  exit 0
fi
echo "gameright prove: error: argument command: invalid choice: '{subcommand}'" >&2
exit 2
"""


def stub_with_the_command(subcommand: str) -> str:
    return f"""#!/bin/sh
if [ "$1" = "--version" ]; then
  echo "gameright 9.9.9"
  exit 0
fi
if [ "$1 $2 $3" = "prove {subcommand} --help" ]; then
  echo "usage: gameright prove {subcommand}"
  exit 0
fi
exit 0
"""


def run_probe_script(
    steps: list[str], step_id: str, stub: str
) -> tuple[subprocess.CompletedProcess, str, str]:
    """Run the probe script the generator emitted (the step
    carrying ``step_id``) under bash against a stub build:
    the outputs file, the summary file, and the process."""
    probe = next(s for s in steps if step_id in s)
    lines = probe.splitlines()
    script = "\n".join(lines[lines.index("run: |") + 1 :]) + "\n"
    with tempfile.TemporaryDirectory() as tmp:
        stub_path = Path(tmp) / "gameright"
        stub_path.write_text(stub, encoding="utf-8")
        stub_path.chmod(0o755)
        script_path = Path(tmp) / "probe.sh"
        script_path.write_text(script, encoding="utf-8")
        out_path = Path(tmp) / "outputs"
        summary_path = Path(tmp) / "summary"
        proc = subprocess.run(
            ["bash", str(script_path)],
            env={
                **os.environ,
                "PATH": tmp + os.pathsep + os.environ["PATH"],
                "GITHUB_OUTPUT": str(out_path),
                "GITHUB_STEP_SUMMARY": str(summary_path),
            },
            capture_output=True,
            text=True,
        )
        outputs = out_path.read_text(encoding="utf-8") if out_path.exists() else ""
        summary = (
            summary_path.read_text(encoding="utf-8")
            if summary_path.exists()
            else ""
        )
    return proc, outputs, summary


COUPLED_FORM = CoupledForm(
    repository="ViraXVespa/GameRight",
    branch="main",
    checkout_path=".coupling/GameRight",
    version_dist="gameright-core",
    python="3.12",
    packages=frozenset(
        {"gameright-core", "gameright-doc", "gameright-prove"}
    ),
    partner_name="gameright",
)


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
