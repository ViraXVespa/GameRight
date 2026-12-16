"""``gameright setup ci`` tests: the generated workflows' step ordering.

Split from test_cisetup.py (issue #332's file-cap extract, the
same move #337 made for the auto-render tests): the
shortest-first pin (issue #259) and the step readers it uses
live here, sharing the fixtures by import.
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
from gameright.core.cisetup import (
    AUTORENDER_WORKFLOW_REL,
    WORKFLOW_REL,
    render_autorender_workflow,
    render_workflow,
)
from test_cisetup import ALL_SURFACES


def job_steps(workflow: str) -> dict[str, list[str]]:
    """{job: [step text, ...]} for a generated workflow, in
    order — an indentation-based structural parse, like
    job_names: job keys at two spaces under `jobs:`, a step
    opens with six spaces and a dash.
    """
    lines = workflow.splitlines()
    start = lines.index("jobs:")
    jobs: dict[str, list[list[str]]] = {}
    job: str | None = None
    step: list[str] | None = None
    for line in lines[start + 1 :]:
        if line and not line.startswith(" "):
            break
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip(" "))
        if indent == 2 and line.rstrip().endswith(":"):
            job = line.strip()[:-1]
            jobs[job] = []
            step = None
        elif indent == 6 and line.startswith("      - ") and job is not None:
            step = [line.strip()]
            jobs[job].append(step)
        elif indent > 6 and step is not None:
            step.append(line.strip())
    return {
        name: ["\n".join(parts) for parts in steps] for name, steps in jobs.items()
    }


def step_kind(step: str) -> str:
    """The ordering class of one emitted step: checkout /
    setup-python / cache / install are the setup prefix, in
    dependency-rank order; anything else is a work step.

    The install kind is the setup prefix's own install step,
    named — since issue #502 the prove job's fallback step
    also runs a pip install (the tree build's, into its
    scratch venv), and it is a work step, not the prefix.
    """
    if "actions/checkout@" in step:
        return "checkout"
    if "actions/setup-python@" in step:
        return "setup-python"
    if "actions/cache@" in step:
        return "cache"
    if "name: Install gameright (latest)" in step:
        return "install"
    return "work"


# The work steps the generator emits, duration-classified
# (issue #259). Classes are seconds, as orders of magnitude:
# each command is a local scan or validation, complete in
# seconds in this repo's own CI. A work step matching no
# entry here is unclassified, and the ordering tests fail.
WORK_STEP_CLASSES = {
    "pip show gameright": 5,  # the resolved-version report (issue #392)
    "git fetch": 10,  # the diff-driven jobs' base-ref fetch (issue #337)
    "gameright doc changelog check": 60,  # reads the PR diff, validates its entries
    "gameright doc roadmap check": 30,
    "gameright doc code-map check": 30,
    "gameright prove contracts": 30,
    "gameright prove load-graph": 30,
    "gameright doc task check": 30,
    "gameright prove file-cap": 60,  # walks every file under the code roots
    "gameright prove script-cap": 30,
    "gameright prove prove": 60,  # selects from the diff, then runs the selected checks
    "gameright prove affected-tests --help": 5,  # the affected-tests job's carry probe (issue #897): one --help against the installed build
    "gameright prove affected-tests --root": 600,  # selects from the diff, then runs the selected tests themselves
    "gameright.core.cisetup autorender": 60,  # renders, then a git commit/push
    "prove-tree-venv": 600,  # the prove job's registry-divergence fallback (issue #502): a venv build, a full tree install, then the umbrella again
}

class StepOrderingTests(unittest.TestCase):
    """The shortest-first pin (issue #259).

    The CI direction: within a job, steps that are not
    order-dependent run shortest first; dependent steps keep
    their order. Every job the generator emits is a dependent
    chain — checkout, setup-python, the pip-cache restore, the
    latest install, the resolved-version report, then the job's
    work steps — so the first test pins the chain's head exactly
    as emitted, and the second arms the direction for the
    future: every work step must be duration-classified in
    WORK_STEP_CLASSES, shortest first among themselves.
    """

    RANKS = {"checkout": 0, "setup-python": 1, "cache": 2, "install": 3, "work": 4}

    def workflows(self) -> dict[str, str]:
        return {
            WORKFLOW_REL: render_workflow(ALL_SURFACES, "9.9.9"),
            AUTORENDER_WORKFLOW_REL: render_autorender_workflow("9.9.9"),
        }

    def test_setup_prefix_is_the_chain_in_order(self):
        for rel, text in self.workflows().items():
            for job, steps in job_steps(text).items():
                kinds = [step_kind(step) for step in steps]
                with self.subTest(workflow=rel, job=job):
                    self.assertEqual(
                        kinds[:4],
                        ["checkout", "setup-python", "cache", "install"],
                    )
                    # Issue #392: the step after the install is
                    # the resolved-version report, before any
                    # check runs.
                    self.assertIn("pip show gameright", steps[4])
                    ranks = [self.RANKS[kind] for kind in kinds]
                    self.assertEqual(ranks, sorted(ranks))
                    self.assertIn("work", kinds)

    def test_work_steps_are_classified_and_shortest_first(self):
        for rel, text in self.workflows().items():
            for job, steps in job_steps(text).items():
                classes = []
                for step in steps:
                    if step_kind(step) != "work":
                        continue
                    matched = [
                        seconds
                        for needle, seconds in WORK_STEP_CLASSES.items()
                        if needle in step
                    ]
                    with self.subTest(workflow=rel, job=job, step=step):
                        self.assertEqual(
                            len(matched),
                            1,
                            "work step is not duration-classified: "
                            "classify it in WORK_STEP_CLASSES (issue #259)",
                        )
                    classes += matched
                with self.subTest(workflow=rel, job=job):
                    self.assertEqual(classes, sorted(classes))



class CacheStepTests(unittest.TestCase):
    """The pip-cache pin (issue #332), re-derived (issue #392).

    Every generated job restores pip's download cache before
    the install. Under the pinned install the pin was the
    cache's input identity and named the key; the unpinned
    install has no version to name — its input is "the latest
    release", which no key can state in advance — so the key
    names a rolling cache instead: unique per run, so every
    run saves a fresh copy, with a restore-keys prefix that
    restores the most recent one. A restored cache holds only
    pip's URL-keyed HTTP cache, which pip revalidates against
    the index on every install, so it can never serve a stale
    version as the install's identity: the index decides the
    version at run time, and the version step names it.
    """

    def workflows(self, version: str) -> dict[str, str]:
        return {
            WORKFLOW_REL: render_workflow(ALL_SURFACES, version),
            AUTORENDER_WORKFLOW_REL: render_autorender_workflow(version),
        }

    def cache_steps(self, text: str) -> list[str]:
        return [
            step
            for steps in job_steps(text).values()
            for step in steps
            if step_kind(step) == "cache"
        ]

    def test_every_job_restores_the_pip_cache(self):
        for rel, text in self.workflows("9.9.9").items():
            for job, steps in job_steps(text).items():
                caches = [s for s in steps if step_kind(s) == "cache"]
                with self.subTest(workflow=rel, job=job):
                    self.assertEqual(len(caches), 1)
                    self.assertIn("path: ~/.cache/pip", caches[0])
                    self.assertIn("restore-keys:", caches[0])
                    self.assertIn(
                        "pip-${{ runner.os }}-gameright-", caches[0]
                    )

    def test_no_cache_key_names_a_generating_version(self):
        # The generating version is not the install's identity
        # anymore: rendering as two different versions must
        # produce the same cache steps, naming neither.
        for rel in self.workflows("9.9.9"):
            nine = self.cache_steps(self.workflows("9.9.9")[rel])
            one = self.cache_steps(self.workflows("1.0.0")[rel])
            self.assertEqual(nine, one)
            for step in nine:
                self.assertNotIn("9.9.9", step)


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
