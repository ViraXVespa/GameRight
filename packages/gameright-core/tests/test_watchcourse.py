"""Tests for the stale-PR merge-up and regeneration
course (watchcourse, issue #1929): the speciation
read judged on specimen lines in the standing tools'
own vocabularies — including the PR #1863 specimen's
shape, four checks red at once, every one staleness
in its ground — and the course end to end over real
local git trees in the reconcile act's fixture form:
a staleness-alone PR carried to a regenerated,
re-banked head; a defect red stopped before any git
act; a true conflict stopped at the act's flag; a
re-proof defect stopped before the push. The board
read is a seam returning canned reads; no live GitHub
anywhere."""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from gameright.core import watchact, watchcourse, watchverdict

REPO = "example/repo"
PR = 9
BASELINE = '[{"path": "docs/a.md", "bytes": %d, "raises": []}]\n'

BASELINES_LINES = [
    "2026-12-24T00:00:00.0000000Z problem: docs/prove.md would rise from 78,888 to 81,110 "
    "bytes against its banked 78,888: baselines only ever move down. The remedy is a "
    "recorded raise.",
    "2026-12-24T00:00:01.0000000Z RESULT FAIL baselines=1 landing_with=HEAD defect=1",
    "Process completed with exit code 1.",
]

CATALOGS_BLOCK = [
    "======================================================================",
    "FAIL: test_gameright_own_tree_passes_catalogs (test_prove.CatalogsTests.test_gameright_own_tree_passes_catalogs)",
    "----------------------------------------------------------------------",
    "Traceback (most recent call last):",
    '  File "test_prove.py", line 10, in test_gameright_own_tree_passes_catalogs',
    "    self.assertEqual(outcome, 'PASS')",
    "AssertionError: 'FAIL' != 'PASS'",
    " : ['catalogs: the generated catalogs stand against the command registry', "
    "\"generated/mcp_tools.json is stale against the registry this check runs on — "
    "derived content: the landing regeneration in gameright setup generate "
    "regenerates it\", 'FAIL\\tjobs index carries no row for gameright signal "
    "assignment-record', '2 stale generated files']",
    "",
    "----------------------------------------------------------------------",
    "Ran 412 tests in 12.345s",
    "",
    "FAILED (failures=1)",
]

DEFECT_BLOCK = [
    "======================================================================",
    "FAIL: test_the_thing_holds (test_core.ThingTests.test_the_thing_holds)",
    "----------------------------------------------------------------------",
    "Traceback (most recent call last):",
    '  File "test_core.py", line 22, in test_the_thing_holds',
    "    self.assertTrue(holds)",
    "AssertionError: False is not true",
    "",
    "----------------------------------------------------------------------",
    "Ran 3 tests in 0.100s",
    "",
    "FAILED (failures=1)",
]


def _git(cwd, *args):
    proc = subprocess.run(
        ["git", "-C", str(cwd), *args], capture_output=True, text=True
    )
    if proc.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {proc.stderr}")
    return proc.stdout.strip()


def _write(root, rel, text):
    target = Path(root) / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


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


class CourseFixture(unittest.TestCase):
    """A repo whose main moves under a red PR branch:
    the sibling landing banks its own baseline growth
    over the growth the branch banked."""

    conflict = False

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="watchcourse-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.remote = self.tmp / "remote.git"
        subprocess.run(
            ["git", "init", "--bare", "-b", "main", str(self.remote)],
            check=True, capture_output=True,
        )
        seed = self.tmp / "seed"
        subprocess.run(
            ["git", "init", "-b", "main", str(seed)],
            check=True, capture_output=True,
        )
        self._ident(seed)
        _git(seed, "remote", "add", "origin", str(self.remote))
        _write(seed, "design/docs-baseline.json", BASELINE % 10)
        _write(seed, "docs/a.md", "a\n")
        _write(seed, "src.txt", "one\ntwo\nthree\n")
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "seed")
        _git(seed, "push", "origin", "main")
        _git(seed, "checkout", "-b", "feature")
        _write(seed, "design/docs-baseline.json", BASELINE % 20)
        if self.conflict:
            _write(seed, "src.txt", "one\nTWO-FEATURE\nthree\n")
        else:
            _write(seed, "feature.txt", "the feature\n")
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "the feature")
        _git(seed, "push", "origin", "feature")
        self.feature_sha = _git(seed, "rev-parse", "HEAD")
        _git(seed, "checkout", "main")
        _write(seed, "design/docs-baseline.json", BASELINE % 15)
        if self.conflict:
            _write(seed, "src.txt", "one\nTWO-MAIN\nthree\n")
        else:
            _write(seed, "main.txt", "the sibling landing\n")
        _git(seed, "add", "-A")
        _git(seed, "commit", "-m", "the sibling landing")
        _git(seed, "push", "origin", "main")
        self.main_sha = _git(seed, "rev-parse", "HEAD")
        self.work = self.tmp / "work"
        subprocess.run(
            ["git", "clone", str(self.remote), str(self.work)],
            check=True, capture_output=True,
        )
        self._ident(self.work)
        _git(self.work, "checkout", "feature")
        self.state = watchverdict.new_state()
        self.entry = watchverdict.register(self.state, REPO, PR, "desk", "feature")
        self.records: list[str] = []
        self.pr_obj = {
            "number": PR,
            "mergeable": True,
            "mergeable_state": "clean",
            "head": {"ref": "feature", "sha": self.feature_sha},
            "base": {"ref": "main", "sha": self.main_sha},
        }

    def _ident(self, repo):
        _git(repo, "config", "user.email", "watch-test@example.com")
        _git(repo, "config", "user.name", "Watch Test")

    def _record(self, repo, pr, text):
        self.records.append(text)
        return True

    def _rederive_ok(self, checkout, landing_with=None):
        _write(checkout, "design/docs-baseline.json", BASELINE % 20)
        return ["design/docs-baseline.json"], [], None

    def _reprove_ok(self, checkout, base_ref, failing):
        return True, []

    def _act(self, state, entry, *, pr_read, checkout, record, reprove, now):
        return watchact.reconcile_act(
            state, entry,
            pr_read=pr_read, checkout=checkout, record=record,
            reprove=reprove if reprove is not None else self._reprove_ok,
            now=now,
            rederive=self._rederive_ok,
            regenerate=lambda c: ([], None),
            verify=lambda c: (True, [], None),
        )

    def _board(self, failing):
        runs = [
            {"name": check["name"], "status": "completed",
             "conclusion": "failure", "head_sha": self.feature_sha}
            for check in failing
        ]
        runs.append(
            {"name": "lint", "status": "completed",
             "conclusion": "success", "head_sha": self.feature_sha}
        )
        return lambda repo, pr: {
            "pr": self.pr_obj, "runs": runs, "failing": failing,
        }

    def _remote_head(self, ref):
        return _git(self.work, "ls-remote", "origin", ref).split()[0]

    def course(self, failing, **overrides):
        kwargs = {
            "board": self._board(failing),
            "checkout": self.work,
            "record": self._record,
            "act": self._act,
        }
        kwargs.update(overrides)
        return watchcourse.run_course(self.state, self.entry, **kwargs)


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
