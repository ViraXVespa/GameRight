"""``gameright setup ci`` tests: the affected-tests carry probe.

Split from test_cisetup_steps.py at the file cap (issue #897's
own extract): the probe's structural and behavioural
witnesses live here, sharing the step readers and the
duration table by import.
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


# A stub `gameright` for the carry-probe witnesses: the two
# shapes mirror the two real builds' verified answers — a
# build carrying the command answers its --help with exit 0,
# and the published 0.3.2 (which predates the command)
# answers with argparse's invalid-choice exit 2. Both were
# read live against the real installs when the probe was
# built; the stub keeps the suite hermetic.
_STUB_WITHOUT_THE_COMMAND = """#!/bin/sh
if [ "$1" = "--version" ]; then
  echo "gameright 0.3.2"
  exit 0
fi
echo "gameright prove: error: argument command: invalid choice: 'affected-tests'" >&2
exit 2
"""

_STUB_WITH_THE_COMMAND = """#!/bin/sh
if [ "$1" = "--version" ]; then
  echo "gameright 9.9.9"
  exit 0
fi
if [ "$1 $2 $3" = "prove affected-tests --help" ]; then
  echo "usage: gameright prove affected-tests"
  exit 0
fi
exit 0
"""


class AffectedTestsCarryProbeTests(unittest.TestCase):
    """The carry probe (issue #897).

    The affected-tests job's command stands in the tree
    ahead of the release that carries it, and the published
    form installs the latest published build — so the
    generated job asks the installed build whether it
    carries the command before anything diff-driven runs,
    and stands down named on its face when it does not.
    The behavioural witnesses run the probe script the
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

    def probe_script(self, steps: list[str]) -> str:
        probe = next(s for s in steps if "affected_tests_carry" in s)
        lines = probe.splitlines()
        return "\n".join(lines[lines.index("run: |") + 1 :]) + "\n"

    def run_probe(self, stub: str) -> tuple[subprocess.CompletedProcess, str, str]:
        steps = self.published_steps()
        with tempfile.TemporaryDirectory() as tmp:
            stub_path = Path(tmp) / "gameright"
            stub_path.write_text(stub, encoding="utf-8")
            stub_path.chmod(0o755)
            script_path = Path(tmp) / "probe.sh"
            script_path.write_text(self.probe_script(steps), encoding="utf-8")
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
        self.assertIn("issue #897", steps[probe])
        # The fetch and the run stand down on the probe's
        # verdict; nothing else in the job is conditioned.
        self.assertIn(self.CARRIED_IF, steps[fetch])
        self.assertIn(self.CARRIED_IF, steps[run])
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
        proc, outputs, summary = self.run_probe(_STUB_WITHOUT_THE_COMMAND)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("carried=false", outputs)
        self.assertIn("::warning::affected-tests stands down", proc.stdout)
        self.assertIn("gameright 0.3.2", proc.stdout)
        self.assertIn("## affected-tests: standing down", summary)
        self.assertIn("gameright 0.3.2", summary)
        self.assertIn("issue #897", summary)

    def test_a_build_with_the_command_runs_the_selection(self):
        proc, outputs, summary = self.run_probe(_STUB_WITH_THE_COMMAND)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("carried=true", outputs)
        self.assertIn("carries prove affected-tests", proc.stdout)
        self.assertNotIn("standing down", summary)

    def test_the_coupled_form_carries_no_probe(self):
        # The coupled install is the tree itself, which
        # carries the command by construction: no probe, and
        # the run step stands unconditional.
        form = CoupledForm(
            repository="ViraXVespa/GameRight",
            branch="main",
            checkout_path=".coupling/GameRight",
            version_dist="gameright-core",
            python="3.12",
            packages=frozenset(
                {"gameright-core", "gameright-doc", "gameright-prove"}
            ),
        )
        text = render_workflow(self.SURFACES, "9.9.9", form)
        steps = job_steps(text)["affected-tests"]
        self.assertFalse(any("affected_tests_carry" in s for s in steps))
        run = next(s for s in steps if "Run the affected tests" in s)
        self.assertNotIn(self.CARRIED_IF, run)
