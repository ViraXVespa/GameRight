from __future__ import annotations
from mergeregenkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.signal.envelope import make_event  # noqa: E402
from gameright.signal.journal import SqliteJournal  # noqa: E402
from gameright.signal.mergeregen import (  # noqa: E402
    CURRENT, FAILED, RENDERED, MergeFire, PrFact, RegenTarget,
    actuate, fire_key, outcome_event, parse_targets, plan_fires,
    run_regen,
)
from mergeregenkit import R, _outcome, merged_event


class ParseTargetsTests(unittest.TestCase):
    def test_a_full_record_parses(self):
        targets = parse_targets({R: {
            "branches": ["main"], "checkout": "/tmp/co",
            "remote": "git@example.invalid:x.git",
            "identity_name": "Render", "identity_email": "r@x"}})
        target = targets[R]
        self.assertEqual(target.branches, ("main",))
        self.assertEqual(target.checkout, "/tmp/co")
        self.assertEqual(target.identity_name, "Render")

    def test_defaults_stand(self):
        target = parse_targets({R: {"checkout": "/tmp/co"}})[R]
        self.assertEqual(target.branches, ("main",))
        self.assertEqual(target.remote,
                         f"https://github.com/{R}.git")

    def test_an_empty_record_refuses(self):
        with self.assertRaises(ValueError):
            parse_targets({})

    def test_a_target_without_a_checkout_refuses(self):
        with self.assertRaises(ValueError) as caught:
            parse_targets({R: {"branches": ["main"]}})
        self.assertIn("no checkout", str(caught.exception))

    def test_a_repo_outside_the_board_form_refuses(self):
        with self.assertRaises(ValueError):
            parse_targets({"no-slash": {"checkout": "/tmp/co"}})


class PlanFiresTests(unittest.TestCase):
    def setUp(self):
        self.targets = parse_targets({R: {"checkout": "/tmp/co"}})

    def test_fires_derive_in_order(self):
        events = [(1, merged_event(7)), (2, merged_event(9))]
        fires, outcomes = plan_fires(events, self.targets)
        self.assertEqual([f.pr for f in fires], [7, 9])
        self.assertEqual(outcomes, {})

    def test_an_outcome_in_the_window_discharges_its_fire(self):
        fire = MergeFire(seq=1, repo=R, pr=7, occurred_at=1000.0)
        outcome = outcome_event(fire, _outcome(CURRENT), 1001.0)
        fires, outcomes = plan_fires(
            [(1, merged_event(7)), (2, outcome)], self.targets)
        self.assertEqual(fires, [])
        self.assertEqual(list(outcomes), [fire_key(R, 7)])

    def test_an_unconfigured_repo_fires_nothing(self):
        other = make_event(
            "pr.merged", occurred_at=1.0, observed_at=1.0,
            provenance="observed", source_key="github:X/Y:pr:1:m",
            ingress="github-poll", repo="X/Y", refs={"pr": 1},
            summary="merged")
        fires, _ = plan_fires([(1, other)], self.targets)
        self.assertEqual(fires, [])

    def test_other_event_types_are_not_fires(self):
        opened = make_event(
            "pr.opened", occurred_at=1.0, observed_at=1.0,
            provenance="observed", source_key="github:R:pr:1:o",
            ingress="github-poll", repo=R, refs={"pr": 1},
            summary="opened")
        fires, _ = plan_fires([(1, opened)], self.targets)
        self.assertEqual(fires, [])


class OutcomeEventTests(unittest.TestCase):
    def test_the_event_carries_the_fire(self):
        fire = MergeFire(seq=3, repo=R, pr=7, occurred_at=1000.0)
        event = outcome_event(fire, _outcome(RENDERED), 1002.0)
        self.assertEqual(event.type, RENDERED)
        self.assertEqual(event.source_key, fire_key(R, 7))
        self.assertEqual(event.refs["pr"], 7)
        self.assertEqual(event.provenance, "derived")
        self.assertEqual(event.ingress, "merge-render")


class RunRegenTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.journal = SqliteJournal(self.tmp / "journal.db")
        self.targets = parse_targets({R: {"checkout": "/tmp/co"}})

    def tearDown(self):
        self.journal.close()
        self._tmp.cleanup()

    def types(self) -> list[str]:
        return [ev.type for _seq, ev in self.journal.read().events]

    def test_a_report_run_fires_nothing(self):
        self.journal.append(merged_event(7))
        run = run_regen(self.journal, self.targets, {},
                        apply=False, now=1001.0)
        self.assertEqual(run.found.fields["due"], 1)
        self.assertEqual(self.types(), ["pr.merged"])
        self.assertEqual(run.next_state, {})

    def test_an_applied_run_journals_the_outcome(self):
        self.journal.append(merged_event(7))

        def reader(repo, number):
            return PrFact(merged=True, base="main",
                          merge_sha="sha-7")

        def fake_act(target, fire, fact, **kwargs):
            from gameright.signal.mergeregen import RegenOutcome

            return RegenOutcome(CURRENT, "already current",
                                branch="main", merge_sha="sha-7")

        run = run_regen(self.journal, self.targets, {},
                        apply=True, now=1001.0,
                        pr_reader=reader, actuate_fn=fake_act)
        self.assertEqual(run.found.status, "PASS")
        self.assertIn(CURRENT, self.types())
        # GR #1728, the receipts rule: the run writes no
        # receipt for itself — the fire's outcome event is
        # the run's whole journal trace.
        self.assertNotIn("trigger.fired", self.types())
        self.assertGreater(run.next_state["last_seq"], 0)

    def test_a_second_run_finds_no_fire_due(self):
        self.journal.append(merged_event(7))
        state = {"last_seq": self.journal.count()}
        run = run_regen(self.journal, self.targets, state,
                        apply=False, now=1002.0)
        self.assertEqual(run.found.fields["due"], 0)

    def test_a_lost_cursor_rederives_the_stand_down(self):
        self.journal.append(merged_event(7))
        fire = MergeFire(seq=1, repo=R, pr=7, occurred_at=1000.0)
        self.journal.append(outcome_event(fire, _outcome(RENDERED),
                                          1001.0))
        run = run_regen(self.journal, self.targets, {},
                        apply=False, now=1002.0)
        self.assertEqual(run.found.fields["due"], 0)
        self.assertEqual(run.found.fields["standing"], 1)

    def test_a_merge_off_the_target_branches_earns_no_event(self):
        self.journal.append(merged_event(7))

        def reader(repo, number):
            return PrFact(merged=True, base="feature",
                          merge_sha="sha-7")

        run = run_regen(self.journal, self.targets, {},
                        apply=True, now=1001.0, pr_reader=reader)
        self.assertEqual(run.found.fields["appended"], 0)
        self.assertNotIn(RENDERED, self.types())
        self.assertTrue(any("feature" in line
                            for line in run.found.lines))

    def test_an_unmerged_record_fails_the_fire_visibly(self):
        self.journal.append(merged_event(7))

        def reader(repo, number):
            return PrFact(merged=False)

        run = run_regen(self.journal, self.targets, {},
                        apply=True, now=1001.0, pr_reader=reader)
        self.assertEqual(run.found.status, "FAIL")
        self.assertIn(FAILED, self.types())

    def test_an_unreadable_record_fails_the_fire_visibly(self):
        self.journal.append(merged_event(7))
        run = run_regen(self.journal, self.targets, {},
                        apply=True, now=1001.0,
                        pr_reader=lambda repo, number: None)
        self.assertEqual(run.found.status, "FAIL")
        self.assertIn(FAILED, self.types())
