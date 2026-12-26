from cisetupstepskit import *  # noqa: F401,F403
import unittest
from gameright.core.cisetup import (
    WORKFLOW_REL,
    render_workflow,
)
from test_cisetup import ALL_SURFACES
from cisetupstepskit import WORK_STEP_CLASSES, job_steps, step_kind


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
