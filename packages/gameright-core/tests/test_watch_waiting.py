from watchkit import *  # noqa: F401,F403
import json
import unittest
from gameright.core import watchserve, watchverdict
from watchkit import FIXTURES, PR, REPO, SECRET, SHA, fixture, replay, seeded, sign


class WaitingConflictedTests(unittest.TestCase):
    """The waiting-conflicted condition (issue #1576): a
    PR still waiting on its checks — no verdict stands
    fired for its head — standing conflicting. The
    mergeable read completes the condition on its own,
    on both doors; a verdict fired for the head retires
    it to the verdict family."""

    def read(self, name):
        return json.loads((FIXTURES / name).read_text())

    def waiting(self, events):
        return [e for e in events if e.get("transition") == "waiting-conflicted"]

    def deliver(self, state, kind, payload):
        body = json.dumps(payload).encode()
        status, events, problem = watchserve.handle_delivery(
            state, SECRET, kind, body, sign(body))
        self.assertEqual(status, 200, problem)
        return events

    def start_checks(self, state, sha=SHA):
        """One check run standing in progress for the
        head — the head is waiting, by the watcher's own
        record."""
        return self.deliver(state, "check_run", {
            "action": "in_progress",
            "repository": {"full_name": REPO},
            "check_run": {
                "id": 41, "name": "build", "status": "in_progress",
                "conclusion": None, "head_sha": sha,
                "check_suite": {"id": 9},
                "pull_requests": [{"number": PR, "head": {"ref": "feature", "sha": sha}}],
            },
        })

    def dirty_fact(self, state, sha=SHA):
        delivery = fixture("pull_request_dirty.json")[0]
        payload = json.loads(json.dumps(delivery["payload"]))
        payload["pull_request"]["head"]["sha"] = sha
        return self.deliver(state, "pull_request", payload)

    def test_webhook_dirty_fact_on_a_waiting_pr_fires(self):
        state = seeded()
        self.assertEqual(self.start_checks(state), [])
        events = self.dirty_fact(state)
        self.assertEqual(len(events), 1)
        fired = events[0]
        self.assertEqual(fired["transition"], "waiting-conflicted")
        self.assertEqual(fired["title"], "waiting, conflicted: main moved")
        self.assertEqual(fired["verdict"], "")
        self.assertEqual(fired["mergeable"], "conflicting")
        self.assertEqual(fired["head_sha"], SHA)
        self.assertEqual(fired["destination"], "test-desk")
        self.assertEqual(fired["source"], "webhook")
        self.assertIn("the reconciler merges the base branch in", fired["remedy"])

    def test_a_fact_ahead_of_the_waiting_completes_at_a_later_read(self):
        # The fact alone, on a head with no check
        # activity standing, completes nothing (the
        # recorded sequences' own order: the fact arrives
        # first). The settle path does not judge the
        # condition either — a head mid-settle is spoken
        # for by its verdict alone. A later read that
        # finds the head waiting — here the fact
        # re-delivered with its checks standing in
        # flight — completes it.
        state = seeded()
        self.assertEqual(self.dirty_fact(state), [])
        self.assertEqual(self.start_checks(state), [])
        events = self.dirty_fact(state)
        self.assertEqual(len(self.waiting(events)), 1)
        self.assertEqual(events[0]["source"], "webhook")

    def test_webhook_fact_dedups_per_head(self):
        state = seeded()
        self.assertEqual(self.start_checks(state), [])
        self.assertEqual(len(self.dirty_fact(state)), 1)
        self.assertEqual(self.dirty_fact(state), [])

    def test_a_new_head_fires_again(self):
        state = seeded()
        self.assertEqual(self.start_checks(state), [])
        self.assertEqual(len(self.dirty_fact(state)), 1)
        self.assertEqual(self.start_checks(state, "ccc333"), [])
        events = self.dirty_fact(state, "ccc333")
        self.assertEqual(len(self.waiting(events)), 1)
        self.assertEqual(events[0]["head_sha"], "ccc333")

    def test_green_fired_first_the_pair_owns_the_head(self):
        state = seeded()
        self.assertEqual(len(replay(state, "green.json")), 1)
        events = replay(state, "pull_request_dirty.json")
        self.assertEqual([e["transition"] for e in events], ["green-unmergeable"])

    def test_red_fired_first_no_waiting_fire(self):
        state = seeded()
        events = replay(state, "red_conflicting.json")
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["verdict"], "red")
        self.assertEqual(self.waiting(events), [])
        self.assertEqual(replay(state, "pull_request_dirty.json"), [])

    def test_clean_fact_fires_nothing(self):
        self.assertEqual(replay(seeded(), "pull_request_clean.json"), [])

    def test_reconcile_unsettled_read_with_a_dirty_pr_read_fires(self):
        events = watchverdict.apply_check_runs(
            seeded(), REPO, PR, self.read("reconcile_glitch.json"),
            pr_read=self.read("reconcile_pr_dirty.json"))
        self.assertEqual(len(events), 1)
        fired = events[0]
        self.assertEqual(fired["transition"], "waiting-conflicted")
        self.assertEqual(fired["source"], "reconcile")
        self.assertEqual(fired["head_sha"], SHA)

    def test_reconcile_queued_runs_with_a_dirty_pr_read_fires(self):
        # The specimen's shape: the required checks stand
        # queued behind the conflict — the read's runs
        # for the head stand unsettled, and the condition
        # completes on the read.
        queued = {"check_runs": [
            {"name": "tests", "status": "queued", "conclusion": None,
             "head_sha": SHA},
            {"name": "build", "status": "queued", "conclusion": None,
             "head_sha": SHA},
        ]}
        events = watchverdict.apply_check_runs(
            seeded(), REPO, PR, queued,
            pr_read=self.read("reconcile_pr_dirty.json"))
        self.assertEqual(len(self.waiting(events)), 1)

    def test_reconcile_no_activity_in_the_read_no_fire(self):
        # A read carrying no runs for the head at all
        # shows no waiting: the head's checks may have
        # settled outside this read, and the verdict
        # family speaks when its read arrives.
        events = watchverdict.apply_check_runs(
            seeded(), REPO, PR, {"check_runs": []},
            pr_read=self.read("reconcile_pr_dirty.json"))
        self.assertEqual(events, [])

    def test_reconcile_settled_green_dirty_fires_the_pair_only(self):
        events = watchverdict.apply_check_runs(
            seeded(), REPO, PR, self.read("reconcile_green.json"),
            pr_read=self.read("reconcile_pr_dirty.json"))
        self.assertEqual(
            [e.get("transition") for e in events if e.get("transition")],
            ["green-unmergeable"])

    def test_reconcile_read_dedups(self):
        state = seeded()
        first = watchverdict.apply_check_runs(
            state, REPO, PR, self.read("reconcile_glitch.json"),
            pr_read=self.read("reconcile_pr_dirty.json"))
        self.assertEqual(len(self.waiting(first)), 1)
        second = watchverdict.apply_check_runs(
            state, REPO, PR, self.read("reconcile_glitch.json"),
            pr_read=self.read("reconcile_pr_dirty.json"))
        self.assertEqual(second, [])

    def test_the_verdict_landing_later_fires_its_own_event(self):
        # The waiting fire does not consume the head: its
        # checks settling green while it still stands
        # conflicting fires the green and the pair, as
        # they always have. The waiting fire here stands
        # through the reconcile door, which records no
        # runs into the state the replay then settles
        # over.
        state = seeded()
        fired = watchverdict.apply_check_runs(
            state, REPO, PR, self.read("reconcile_glitch.json"),
            pr_read=self.read("reconcile_pr_dirty.json"))
        self.assertEqual(len(self.waiting(fired)), 1)
        events = replay(state, "green_conflicting.json")
        transitions = [e.get("transition") for e in events if e.get("transition")]
        self.assertEqual(transitions, ["green-unmergeable"])
        self.assertEqual(
            [e["verdict"] for e in events if not e.get("transition")], ["green"])


if __name__ == "__main__":
    unittest.main()
