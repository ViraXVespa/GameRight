from statusprsweepkit import *  # noqa: F401,F403
import unittest
from gameright.core import definitions, statusprsweep
from statusprsweepkit import FakeGh, commit, directive_message, green_runs, make_pr, sweep


class BlockLegTests(unittest.TestCase):
    def test_zero_runs_past_grace_blocks_and_labels(self):
        gh = FakeGh([make_pr()], commits={"abc1234": commit(age_minutes=20)},
                    runs={"abc1234": []})
        self.assertEqual(sweep(gh).sweep(), [(7, "blocked")])
        self.assertEqual(len(gh.posted), 1)
        self.assertIn("gr-pr-sweep:block", gh.posted[0][1])
        self.assertEqual(gh.added, [(7, "ci-suppressed")])

    def test_zero_runs_within_grace_is_clean(self):
        gh = FakeGh([make_pr(age_minutes=5)], commits={"abc1234": commit(age_minutes=5)},
                    runs={"abc1234": []})
        self.assertEqual(sweep(gh).sweep(), [(7, "clean")])
        self.assertEqual(gh.posted, [])

    def test_a_draft_at_zero_runs_is_clean(self):
        gh = FakeGh([make_pr(draft=True)], commits={"abc1234": commit()}, runs={"abc1234": []})
        self.assertEqual(sweep(gh).sweep(), [(7, "clean")])

    def test_runs_present_is_clean(self):
        gh = FakeGh([make_pr()], commits={"abc1234": commit()}, runs={"abc1234": green_runs(9)})
        self.assertEqual(sweep(gh).sweep(), [(7, "clean")])

    def test_an_old_zero_runs_head_blocks_and_is_cure_ready(self):
        # The composed verdict: past grace and unmoved past the
        # cure window, both namings stand in one pass.
        gh = FakeGh([make_pr()], commits={"abc1234": commit()}, runs={"abc1234": []})
        self.assertEqual(sweep(gh).sweep(), [(7, "blocked+cure-ready")])

    def test_a_directive_blocks_even_with_runs(self):
        gh = FakeGh([make_pr()], commits={"abc1234": commit(directive_message())},
                    runs={"abc1234": green_runs(9)})
        self.assertEqual(sweep(gh).sweep(), [(7, "blocked")])
        self.assertIn("suppression directive", gh.posted[0][1])

    def test_a_standing_block_on_the_same_head_is_not_reposted(self):
        block = {"user": {"type": "Bot"},
                 "body": statusprsweep.marker("block", head="abc1234")}
        gh = FakeGh([make_pr(labels=("ci-suppressed",))],
                    commits={"abc1234": commit(age_minutes=20)}, runs={"abc1234": []},
                    comments={7: [block]})
        self.assertEqual(sweep(gh).sweep(), [(7, "already-blocked")])
        self.assertEqual(gh.posted, [])

    def test_a_clean_head_lifts_a_standing_block(self):
        block = {"user": {"type": "Bot"},
                 "body": statusprsweep.marker("block", head="old5678")}
        gh = FakeGh([make_pr(labels=("ci-suppressed",))],
                    commits={"abc1234": commit()}, runs={"abc1234": green_runs(4)},
                    comments={7: [block]})
        self.assertEqual(sweep(gh).sweep(), [(7, "lifted")])
        self.assertIn("gr-pr-sweep:lift", gh.posted[0][1])
        self.assertEqual(gh.removed, [(7, "ci-suppressed")])

    def test_a_label_without_the_sweeps_block_is_not_ours(self):
        gh = FakeGh([make_pr(labels=("ci-suppressed",))],
                    commits={"abc1234": commit()}, runs={"abc1234": green_runs(4)})
        self.assertEqual(sweep(gh).sweep(), [(7, "label-not-ours")])
        self.assertEqual(gh.posted, [])
        self.assertEqual(gh.removed, [])

    def test_a_marker_in_a_persons_comment_is_prose_not_state(self):
        quoted = {"user": {"login": "someone", "type": "User"},
                  "body": statusprsweep.marker("block", head="abc1234")}
        gh = FakeGh([make_pr()], commits={"abc1234": commit()}, runs={"abc1234": green_runs(4)},
                    comments={7: [quoted]})
        self.assertEqual(sweep(gh).sweep(), [(7, "clean")])

    def test_dry_run_changes_nothing(self):
        gh = FakeGh([make_pr()], commits={"abc1234": commit(age_minutes=20)},
                    runs={"abc1234": []})
        self.assertEqual(sweep(gh).sweep(dry_run=True), [(7, "blocked")])
        self.assertEqual(gh.posted, [])
        self.assertEqual(gh.added, [])
