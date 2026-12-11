"""``gameright setup ci`` tests: the generated workflows' step ordering.

Split from test_cisetup.py (issue #332's file-cap extract, the
same move #337 made for the auto-render tests): the
shortest-first pin (issue #259) and the step readers it uses
live here, sharing the fixtures by import.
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
    """
    if "actions/checkout@" in step:
        return "checkout"
    if "actions/setup-python@" in step:
        return "setup-python"
    if "actions/cache@" in step:
        return "cache"
    if "pip install" in step:
        return "install"
    return "work"


# The work steps the generator emits, duration-classified
# (issue #259). Classes are seconds, as orders of magnitude:
# each command is a local scan or validation, complete in
# seconds in this repo's own CI. A work step matching no
# entry here is unclassified, and the ordering tests fail.
WORK_STEP_CLASSES = {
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
    "gameright.core.cisetup autorender": 60,  # renders, then a git commit/push
}

class StepOrderingTests(unittest.TestCase):
    """The shortest-first pin (issue #259).

    The CI direction: within a job, steps that are not
    order-dependent run shortest first; dependent steps keep
    their order. Every job the generator emits is a dependent
    chain — checkout, setup-python, the pip-cache restore, the
    pinned install, then the job's work steps — so the first
    test pins the chain's head exactly as emitted, and the
    second arms the direction for the future: every work step
    must be duration-classified in WORK_STEP_CLASSES, shortest
    first among themselves.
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
    """The pip-cache pin (issue #332).

    Every generated job restores pip's download cache before
    the pinned install, under a key that names the pin: the
    metapackage exact-pins its whole closure, so the version
    is the cache's input identity and a new pin must render a
    new key — a changed input misses outright, never restores
    under a stale key.
    """

    def workflows(self, version: str) -> dict[str, str]:
        return {
            WORKFLOW_REL: render_workflow(ALL_SURFACES, version),
            AUTORENDER_WORKFLOW_REL: render_autorender_workflow(version),
        }

    def test_every_job_restores_the_pip_cache_under_the_pin(self):
        for rel, text in self.workflows("9.9.9").items():
            for job, steps in job_steps(text).items():
                caches = [s for s in steps if step_kind(s) == "cache"]
                with self.subTest(workflow=rel, job=job):
                    self.assertEqual(len(caches), 1)
                    self.assertIn("path: ~/.cache/pip", caches[0])
                    self.assertIn("gameright-9.9.9", caches[0])

    def test_a_new_pin_renders_a_new_key(self):
        for rel in self.workflows("9.9.9"):
            self.assertIn("gameright-9.9.9", self.workflows("9.9.9")[rel])
            self.assertNotIn("gameright-9.9.9", self.workflows("1.0.0")[rel])
            self.assertIn("gameright-1.0.0", self.workflows("1.0.0")[rel])
