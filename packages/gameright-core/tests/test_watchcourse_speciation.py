from __future__ import annotations
from watchcoursekit import *  # noqa: F401,F403
import json
import unittest
from types import SimpleNamespace
from unittest import mock
from gameright.core import watchact, watchcourse, watchverdict
from watchcoursekit import BASELINES_LINES, CATALOGS_BLOCK, DEFECT_BLOCK, PR, REPO


class SpeciationTests(unittest.TestCase):
    def test_baselines_refusal_lines_speciate_as_banking(self):
        read = watchcourse.speciate_check("prove", BASELINES_LINES)
        self.assertIsNone(read["stop"])
        self.assertEqual(read["species"], "baseline banking")

    def test_catalogs_block_speciates_and_names_the_test(self):
        read = watchcourse.speciate_check("tests", CATALOGS_BLOCK)
        self.assertIsNone(read["stop"])
        self.assertIn("stale generated surface", read["species"])
        self.assertEqual(
            read["tests"],
            ["test_prove.CatalogsTests.test_gameright_own_tree_passes_catalogs"],
        )

    def test_defect_block_stops_as_real_defect(self):
        read = watchcourse.speciate_check("tests", DEFECT_BLOCK)
        self.assertEqual(read["stop"], "real defect")
        self.assertIn("False is not true", read["lines"][0])

    def test_failed_case_stops_as_real_defect(self):
        read = watchcourse.speciate_check(
            "prove", ["case design/x.md: FAIL (a broken reference)"]
        )
        self.assertEqual(read["stop"], "real defect")

    def test_unbaselined_debt_is_not_a_tell(self):
        read = watchcourse.speciate_check(
            "prove",
            ["problem: docs/new.md stands in no baseline record (NEW)"],
        )
        self.assertEqual(read["stop"], "real defect")

    def test_no_failure_ground_is_indeterminate(self):
        read = watchcourse.speciate_check(
            "prove",
            ["Process completed with exit code 1.", "SUITE FAIL: gameright-prove"],
        )
        self.assertEqual(read["stop"], "indeterminate")

    def test_one_untold_failure_line_stops_the_check(self):
        read = watchcourse.speciate_check(
            "generated",
            [
                "problem: docs/a.md would rise against its banked size: "
                "baselines only ever move down.",
                "problem: the showcase render failed: its template "
                "stands missing from the tree",
            ],
        )
        self.assertEqual(read["stop"], "real defect")

    def test_speciate_stops_at_the_first_unspeciated_check(self):
        speciated, stop = watchcourse.speciate([
            {"name": "prove", "lines": BASELINES_LINES},
            {"name": "tests", "lines": DEFECT_BLOCK},
        ])
        self.assertIsNone(speciated)
        self.assertEqual(stop["check"], "tests")
        self.assertEqual(stop["species"], "real defect")


class TransitionTests(unittest.TestCase):
    def setUp(self):
        self.state = watchverdict.new_state()
        self.entry = watchverdict.register(self.state, REPO, PR, "desk", "feature")
        self.sha = "a" * 40
        fired = watchverdict.apply_check_runs(
            self.state, REPO, PR,
            {"check_runs": [
                {"name": "prove", "status": "completed",
                 "conclusion": "failure", "head_sha": self.sha},
            ]},
        )
        self.assertEqual([e["verdict"] for e in fired], ["red"])

    def test_no_read_no_transition(self):
        events = watchverdict._stale_course_transition(
            self.state, self.entry, self.sha, "reconcile-course", None
        )
        self.assertEqual(events, [])

    def test_read_fires_once_and_names_the_speciation(self):
        watchverdict.note_stale_course(
            self.state, REPO, PR, self.sha,
            [{"name": "prove", "species": "baseline banking", "tests": []}],
        )
        events = watchverdict._stale_course_transition(
            self.state, self.entry, self.sha, "reconcile-course", None
        )
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["transition"], watchverdict.STALE_COURSE)
        self.assertEqual(events[0]["failing"][0]["species"], "baseline banking")
        again = watchverdict._stale_course_transition(
            self.state, self.entry, self.sha, "reconcile-course", None
        )
        self.assertEqual(again, [])

    def test_reconciled_head_is_excluded(self):
        watchverdict.note_stale_course(
            self.state, REPO, PR, self.sha,
            [{"name": "prove", "species": "baseline banking", "tests": []}],
        )
        watchverdict.note_reconciled(self.state, REPO, PR, self.sha)
        events = watchverdict._stale_course_transition(
            self.state, self.entry, self.sha, "reconcile-course", None
        )
        self.assertEqual(events, [])


class BoardReadTests(unittest.TestCase):
    def test_job_log_read_carries_the_escape_sequences_flag(self):
        calls: list[list[str]] = []

        def fake_run(argv, **kwargs):
            calls.append(argv)
            path = argv[-1]
            if "/pulls/" in path:
                payload = {"head": {"sha": "b" * 40, "ref": "feature"},
                           "base": {"ref": "main", "sha": "c" * 40},
                           "mergeable": True, "mergeable_state": "clean"}
                return SimpleNamespace(
                    returncode=0, stdout=json.dumps(payload), stderr="")
            if "check-runs?per_page" in path:
                payload = {"check_runs": [{
                    "id": 5, "name": "prove", "status": "completed",
                    "conclusion": "failure", "head_sha": "b" * 40,
                    "details_url": "https://example/job/77",
                }]}
                return SimpleNamespace(
                    returncode=0, stdout=json.dumps(payload), stderr="")
            if path.endswith("/annotations"):
                return SimpleNamespace(
                    returncode=0, stdout="[]", stderr="")
            return SimpleNamespace(
                returncode=0,
                stdout="problem: x would rise: baselines only ever move down\n",
                stderr="")

        with mock.patch.object(watchcourse.subprocess, "run", fake_run):
            read = watchcourse.default_board(REPO, PR)
        self.assertEqual(read["failing"][0]["name"], "prove")
        self.assertTrue(any("move down" in line
                            for line in read["failing"][0]["lines"]))
        log_calls = [c for c in calls if any("/logs" in part for part in c)]
        self.assertEqual(len(log_calls), 1)
        self.assertIn("--allow-escape-sequences", log_calls[0])
