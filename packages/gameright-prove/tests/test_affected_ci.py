"""Tests for the generated CI surface's provenance discipline (issue #901).

The ``--emit-ci`` template's carry-probe witnesses live in
their own module, at the file cap. Every job the
template emits installs the latest published gameright at run
time and runs a command from it, so every job names the
installed build on its face and asks it whether it carries
the selection command before any work runs — the discipline
the house's own generated affected-tests job carries (issue
#897). The behavioural witnesses run the probe script the
template emits, under bash, against stub builds mirroring the
two verified answers.
"""
from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from gameright.prove.affected import load_declaration
from gameright.prove.affectedrun import render_ci_workflow
from test_affected import make_tree


# A stub `gameright` for the carry-probe witnesses: the two
# shapes mirror the two real builds' verified answers — a
# build carrying the command answers its --help with exit 0,
# and a build predating it (the published 0.3.2 shape)
# answers with argparse's invalid-choice exit 2. Both were
# read live against the real installs when the house job's
# probe was built (issue #897); the stub keeps the suite
# hermetic.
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

CARRIED_IF = "if: steps.affected_tests_carry.outputs.carried == 'true'"


def job_steps(text: str) -> dict[str, list[str]]:
    """{job name: [step text, ...]} over the rendered workflow."""
    jobs: dict[str, list[str]] = {}
    job: str | None = None
    step: list[str] | None = None
    in_jobs = False
    for line in text.splitlines():
        if line == "jobs:":
            in_jobs = True
        elif not in_jobs:
            continue
        elif line.startswith("  ") and not line.startswith("   ") and line.endswith(":"):
            job = line.strip()[:-1]
            jobs[job] = []
            step = None
        elif line.startswith("      - ") and job is not None:
            step = [line]
            jobs[job].append(step)
        elif step is not None and line.startswith("        "):
            step.append(line)
    return {
        name: ["\n".join(lines) for lines in steps]
        for name, steps in jobs.items()
    }


class EmitCiPlatformTests(unittest.TestCase):
    """Issue #946: the emitted surface's runner
    denomination follows the platform handed in — the
    windows form denominates every job, the default
    stands in the Linux form it always carried."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = make_tree(Path(self._tmp.name))
        self.decl, problem = load_declaration(self.root)
        self.assertEqual(problem, "")

    def test_the_windows_form_denominates_every_job(self):
        text = render_ci_workflow(self.decl, "windows")
        self.assertNotIn("ubuntu-latest", text)
        self.assertEqual(
            text.count("runs-on: windows-latest"),
            1 + len(self.decl.guards),
        )
        self.assertEqual(
            text.count("shell: bash"), 1 + len(self.decl.guards))

    def test_the_default_form_is_the_linux_form(self):
        text = render_ci_workflow(self.decl)
        self.assertIn("runs-on: ubuntu-latest", text)
        self.assertNotIn("windows-latest", text)

    def test_the_push_trigger_names_the_default_branch(self):
        # Issue #1010: the surface carries the one trigger
        # discipline — the push trigger names the tree's
        # default branch (the standing name in a bare render,
        # the discovered name handed in by the emit path), the
        # pull_request trigger names no branch filter, so a
        # stacked pull request draws the surface like any
        # other and a PR head draws exactly one run set.
        text = render_ci_workflow(self.decl)
        self.assertIn(
            "on:\n  pull_request:\n  push:\n    branches: [main]", text
        )
        trunk = render_ci_workflow(self.decl, None, "trunk")
        self.assertIn("    branches: [trunk]", trunk)
        self.assertNotIn("    branches: [main]", trunk)


class EmitCiCarryProbeTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = make_tree(Path(self._tmp.name))
        decl, problem = load_declaration(self.root)
        self.assertEqual(problem, "")
        self.text = render_ci_workflow(decl)
        self.jobs = job_steps(self.text)

    def probe_script(self, job: str) -> str:
        probe = next(
            s for s in self.jobs[job] if "affected_tests_carry" in s
        )
        lines = probe.splitlines()
        return "\n".join(lines[lines.index("        run: |") + 1 :]) + "\n"

    def run_probe(self, job: str, stub: str):
        with tempfile.TemporaryDirectory() as tmp:
            stub_path = Path(tmp) / "gameright"
            stub_path.write_text(stub, encoding="utf-8")
            stub_path.chmod(0o755)
            script_path = Path(tmp) / "probe.sh"
            script_path.write_text(self.probe_script(job), encoding="utf-8")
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

    def test_every_job_names_its_build_and_probes_before_work(self):
        # The template's jobs: the affected job and one per
        # declared guard (bundle, roadmap in the fixture).
        self.assertEqual(
            sorted(self.jobs), ["affected", "guard-bundle", "guard-roadmap"]
        )
        for name, steps in self.jobs.items():
            with self.subTest(job=name):
                install = next(
                    i for i, s in enumerate(steps) if "pip install" in s
                )
                report = next(
                    i
                    for i, s in enumerate(steps)
                    if "Report the installed gameright version" in s
                )
                probe = next(
                    i for i, s in enumerate(steps) if "affected_tests_carry" in s
                )
                self.assertLess(install, report)
                self.assertLess(report, probe)
                # The report names the resolved build and
                # refuses an unnamed one.
                self.assertIn("pip show gameright", steps[report])
                self.assertIn("could not be named", steps[report])
                # The stand-down is named on the job's face:
                # the warning annotation and the summary
                # section, the missing command and the issue
                # named in both.
                self.assertIn("::warning::affected-tests stands down", steps[probe])
                self.assertIn("## affected-tests: standing down", steps[probe])
                self.assertIn("issue #901", steps[probe])
                # Every work step past the probe stands down
                # on its verdict.
                for step in steps[probe + 1 :]:
                    if "run:" in step and "Guard" not in step:
                        self.assertIn(CARRIED_IF, step)

    def test_a_build_without_the_command_stands_the_job_down_named(self):
        proc, outputs, summary = self.run_probe(
            "affected", _STUB_WITHOUT_THE_COMMAND
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("carried=false", outputs)
        self.assertIn("::warning::affected-tests stands down", proc.stdout)
        self.assertIn("gameright 0.3.2", proc.stdout)
        self.assertIn("the selection does not run", proc.stdout)
        self.assertIn("## affected-tests: standing down", summary)
        self.assertIn("gameright 0.3.2", summary)
        self.assertIn("issue #901", summary)

    def test_a_build_with_the_command_runs_the_selection(self):
        proc, outputs, summary = self.run_probe(
            "affected", _STUB_WITH_THE_COMMAND
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("carried=true", outputs)
        self.assertIn("carries prove affected-tests", proc.stdout)
        self.assertNotIn("standing down", summary)

    def test_a_guard_job_stands_down_on_its_own_face(self):
        proc, outputs, summary = self.run_probe(
            "guard-roadmap", _STUB_WITHOUT_THE_COMMAND
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("carried=false", outputs)
        self.assertIn("the guard gate does not run", proc.stdout)
        self.assertIn("## affected-tests: standing down", summary)


if __name__ == "__main__":
    unittest.main()
