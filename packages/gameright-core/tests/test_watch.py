"""The PR watcher's verdict core (issue #616): the pure
payload judge and the delivery sequences replayed
through the service seam, signed with a test secret.

No test touches live GitHub — by the feature's ruling,
the handler's brain is a pure function of the payload,
so the fixtures are the recorded payload shapes: green,
red, the glitch sequence (a run carrying a conclusion
while its status has not completed — the PR #2026
shape), out-of-order and duplicate deliveries, and an
unregistered PR. The CLI and socket layers stand in
test_watchserve.py.
"""
import hashlib
import hmac
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import watchserve, watchverdict

FIXTURES = Path(__file__).resolve().parent / "watch_fixtures"
SECRET = "test-watch-secret"  # test-only; never a real custody value
REPO, PR, SHA = "example/repo", 7, "aaa111"


def sign(body: bytes) -> str:
    return "sha256=" + hmac.new(SECRET.encode(), body, hashlib.sha256).hexdigest()


def fixture(name: str) -> list:
    return json.loads((FIXTURES / name).read_text())["events"]


def seeded() -> dict:
    state = watchverdict.new_state()
    watchverdict.register(state, REPO, PR, "test-desk", branch="feature")
    return state


def replay(state: dict, name: str) -> list:
    """Every delivery in a fixture, through the seam,
    each required to answer 200; returns all events."""
    fired = []
    for delivery in fixture(name):
        body = json.dumps(delivery["payload"]).encode()
        status, events, problem = watchserve.handle_delivery(
            state, SECRET, delivery["type"], body, sign(body)
        )
        assert status == 200, (name, status, problem)
        fired.extend(events)
    return fired


class VerdictCoreTests(unittest.TestCase):
    def runs(self, *pairs):
        return [
            {"name": name, "status": status, "conclusion": conclusion}
            for name, status, conclusion in pairs
        ]

    def test_green_set_includes_skipped_and_neutral(self):
        verdict = watchverdict.verdict_for_runs(self.runs(
            ("build", "completed", "success"),
            ("docs", "completed", "skipped"),
            ("lint", "completed", "neutral"),
        ))
        self.assertTrue(verdict["settled"])
        self.assertEqual(verdict["verdict"], "green")
        self.assertEqual(verdict["failing"], [])

    def test_red_names_every_failing_run(self):
        verdict = watchverdict.verdict_for_runs(self.runs(
            ("build", "completed", "success"),
            ("tests", "completed", "failure"),
            ("e2e", "completed", "timed_out"),
        ))
        self.assertEqual(verdict["verdict"], "red")
        self.assertEqual(
            verdict["failing"],
            [{"name": "tests", "conclusion": "failure"},
             {"name": "e2e", "conclusion": "timed_out"}],
        )

    def test_glitch_run_holds(self):
        verdict = watchverdict.verdict_for_runs(self.runs(
            ("tests", "in_progress", "success"),
            ("build", "completed", "success"),
        ))
        self.assertFalse(verdict["settled"])
        self.assertTrue(verdict["inconsistent"])

    def test_incomplete_and_empty_hold(self):
        self.assertFalse(watchverdict.verdict_for_runs(
            self.runs(("build", "queued", None)))["settled"])
        self.assertFalse(watchverdict.verdict_for_runs([])["settled"])


class SignatureTests(unittest.TestCase):
    def test_signature_roundtrip_and_refusals(self):
        body = b'{"zen": "keep it simple"}'
        good = sign(body)
        self.assertTrue(watchverdict.verify_signature(SECRET, body, good))
        self.assertFalse(watchverdict.verify_signature("other", body, good))
        self.assertFalse(watchverdict.verify_signature(SECRET, body, None))
        self.assertFalse(watchverdict.verify_signature(SECRET, body, "sha256=zz"))
        self.assertFalse(watchverdict.verify_signature("", body, good))


class DeliverySequenceTests(unittest.TestCase):
    def test_green_fixture_fires_once_green(self):
        events = replay(seeded(), "green.json")
        self.assertEqual(len(events), 1)
        event = events[0]
        self.assertEqual(event["kind"], "watch-event")
        self.assertEqual(event["verdict"], "green")
        self.assertEqual(event["failing"], [])
        self.assertEqual(event["runs"], 3)
        self.assertEqual(event["repo"], REPO)
        self.assertEqual(event["pr"], PR)
        self.assertEqual(event["head_sha"], SHA)
        self.assertEqual(event["destination"], "test-desk")
        self.assertEqual(event["source"], "webhook")

    def test_red_fixture_names_the_failing_run(self):
        events = replay(seeded(), "red.json")
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["verdict"], "red")
        self.assertEqual(events[0]["failing"],
                         [{"name": "tests", "conclusion": "failure"}])

    def test_glitch_sequence_holds_then_fires(self):
        state = seeded()
        deliveries = fixture("glitch.json")
        fired = []
        for delivery in deliveries[:-1]:
            body = json.dumps(delivery["payload"]).encode()
            status, events, _ = watchserve.handle_delivery(
                state, SECRET, delivery["type"], body, sign(body))
            self.assertEqual(status, 200)
            fired.extend(events)
        self.assertEqual(fired, [])  # the glitch never fires
        body = json.dumps(deliveries[-1]["payload"]).encode()
        _, events, _ = watchserve.handle_delivery(
            state, SECRET, deliveries[-1]["type"], body, sign(body))
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["verdict"], "green")

    def test_out_of_order_fires_on_the_last_run(self):
        events = replay(seeded(), "out_of_order.json")
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["verdict"], "green")

    def test_duplicate_delivery_fires_once(self):
        self.assertEqual(len(replay(seeded(), "duplicate.json")), 1)

    def test_unregistered_pr_never_fires(self):
        self.assertEqual(replay(seeded(), "unregistered.json"), [])

    def test_verdict_flip_on_the_same_head_fires_again(self):
        state = seeded()
        self.assertEqual(len(replay(state, "green.json")), 1)
        rerun = {
            "action": "completed",
            "repository": {"full_name": REPO},
            "check_run": {
                "id": 2, "name": "tests", "status": "completed",
                "conclusion": "failure", "head_sha": SHA,
                "check_suite": {"id": 9},
                "pull_requests": [{"number": PR,
                                   "head": {"ref": "feature", "sha": SHA}}],
            },
        }
        body = json.dumps(rerun).encode()
        _, events, _ = watchserve.handle_delivery(
            state, SECRET, "check_run", body, sign(body))
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["verdict"], "red")

    def test_bad_signature_changes_nothing(self):
        state = seeded()
        before = json.dumps(state, sort_keys=True)
        body = json.dumps(fixture("green.json")[0]["payload"]).encode()
        status, events, problem = watchserve.handle_delivery(
            state, SECRET, "check_run", body, "sha256=" + "0" * 64)
        self.assertEqual((status, events, problem), (401, [], "bad-signature"))
        self.assertEqual(json.dumps(state, sort_keys=True), before)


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


if __name__ == "__main__":
    unittest.main()
