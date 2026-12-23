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
    WORKFLOW_REL,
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
    "gameright prove contracts --help": 5,  # a prove job's carry probe (issue #902): one --help against the installed build
    "run: |\ngameright prove contracts": 30,  # the contracts command stands alone as its step's script, so the needle names the run block — the probe's --help line cannot match it (issue #902)
    "gameright prove load-graph --help": 5,  # a prove job's carry probe (issue #902)
    "gameright prove load-graph --root": 30,
    "gameright doc task check": 30,
    "gameright prove file-cap --help": 5,  # a prove job's carry probe (issue #902)
    "gameright prove file-cap --root": 60,  # walks every file under the code roots
    "gameright prove script-cap --help": 5,  # a prove job's carry probe (issue #902)
    "gameright prove script-cap --root": 30,
    "gameright prove prove": 60,  # selects from the diff, then runs the selected checks
    "gameright prove affected-tests --help": 5,  # the affected-tests job's carry probe (issue #902): one --help against the installed build
    "$ImageVersion": 5,  # the affected-tests job's apt-cache key step (issue #907): names the runner image the cache key reads
    "godotengine/godot/releases": 60,  # the affected-tests job's Godot provisioning (issue #907): the pinned release fetch, checksum-verified
    "apt-get install": 120,  # the affected-tests job's declared-deps provisioning (issue #907): apt update plus the derived package set
    "pip install -r requirements.txt": 120,  # the affected-tests job's requirements provisioning (issue #1435): one pip install of the tree's declared file — a cold install of a suite's real requirements, the apt set's order
    "gameright prove affected-tests --root": 600,  # selects from the diff, then runs the selected tests themselves
    "Classify the changed paths": 10,  # the changes job's classification step (issue #1734): a diff read and a path walk
    "stands down on the classification": 600,  # the gated job's stood-down report step (issue #1734): stands in the run's place at the job's end, so it carries the run's class
    "gameright setup verify": 600,  # the generated-surfaces job's read (issue #1307): renders every declared surface twice in scratch worktrees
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
