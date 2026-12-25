from statusprsweepkit import *  # noqa: F401,F403
import unittest
from datetime import datetime, timedelta, timezone
from gameright.core import definitions, statusprsweep
from statusprsweepkit import FakeGh, NOW, commit, green_runs, make_pr, run, stamp, sweep


class CureAxisTests(unittest.TestCase):
    def test_a_conflicted_stale_head_is_named_cure_ready(self):
        gh = FakeGh([make_pr(mergeable_state="dirty")],
                    commits={"abc1234": commit(age_minutes=90)}, runs={"abc1234": green_runs(3)})
        outcome = sweep(gh).sweep()
        self.assertEqual(outcome, [(7, "cure-ready")])
        self.assertIn("gr-pr-sweep:cure", gh.posted[0][1])
        self.assertEqual(gh.added, [(7, "cure-ready")])

    def test_a_conflicted_but_moving_head_is_not_named(self):
        gh = FakeGh([make_pr(mergeable_state="dirty")],
                    commits={"abc1234": commit(age_minutes=10)}, runs={"abc1234": green_runs(3)})
        self.assertEqual(sweep(gh).sweep(), [(7, "clean")])

    def test_a_settled_red_unmoved_head_is_named_cure_ready(self):
        # Issue #1009's specimen, in fixture form: the
        # head verifies — settled and red — and has not
        # moved past the cure window. No block stands
        # (the head can verify itself); the cure naming
        # carries the standing failures by name.
        runs = [run("prove", conclusion="failure", age_minutes=80),
                run("tests", conclusion="success", age_minutes=80)]
        gh = FakeGh([make_pr()], commits={"abc1234": commit(age_minutes=90)},
                    runs={"abc1234": runs})
        outcome = sweep(gh).sweep()
        self.assertEqual(outcome, [(7, "cure-ready")])
        self.assertEqual(len(gh.posted), 1)
        self.assertIn("gr-pr-sweep:cure", gh.posted[0][1])
        self.assertIn("settled check runs stand **red**", gh.posted[0][1])
        self.assertIn("`prove`", gh.posted[0][1])
        self.assertEqual(gh.added, [(7, "cure-ready")])

    def test_a_settled_red_but_moving_head_is_not_named(self):
        runs = [run("prove", conclusion="failure", age_minutes=5),
                run("tests", conclusion="success", age_minutes=5)]
        gh = FakeGh([make_pr()], commits={"abc1234": commit(age_minutes=10)},
                    runs={"abc1234": runs})
        self.assertEqual(sweep(gh).sweep(), [(7, "clean")])
        self.assertEqual(gh.posted, [])
        self.assertEqual(gh.added, [])

    def test_an_unsettled_head_is_a_wait_not_a_red_stall(self):
        # A settled failure beside a run still in flight
        # reads unsettled under the union verdict — a
        # wait, not a colour — so no stall is named over
        # it however old the head stands.
        runs = [run("prove", conclusion="failure", age_minutes=80),
                run("tests", conclusion=None, status="in_progress",
                    age_minutes=80)]
        gh = FakeGh([make_pr()], commits={"abc1234": commit(age_minutes=90)},
                    runs={"abc1234": runs})
        self.assertEqual(sweep(gh).sweep(), [(7, "clean")])
        self.assertEqual(gh.posted, [])

    def test_a_red_head_that_moves_lifts_the_cure_naming(self):
        cure = {"user": {"type": "Bot"},
                "body": statusprsweep.marker("cure", head="old5678",
                                             moved=stamp(NOW - timedelta(hours=3)))}
        runs = [run("prove", conclusion="failure", age_minutes=5)]
        gh = FakeGh([make_pr(labels=("cure-ready",))],
                    commits={"abc1234": commit(age_minutes=5)},
                    runs={"abc1234": runs},
                    comments={7: [cure]})
        self.assertEqual(sweep(gh).sweep(), [(7, "cure-lifted")])
        self.assertEqual(gh.removed, [(7, "cure-ready")])

    def test_a_moved_head_lifts_the_cure_naming(self):
        cure = {"user": {"type": "Bot"},
                "body": statusprsweep.marker("cure", head="old5678",
                                             moved=stamp(NOW - timedelta(hours=3)))}
        gh = FakeGh([make_pr(labels=("cure-ready",))],
                    commits={"abc1234": commit(age_minutes=5)}, runs={"abc1234": green_runs(3)},
                    comments={7: [cure]})
        self.assertEqual(sweep(gh).sweep(), [(7, "cure-lifted")])
        self.assertEqual(gh.removed, [(7, "cure-ready")])


class UnionVerdictTests(unittest.TestCase):
    """The dual-event shape (issue #865) driven through
    the sweep's own read path: one name standing in two
    check suites on one head, the suites disagreeing.
    The union verdict judges the failure and sets the
    green run aside — the sweep never reads such a head
    as green."""

    def standing_block(self):
        return {"user": {"type": "Bot"},
                "body": statusprsweep.marker("block", head="old5678")}

    def test_a_contested_head_holds_a_standing_block(self):
        # The pull_request suite's failure stands older;
        # the push suite's green run stands newer beside
        # it. The newest cluster alone would read green;
        # the union verdict judges the failure.
        runs = [
            run("tests", conclusion="failure", age_minutes=10,
                suite=101, run_id=1),
            run("tests", conclusion="success", age_minutes=9,
                suite=202, run_id=2),
        ]
        gh = FakeGh([make_pr(labels=("ci-suppressed",))],
                    commits={"abc1234": commit()}, runs={"abc1234": runs},
                    comments={7: [self.standing_block()]})
        # The block holds — the contested head never
        # lifts it — and the cure axis composes beside
        # it: the head also stands settled-red and
        # unmoved past the cure window (issue #1009),
        # so it is named cure-ready in the same pass.
        # The block itself is not reposted.
        self.assertEqual(sweep(gh).sweep(), [(7, "block-held+cure-ready")])
        self.assertEqual(len(gh.posted), 1)
        self.assertIn("gr-pr-sweep:cure", gh.posted[0][1])
        self.assertEqual(gh.removed, [])

    def test_a_contested_head_without_a_block_is_no_finding(self):
        # Red in motion is the merge gate's business:
        # the sweep posts nothing and labels nothing over
        # a head that verifies — even one that verifies
        # red — while the head is still moving (inside
        # the cure window). Standing red past that window
        # is the cure axis's stall (issue #1009), pinned
        # in CureAxisTests below.
        runs = [
            run("tests", conclusion="failure", age_minutes=10,
                suite=101, run_id=1),
            run("tests", conclusion="success", age_minutes=9,
                suite=202, run_id=2),
        ]
        gh = FakeGh([make_pr()], commits={"abc1234": commit(age_minutes=10)},
                    runs={"abc1234": runs})
        self.assertEqual(sweep(gh).sweep(), [(7, "clean")])
        self.assertEqual(gh.posted, [])
        self.assertEqual(gh.added, [])

    def test_an_unsettled_judged_run_beside_a_failure_is_a_wait(self):
        # Three suites disagree: a settled failure, a
        # judged run still in flight, and a green run
        # set aside. The verdict stands unsettled — a
        # wait, not a colour — and the block holds.
        runs = [
            run("tests", conclusion="failure", age_minutes=10,
                suite=101, run_id=1),
            run("tests", conclusion=None, status="in_progress",
                age_minutes=10, suite=202, run_id=2),
            run("tests", conclusion="success", age_minutes=9,
                suite=303, run_id=3),
        ]
        gh = FakeGh([make_pr(labels=("ci-suppressed",))],
                    commits={"abc1234": commit()}, runs={"abc1234": runs},
                    comments={7: [self.standing_block()]})
        self.assertEqual(sweep(gh).sweep(), [(7, "block-held")])
        self.assertEqual(gh.posted, [])
        self.assertEqual(gh.removed, [])

    def test_runs_still_in_flight_hold_a_standing_block(self):
        runs = [run("tests", conclusion=None, status="in_progress",
                    age_minutes=5, suite=101, run_id=1)]
        gh = FakeGh([make_pr(labels=("ci-suppressed",))],
                    commits={"abc1234": commit()}, runs={"abc1234": runs},
                    comments={7: [self.standing_block()]})
        self.assertEqual(sweep(gh).sweep(), [(7, "block-held")])
        self.assertEqual(gh.removed, [])

    def test_agreeing_suites_settled_green_lift_a_standing_block(self):
        runs = [
            run("tests", conclusion="success", age_minutes=10,
                suite=101, run_id=1),
            run("tests", conclusion="success", age_minutes=9,
                suite=202, run_id=2),
        ]
        gh = FakeGh([make_pr(labels=("ci-suppressed",))],
                    commits={"abc1234": commit()}, runs={"abc1234": runs},
                    comments={7: [self.standing_block()]})
        self.assertEqual(sweep(gh).sweep(), [(7, "lifted")])
        self.assertIn("gr-pr-sweep:lift", gh.posted[0][1])
        self.assertEqual(gh.removed, [(7, "ci-suppressed")])
