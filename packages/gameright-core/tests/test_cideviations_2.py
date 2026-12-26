from cideviationskit import *  # noqa: F401,F403
import unittest
from gameright.core.cideviations import (
    SWEEP_WORKFLOW_REL,
    DECLARATIONS_REL,
    WORKFLOW_REL,
    Deviation,
    deviated_render,
    judge_workflow,
    read_deviations,
)
from cideviationskit import COMMENT, FRESH, HEAD, JOB_ALPHA, JOB_OWN, drop_job


class JudgeWorkflowTests(unittest.TestCase):
    def judge(self, fresh, existing, deviations):
        return judge_workflow(WORKFLOW_REL, fresh, existing, deviations, "0.0.0")

    def test_declared_removal_passes_and_is_named(self):
        deviation = Deviation("beta", "removed", "runs in our own workflow")
        judgement = self.judge(FRESH, drop_job(FRESH, "beta"), [deviation])
        self.assertEqual(judgement.status, "PASS")
        self.assertEqual(judgement.in_effect, [deviation])
        self.assertTrue(any("declared:" in line for line in judgement.lines))
        self.assertTrue(
            any("runs in our own workflow" in line for line in judgement.lines)
        )

    def test_undeclared_removal_is_drift_naming_the_job(self):
        judgement = self.judge(FRESH, drop_job(FRESH, "beta"), [])
        self.assertEqual(judgement.status, "FAIL")
        self.assertEqual(judgement.error, "workflow-stale")
        self.assertTrue(
            any("stands in: job beta" in line for line in judgement.lines)
        )

    def test_declared_addition_passes(self):
        deviation = Deviation("own-job", "added", "a job of our own")
        judgement = self.judge(FRESH, FRESH + "\n" + JOB_OWN, [deviation])
        self.assertEqual(judgement.status, "PASS")
        self.assertEqual(judgement.in_effect, [deviation])

    def test_undeclared_addition_is_drift_naming_the_job(self):
        judgement = self.judge(FRESH, FRESH + "\n" + JOB_OWN, [])
        self.assertEqual(judgement.status, "FAIL")
        self.assertTrue(
            any("job own-job" in line for line in judgement.lines)
        )

    def test_declared_removal_with_other_drift_names_the_other_job(self):
        deviation = Deviation("beta", "removed", "runs in our own workflow")
        edited = drop_job(FRESH, "beta").replace("echo alpha", "echo changed")
        judgement = self.judge(FRESH, edited, [deviation])
        self.assertEqual(judgement.status, "FAIL")
        self.assertEqual(judgement.error, "workflow-stale")
        self.assertTrue(
            any("stands in: job alpha" in line for line in judgement.lines)
        )
        self.assertFalse(
            any("stands in: job beta" in line for line in judgement.lines)
        )

    def test_removed_job_the_render_no_longer_emits_is_stale(self):
        deviation = Deviation("gamma", "removed", "we dropped it")
        judgement = self.judge(FRESH, FRESH, [deviation])
        self.assertEqual(judgement.status, "FAIL")
        self.assertEqual(judgement.error, "deviation-stale")
        self.assertTrue(
            any("no longer stands" in line for line in judgement.lines)
        )

    def test_removed_job_standing_in_the_file_is_not_in_effect(self):
        deviation = Deviation("beta", "removed", "we dropped it")
        judgement = self.judge(FRESH, FRESH, [deviation])
        self.assertEqual(judgement.status, "FAIL")
        self.assertEqual(judgement.error, "deviation-stale")
        self.assertTrue(
            any("not in effect" in line for line in judgement.lines)
        )

    def test_added_job_the_render_now_emits_is_stale(self):
        deviation = Deviation("beta", "added", "a job of our own")
        judgement = self.judge(FRESH, FRESH, [deviation])
        self.assertEqual(judgement.status, "FAIL")
        self.assertEqual(judgement.error, "deviation-stale")
        self.assertTrue(
            any("premise is gone" in line for line in judgement.lines)
        )

    def test_added_job_absent_from_the_file_is_not_in_effect(self):
        deviation = Deviation("own-job", "added", "a job of our own")
        judgement = self.judge(FRESH, FRESH, [deviation])
        self.assertEqual(judgement.status, "FAIL")
        self.assertEqual(judgement.error, "deviation-stale")
        self.assertTrue(
            any("not in effect" in line for line in judgement.lines)
        )

    def test_head_difference_is_named(self):
        deviation = Deviation("beta", "removed", "runs in our own workflow")
        edited = drop_job(FRESH, "beta").replace(
            "name: GameRight checks", "name: Our checks"
        )
        judgement = self.judge(FRESH, edited, [deviation])
        self.assertEqual(judgement.status, "FAIL")
        self.assertTrue(
            any("the text before its jobs" in line for line in judgement.lines)
        )

    def test_comment_difference_is_named(self):
        deviation = Deviation("beta", "removed", "runs in our own workflow")
        edited = drop_job(FRESH, "beta").replace(
            "a standing note", "an edited note"
        )
        judgement = self.judge(FRESH, edited, [deviation])
        self.assertEqual(judgement.status, "FAIL")
        self.assertTrue(
            any(
                "the comment text between its jobs" in line
                for line in judgement.lines
            )
        )

    def test_unreadable_jobs_section_refuses(self):
        deviation = Deviation("beta", "removed", "runs in our own workflow")
        judgement = self.judge(FRESH, "name: no jobs here\n", [deviation])
        self.assertEqual(judgement.status, "FAIL")
        self.assertEqual(judgement.error, "deviation-unreadable")


class DeviatedRenderTests(unittest.TestCase):
    """Issue #1412: the render side of the declarations —
    the text the workflows regeneration writes and holds
    a deviated tree to."""

    def test_declared_removal_renders_without_the_job(self):
        deviation = Deviation("beta", "removed", "runs in our own workflow")
        text, stale = deviated_render(
            WORKFLOW_REL, FRESH, drop_job(FRESH, "beta"), [deviation]
        )
        self.assertEqual(stale, [])
        self.assertEqual(text, HEAD + JOB_ALPHA + "\n" + COMMENT)

    def test_declared_removal_renders_over_a_restored_job(self):
        # The write path's office: a removed job standing
        # in the installed file is not stale for the
        # render — writing the deviated render removes it,
        # rather than the undeviated pair restoring the
        # rest around it.
        deviation = Deviation("beta", "removed", "runs in our own workflow")
        text, stale = deviated_render(WORKFLOW_REL, FRESH, FRESH, [deviation])
        self.assertEqual(stale, [])
        self.assertEqual(text, HEAD + JOB_ALPHA + "\n" + COMMENT)

    def test_declared_addition_carries_the_installed_block(self):
        deviation = Deviation("own-job", "added", "a job of our own")
        existing = FRESH + "\n" + JOB_OWN
        text, stale = deviated_render(
            WORKFLOW_REL, FRESH, existing, [deviation]
        )
        self.assertEqual(stale, [])
        self.assertEqual(text, existing)

    def test_removed_job_the_render_dropped_is_stale(self):
        deviation = Deviation("gamma", "removed", "we dropped it")
        text, stale = deviated_render(WORKFLOW_REL, FRESH, FRESH, [deviation])
        self.assertIsNone(text)
        self.assertTrue(any("no longer stands" in line for line in stale))

    def test_added_job_the_render_now_emits_is_stale(self):
        deviation = Deviation("beta", "added", "a job of our own")
        text, stale = deviated_render(WORKFLOW_REL, FRESH, FRESH, [deviation])
        self.assertIsNone(text)
        self.assertTrue(any("premise is gone" in line for line in stale))

    def test_added_job_absent_from_the_file_is_stale(self):
        deviation = Deviation("own-job", "added", "a job of our own")
        text, stale = deviated_render(WORKFLOW_REL, FRESH, FRESH, [deviation])
        self.assertIsNone(text)
        self.assertTrue(any("not in effect" in line for line in stale))

    def test_unreadable_installed_file_refuses(self):
        deviation = Deviation("beta", "removed", "runs in our own workflow")
        text, stale = deviated_render(
            WORKFLOW_REL, FRESH, "name: no jobs here\n", [deviation]
        )
        self.assertIsNone(text)
        self.assertTrue(
            any("no readable jobs section" in line for line in stale)
        )
