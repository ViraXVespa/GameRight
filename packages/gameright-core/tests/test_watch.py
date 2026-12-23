"""The PR watcher's verdict core (issue #616): the pure
payload judge and the delivery sequences replayed
through the service seam, signed with a test secret.
The mergeable condition (issue #654) stands here too:
its mapping, its named green-unmergeable transition on
both doors, and its per-head dedup. The
waiting-conflicted condition (issue #1576) stands
here: a conflicting PR no verdict stands fired for,
completed by the mergeable read alone.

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


class MergeableMappingTests(unittest.TestCase):
    """The mergeable field's judge (issue #654): the PR
    read's own words, mapped — never guessed."""

    def test_dirty_is_conflicting(self):
        self.assertEqual(
            watchverdict.mergeable_from_pr(
                {"mergeable": False, "mergeable_state": "dirty"}),
            "conflicting")

    def test_clean_words_are_clean(self):
        for word in ("clean", "unstable", "behind", "blocked", "has_hooks", "draft"):
            self.assertEqual(
                watchverdict.mergeable_from_pr(
                    {"mergeable": True, "mergeable_state": word}),
                "clean", word)

    def test_flag_decides_when_no_word_stands(self):
        self.assertEqual(watchverdict.mergeable_from_pr({"mergeable": True}), "clean")
        self.assertEqual(watchverdict.mergeable_from_pr({"mergeable": False}), "conflicting")

    def test_unreadable_stands_unknown(self):
        self.assertEqual(watchverdict.mergeable_from_pr({"mergeable": None}), "unknown")
        self.assertEqual(
            watchverdict.mergeable_from_pr({"mergeable_state": "unknown"}), "unknown")
        self.assertEqual(watchverdict.mergeable_from_pr({}), "unknown")
        self.assertEqual(watchverdict.mergeable_from_pr(None), "unknown")
        self.assertEqual(watchverdict.mergeable_from_pr("dirty"), "unknown")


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


class GeneratedStaleTests(unittest.TestCase):
    """The generated-stale condition (issue #1846): a
    settled red whose only failing check is the
    generated-surfaces job, completed by a base fact
    showing the base moved under the head."""

    FACT = {"head_sha": SHA, "base_head": "ccc333", "merge_base": "bbb222"}

    def payload(self, *pairs):
        return {"check_runs": [
            {"name": name, "status": "completed", "conclusion": conclusion,
             "head_sha": SHA}
            for name, conclusion in pairs
        ]}

    def generated_red(self):
        return self.payload(("generated", "failure"), ("ci", "success"))

    def transitions(self, events):
        return [e for e in events if e.get("transition") == "generated-stale"]

    def test_fires_on_a_generated_only_red_with_the_base_moved(self):
        events = watchverdict.apply_check_runs(
            seeded(), REPO, PR, self.generated_red(), base_fact=self.FACT)
        verdicts = [e for e in events if not e.get("transition")]
        self.assertEqual([e["verdict"] for e in verdicts], ["red"])
        fired = self.transitions(events)
        self.assertEqual(len(fired), 1)
        self.assertEqual(fired[0]["title"], "red, generated stale: main moved")
        self.assertEqual(fired[0]["base_head"], "ccc333")
        self.assertEqual(fired[0]["merge_base"], "bbb222")
        self.assertEqual(fired[0]["head_sha"], SHA)

    def test_no_fact_no_fire(self):
        events = watchverdict.apply_check_runs(
            seeded(), REPO, PR, self.generated_red())
        self.assertEqual(self.transitions(events), [])

    def test_a_still_base_no_fire(self):
        fact = {"head_sha": SHA, "base_head": "ccc333", "merge_base": "ccc333"}
        events = watchverdict.apply_check_runs(
            seeded(), REPO, PR, self.generated_red(), base_fact=fact)
        self.assertEqual(self.transitions(events), [])

    def test_another_failing_check_beside_generated_no_fire(self):
        events = watchverdict.apply_check_runs(
            seeded(), REPO, PR,
            self.payload(("generated", "failure"), ("tests", "failure")),
            base_fact=self.FACT)
        self.assertEqual(self.transitions(events), [])

    def test_a_green_verdict_no_fire(self):
        events = watchverdict.apply_check_runs(
            seeded(), REPO, PR,
            self.payload(("generated", "success"), ("ci", "success")),
            base_fact=self.FACT)
        self.assertEqual(self.transitions(events), [])

    def test_the_fact_arriving_second_completes_the_condition(self):
        state = seeded()
        first = watchverdict.apply_check_runs(state, REPO, PR, self.generated_red())
        self.assertEqual(self.transitions(first), [])
        second = watchverdict.apply_check_runs(
            state, REPO, PR, self.generated_red(), base_fact=self.FACT)
        self.assertEqual(len(self.transitions(second)), 1)
        third = watchverdict.apply_check_runs(
            state, REPO, PR, self.generated_red(), base_fact=self.FACT)
        self.assertEqual(third, [])

    def test_a_reconciled_head_flags_instead_of_firing(self):
        state = seeded()
        watchverdict.note_reconciled(state, REPO, PR, SHA)
        events = watchverdict.apply_check_runs(
            state, REPO, PR, self.generated_red(), base_fact=self.FACT)
        self.assertEqual(self.transitions(events), [])
        flags = [e for e in events if e.get("transition") == "watch-flag"]
        self.assertEqual([f["flag"] for f in flags], ["red-on-reconciled"])

    def test_a_fact_for_another_head_answers_nothing(self):
        fact = {"head_sha": "zzz999", "base_head": "ccc333", "merge_base": "bbb222"}
        events = watchverdict.apply_check_runs(
            seeded(), REPO, PR, self.generated_red(), base_fact=fact)
        self.assertEqual(self.transitions(events), [])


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
