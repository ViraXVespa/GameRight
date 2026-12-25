from __future__ import annotations
from watchcoursekit import *  # noqa: F401,F403
import unittest
from gameright.core import watchact, watchcourse, watchverdict
from watchcoursekit import BASELINES_LINES, CATALOGS_BLOCK, CourseFixture, DEFECT_BLOCK, _git


class StalenessCourseTests(CourseFixture):
    def test_staleness_alone_is_carried_to_a_rebanked_head(self):
        events, outcome = self.course([
            {"name": "prove", "lines": BASELINES_LINES},
            {"name": "tests", "lines": CATALOGS_BLOCK},
        ])
        self.assertTrue(outcome["acted"], outcome)
        new_head = self._remote_head("feature")
        self.assertNotEqual(new_head, self.feature_sha)
        self.assertEqual(outcome["head"], new_head)
        transitions = [e["transition"] for e in events if "transition" in e]
        self.assertIn(watchverdict.STALE_COURSE, transitions)
        reconciled = [
            e for e in events if e.get("transition") == watchact.RECONCILED
        ]
        self.assertEqual(len(reconciled), 1)
        self.assertEqual(reconciled[0]["trigger"], watchverdict.STALE_COURSE)
        self.assertTrue(reconciled[0]["reproved"])
        self.assertEqual(len(self.records), 1)
        record = self.records[0]
        self.assertIn("stale-course transition", record)
        self.assertIn("prove (baseline banking)", record)
        self.assertIn("tests (stale generated surface)", record)
        self.assertIn("baselines re-derived at landing", record)
        self.assertIn("re-proved clean", record)

    def test_defect_red_stops_before_any_git_act(self):
        events, outcome = self.course([
            {"name": "prove", "lines": BASELINES_LINES},
            {"name": "tests", "lines": DEFECT_BLOCK},
        ])
        self.assertFalse(outcome["acted"])
        self.assertEqual(outcome["reason"], "speciation-stop")
        self.assertEqual(outcome["species"], "real defect")
        self.assertEqual(self._remote_head("feature"), self.feature_sha)
        self.assertEqual(_git(self.work, "rev-parse", "HEAD"), self.feature_sha)
        self.assertFalse(
            any(watchverdict.STALE_COURSE in key for key in self.state["fired"])
        )
        self.assertEqual(len(self.records), 1)
        self.assertIn("stopped before any act", self.records[0])
        self.assertIn("real defect", self.records[0])

    def test_reproof_defect_stops_before_the_push(self):
        def reprove_bad(checkout, base_ref, failing):
            return False, [
                "the re-proof's triage speciated: - check catalogs: "
                "FAIL — a real defect"
            ]

        events, outcome = self.course(
            [
                {"name": "prove", "lines": BASELINES_LINES},
                {"name": "tests", "lines": CATALOGS_BLOCK},
            ],
            reprove=reprove_bad,
        )
        self.assertFalse(outcome["acted"])
        self.assertEqual(outcome["flag"], watchverdict.FLAG_COURSE_DEFECT)
        self.assertEqual(self._remote_head("feature"), self.feature_sha)
        self.assertTrue(
            any("course-defect" in record or "stopped" in record
                for record in self.records)
        )


class ConflictCourseTests(CourseFixture):
    conflict = True

    def test_true_conflict_stops_at_the_act_flag(self):
        events, outcome = self.course([
            {"name": "prove", "lines": BASELINES_LINES},
        ])
        self.assertFalse(outcome["acted"])
        self.assertEqual(outcome["flag"], watchverdict.FLAG_CONTENT_CONFLICT)
        self.assertEqual(self._remote_head("feature"), self.feature_sha)
        self.assertTrue(
            any("content conflict" in record for record in self.records)
        )


if __name__ == "__main__":
    unittest.main()
