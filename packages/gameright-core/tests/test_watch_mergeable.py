from watchkit import *  # noqa: F401,F403
import json
import unittest
from gameright.core import watchserve, watchverdict
from watchkit import FIXTURES, PR, REPO, SECRET, fixture, replay, seeded, sign


class MergeableDeliveryTests(unittest.TestCase):
    """The green-unmergeable condition on the webhook
    path (issue #654): the mergeable field rides every
    event beside the verdict, and a settled-green PR
    standing conflicting fires its own named transition."""

    def test_green_without_a_fact_stands_unknown(self):
        events = replay(seeded(), "green.json")
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["mergeable"], "unknown")
        self.assertNotIn("transition", events[0])

    def test_green_conflicting_fires_the_named_transition(self):
        events = replay(seeded(), "green_conflicting.json")
        self.assertEqual(len(events), 2)
        verdict, transition = events
        self.assertEqual(verdict["verdict"], "green")
        self.assertEqual(verdict["mergeable"], "conflicting")
        self.assertEqual(transition["transition"], "green-unmergeable")
        self.assertEqual(transition["title"], "green, unmergeable: main moved")
        self.assertEqual(transition["mergeable"], "conflicting")
        self.assertEqual(transition["verdict"], "green")
        self.assertIn("the reconciler merges the base branch in", transition["remedy"])
        self.assertEqual(transition["destination"], "test-desk")
        self.assertEqual(transition["source"], "webhook")

    def test_fact_arriving_after_the_green_fires_then(self):
        state = seeded()
        self.assertEqual(len(replay(state, "green.json")), 1)
        events = replay(state, "pull_request_dirty.json")
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["transition"], "green-unmergeable")

    def test_green_clean_fires_no_transition(self):
        events = replay(seeded(), "green_clean.json")
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["mergeable"], "clean")
        self.assertNotIn("transition", events[0])

    def test_red_conflicting_rides_the_field_without_a_second_firing(self):
        events = replay(seeded(), "red_conflicting.json")
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["verdict"], "red")
        self.assertEqual(events[0]["mergeable"], "conflicting")
        self.assertNotIn("transition", events[0])

    def test_transition_dedups_per_head(self):
        state = seeded()
        self.assertEqual(len(replay(state, "green_conflicting.json")), 2)
        # The whole sequence re-delivered: nothing refires.
        self.assertEqual(replay(state, "green_conflicting.json"), [])
        # The conflicting fact alone re-read: still nothing.
        self.assertEqual(replay(state, "pull_request_dirty.json"), [])

    def test_fact_for_another_head_does_not_fire(self):
        state = seeded()
        self.assertEqual(len(replay(state, "green.json")), 1)
        delivery = fixture("pull_request_dirty.json")[0]
        delivery["payload"]["pull_request"]["head"]["sha"] = "ccc333"
        body = json.dumps(delivery["payload"]).encode()
        status, events, _ = watchserve.handle_delivery(
            state, SECRET, "pull_request", body, sign(body))
        self.assertEqual(status, 200)
        self.assertEqual(events, [])


class ReconcileTests(unittest.TestCase):
    def read(self, name):
        return json.loads((FIXTURES / name).read_text())

    def test_reconcile_green_fires_with_its_source(self):
        events = watchverdict.apply_check_runs(
            seeded(), REPO, PR, self.read("reconcile_green.json"))
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["verdict"], "green")
        self.assertEqual(events[0]["source"], "reconcile")

    def test_reconcile_glitch_read_holds(self):
        self.assertEqual(watchverdict.apply_check_runs(
            seeded(), REPO, PR, self.read("reconcile_glitch.json")), [])

    def test_reconcile_dedups_a_webhook_fired_verdict(self):
        state = seeded()
        self.assertEqual(len(replay(state, "green.json")), 1)
        self.assertEqual(watchverdict.apply_check_runs(
            state, REPO, PR, self.read("reconcile_green.json")), [])

    def test_reconcile_pr_read_dirty_fires_the_transition(self):
        events = watchverdict.apply_check_runs(
            seeded(), REPO, PR, self.read("reconcile_green.json"),
            pr_read=self.read("reconcile_pr_dirty.json"))
        self.assertEqual(len(events), 2)
        self.assertEqual(events[0]["mergeable"], "conflicting")
        self.assertEqual(events[1]["transition"], "green-unmergeable")
        self.assertEqual(events[1]["source"], "reconcile")
        self.assertIn("re-derives what conflicts at landing", events[1]["remedy"])

    def test_reconcile_pr_read_clean_rides_the_field_only(self):
        events = watchverdict.apply_check_runs(
            seeded(), REPO, PR, self.read("reconcile_green.json"),
            pr_read=self.read("reconcile_pr_clean.json"))
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["mergeable"], "clean")

    def test_reconcile_without_a_pr_read_stands_unknown(self):
        events = watchverdict.apply_check_runs(
            seeded(), REPO, PR, self.read("reconcile_green.json"))
        self.assertEqual(events[0]["mergeable"], "unknown")

    def test_reconcile_fact_fires_for_a_webhook_fired_green(self):
        # The webhook fired the green while no mergeable
        # fact stood; the reconciler's PR read completes
        # the pair and fires the transition alone.
        state = seeded()
        self.assertEqual(len(replay(state, "green.json")), 1)
        events = watchverdict.apply_check_runs(
            state, REPO, PR, self.read("reconcile_green.json"),
            pr_read=self.read("reconcile_pr_dirty.json"))
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["transition"], "green-unmergeable")

    def test_reconcile_connector_shape_fires_its_verdict(self):
        # The connector's check-runs read carries no
        # head sha on its runs; the PR read standing
        # beside it lends its head sha, and the settled
        # verdict fires under that sha (#687).
        events = watchverdict.apply_check_runs(
            seeded(), REPO, PR, self.read("reconcile_connector_green.json"),
            pr_read=self.read("reconcile_pr_clean.json"))
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["verdict"], "green")
        self.assertEqual(events[0]["head_sha"], "aaa111")
        self.assertEqual(events[0]["source"], "reconcile")
        self.assertEqual(events[0]["mergeable"], "clean")

    def test_reconcile_connector_shape_dirty_fires_the_transition(self):
        events = watchverdict.apply_check_runs(
            seeded(), REPO, PR, self.read("reconcile_connector_green.json"),
            pr_read=self.read("reconcile_pr_dirty.json"))
        self.assertEqual(len(events), 2)
        self.assertEqual(events[0]["mergeable"], "conflicting")
        self.assertEqual(events[1]["transition"], "green-unmergeable")
        self.assertEqual(events[1]["head_sha"], "aaa111")

    def test_reconcile_connector_shape_without_a_pr_read_settles_nothing(self):
        # Neither run shas nor a PR read: the read
        # settles nothing, as it did before the fix.
        self.assertEqual(watchverdict.apply_check_runs(
            seeded(), REPO, PR, self.read("reconcile_connector_green.json")), [])

    def test_reconcile_mixed_read_keeps_sha_d_grouping_untouched(self):
        # Runs carrying their own sha judge under it;
        # only the sha-less runs take the PR read's.
        events = watchverdict.apply_check_runs(
            seeded(), REPO, PR, self.read("reconcile_mixed_shas.json"),
            pr_read=self.read("reconcile_pr_clean.json"))
        by_sha = {event["head_sha"]: event for event in events}
        self.assertEqual(set(by_sha), {"aaa111", "ccc333"})
        self.assertEqual(by_sha["aaa111"]["verdict"], "green")
        self.assertEqual(by_sha["ccc333"]["verdict"], "red")
