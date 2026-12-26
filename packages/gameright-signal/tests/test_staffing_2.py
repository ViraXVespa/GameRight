from __future__ import annotations
from staffingkit import *  # noqa: F401,F403
import unittest
from gameright.signal.envelope import make_event  # noqa: E402
from gameright.signal.sources import CommentRecord, FixtureGitHub, IssueRecord  # noqa: E402
from gameright.signal.staffing import (  # noqa: E402
    DEFAULT_HOLD_SECONDS, buildable_heads, evaluate, issue_claimed,
    open_members, parse_pools,
)
from staffingkit import DD, POOLS, R, T0, board, finished, started, started_readonly


class ReadOnlyTests(unittest.TestCase):
    """The read-only class (#1453): a worker whose started
    event carries the standing stands in the fold — present,
    and named — and outside the counted set the pool's order
    judges. The Author's policy (2026-12-10) as the
    comparison reads it."""

    def test_the_fold_marks_the_standing(self):
        members = open_members(
            [started("w1", T0), started_readonly("ro1", T0)], POOLS[0])
        self.assertEqual(sorted(members), ["ro1", "w1"])
        self.assertFalse(members["w1"]["readonly"])
        self.assertTrue(members["ro1"]["readonly"])

    def test_presence_does_not_count_toward_the_order(self):
        # Order 5: four counted workers and one read-only
        # worker stand open, with buildable heads unstaffed.
        # A fold that counted presence would read 5 of 5 and
        # stay silent; the comparison reads 4 counted, holds,
        # and fires — naming the read-only worker as present,
        # not counted.
        gh = board()
        workers = [started(f"w{n}", T0) for n in range(1, 5)]
        workers.append(started_readonly("ro1", T0))
        state: dict = {}
        report, state = evaluate(POOLS, workers, gh, state, T0)
        reading = report.readings[0]
        self.assertEqual(reading.open_count, 4)
        self.assertEqual(reading.readonly_count, 1)
        self.assertEqual(reading.action, "holding")
        report, state = evaluate(POOLS, workers, gh, state,
                                 T0 + DEFAULT_HOLD_SECONDS)
        reading = report.readings[0]
        self.assertEqual(reading.action, "fired")
        event = report.events[0]
        self.assertEqual(event.refs["open"], 4)
        self.assertEqual(event.refs["readonly"], 1)
        self.assertIn("1 read-only present, not counted", event.summary)
        self.assertTrue(all(s.summary == event.summary for s in report.signals))

    def test_counted_workers_at_order_stay_silent_with_readonly_present(self):
        gh = board()
        workers = [started(f"w{n}", T0) for n in range(1, 6)]
        workers.append(started_readonly("ro1", T0))
        state: dict = {}
        for at in (T0, T0 + DEFAULT_HOLD_SECONDS, T0 + 5 * DEFAULT_HOLD_SECONDS):
            report, state = evaluate(POOLS, workers, gh, state, at)
            self.assertEqual(report.readings[0].open_count, 5)
            self.assertEqual(report.readings[0].readonly_count, 1)
            self.assertEqual(report.readings[0].action, "silent")
            self.assertEqual(report.events, [])

    def test_a_finished_readonly_worker_leaves_the_fold(self):
        workers = [started_readonly("ro1", T0), finished("ro1", T0 + 5)]
        self.assertEqual(open_members(workers, POOLS[0]), {})

    def test_a_gpu_job_carries_no_readonly_standing(self):
        # The queue fact (#1453's restated bound): the class is
        # a worker-lifecycle form; a gpu pool's member is a
        # queue job, and a stray ref changes nothing in the
        # lane's count.
        pools = parse_pools([
            {"name": "GPU", "desk": "DepthDriver HQ", "repos": [DD],
             "order": 1, "member": "gpu", "hold_seconds": 0}])
        event = make_event(
            "gpu.job_started", occurred_at=T0, observed_at=T0,
            provenance="observed", source_key="test:gpu:j1",
            ingress="gpu-queue", sub_contact="DepthDriver HQ",
            refs={"job_id": "j1", "readonly": True}, summary="job")
        members = open_members([event], pools[0])
        self.assertFalse(members["j1"]["readonly"])


class PoolRecordTests(unittest.TestCase):
    """The pools record: read from the record, defects named."""

    def test_defaults_and_overrides(self):
        pools = parse_pools([{"name": "P", "desk": "D", "repos": [R], "order": 3,
                              "hold_seconds": 60, "member": "gpu"}])
        self.assertEqual(pools[0].hold_seconds, 60.0)
        self.assertEqual(pools[0].member, "gpu")
        self.assertEqual(POOLS[0].hold_seconds, DEFAULT_HOLD_SECONDS)
        self.assertEqual(POOLS[0].member, "worker")

    def test_defects_raise_and_name_themselves(self):
        for record in (
            [],
            [{"desk": "D", "repos": [R], "order": 1}],
            [{"name": "P", "repos": [R], "order": 1}],
            [{"name": "P", "desk": "D", "repos": [], "order": 1}],
            [{"name": "P", "desk": "D", "repos": [R], "order": 0}],
            [{"name": "P", "desk": "D", "repos": [R], "order": 1, "member": "hovercraft"}],
            [{"name": "P", "desk": "D", "repos": [R], "order": 1},
             {"name": "P", "desk": "D", "repos": [R], "order": 2}],
        ):
            with self.assertRaises(ValueError, msg=f"record {record!r} must refuse"):
                parse_pools(record)


class GpuPoolTests(unittest.TestCase):
    """The gpu member kind: the lane's open set folds the job
    lifecycle by job id."""

    GPU_POOLS = parse_pools([
        {"name": "DepthDriver GPU", "desk": "DepthDriver HQ", "repos": [DD],
         "order": 1, "member": "gpu", "hold_seconds": 0},
    ])

    def _job(self, type_: str, job: str, at: float):
        return make_event(
            type_, occurred_at=at, observed_at=at, provenance="observed",
            source_key=f"test:gpu:{job}:{at}", ingress="gpu-queue",
            sub_contact="DepthDriver HQ", refs={"job_id": job}, summary="job",
        )

    def test_idle_lane_with_buildable_work_fires(self):
        gh = FixtureGitHub(now=T0)
        gh.add_issue(IssueRecord(repo=DD, number=42, title="gpu work", state="open",
                                 labels=("needs:gpu",)))
        report, _state = evaluate(self.GPU_POOLS, [], gh, {}, T0)
        self.assertEqual(report.readings[0].open_count, 0)
        self.assertEqual(report.readings[0].action, "fired")
        self.assertEqual(report.events[0].refs["heads"], [f"{DD}#42"])

    def test_a_running_job_is_the_open_set(self):
        events = [self._job("gpu.job_started", "j1", T0)]
        members = open_members(events, self.GPU_POOLS[0])
        self.assertEqual(sorted(members), ["j1"])
        events.append(self._job("gpu.job_finished", "j1", T0 + 5))
        self.assertEqual(open_members(events, self.GPU_POOLS[0]), {})


class AssignmentFormClaimedTests(unittest.TestCase):
    """The claimed read on an assignment-form board (issue
    #1460): the assignment field is the hold; labels and
    claim comments are not read there, and the holder's
    identity is the journal's fact, never this reader's."""

    def test_an_assignee_standing_is_claimed(self):
        issue = IssueRecord(repo=R, number=7, title="held", state="open",
                            assignees=("acme",))
        self.assertTrue(issue_claimed(issue, "assignment"))

    def test_no_assignee_is_unclaimed_even_with_a_claim_comment(self):
        claim = CommentRecord(
            id="1", author="someone", body="/claim\nAgent: seat\n",
            created_at=T0, updated_at=T0)
        issue = IssueRecord(repo=R, number=7, title="open", state="open",
                            comments=(claim,))
        self.assertFalse(issue_claimed(issue, "assignment"))

    def test_the_comment_form_still_reads_the_comment(self):
        claim = CommentRecord(
            id="1", author="someone", body="/claim\nAgent: seat\n",
            created_at=T0, updated_at=T0)
        issue = IssueRecord(repo=R, number=7, title="open", state="open",
                            comments=(claim,))
        self.assertTrue(issue_claimed(issue))
        self.assertFalse(issue_claimed(issue, "assignment"))

    def test_buildable_heads_skip_assigned_issues_on_assignment_boards(self):
        gh = board(0)
        gh.add_issue(IssueRecord(repo=R, number=201, title="held",
                                 state="open", assignees=("acme",)))
        gh.add_issue(IssueRecord(repo=R, number=202, title="free",
                                 state="open"))
        heads = buildable_heads(gh, POOLS[0], set(), {R: "assignment"})
        self.assertEqual([h.number for h in heads], [202])
        # Under the comment form the same assigned issue is a
        # buildable head: the forms are different grammars.
        heads = buildable_heads(gh, POOLS[0], set())
        self.assertEqual([h.number for h in heads], [201, 202])


if __name__ == "__main__":
    unittest.main()
