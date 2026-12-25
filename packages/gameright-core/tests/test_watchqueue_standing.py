from watchqueuekit import *  # noqa: F401,F403
import unittest
from gameright.core import definitions, watch, watchqueue, watchverdict
from watchqueuekit import GREEN, REPO, entry, pr_read, read


class MainStandingTests(unittest.TestCase):
    def test_settled_green_and_red(self):
        standing = watchqueue.main_standing(read(*GREEN))
        self.assertTrue(standing["settled"])
        self.assertEqual(standing["verdict"], "green")
        standing = watchqueue.main_standing(read(
            ("build", "completed", "success"), ("tests", "completed", "failure")))
        self.assertEqual(standing["verdict"], "red")
        self.assertEqual(standing["failing"], [{"name": "tests", "conclusion": "failure"}])

    def test_unsettled_and_empty_settle_nothing(self):
        standing = watchqueue.main_standing(read(("tests", "in_progress", None)))
        self.assertFalse(standing["settled"])
        standing = watchqueue.main_standing({"check_runs": []})
        self.assertFalse(standing["settled"])
        self.assertEqual(standing["sha"], "")

    def test_several_heads_judged_at_the_latest_started(self):
        payload = read(*GREEN, sha="old")
        payload["check_runs"] += [
            {"name": "tests", "status": "completed", "conclusion": "failure",
             "head_sha": "new", "started_at": "2026-12-15T11:00:00Z"},
        ]
        standing = watchqueue.main_standing(payload)
        self.assertEqual(standing["sha"], "new")
        self.assertEqual(standing["verdict"], "red")

    def test_note_main_records_only_settled(self):
        state = watchverdict.new_state()
        watchqueue.note_main(state, REPO, watchqueue.main_standing(read(("t", "queued", None))))
        self.assertIsNone(watchqueue.main_fact(state, REPO))
        watchqueue.note_main(state, REPO, watchqueue.main_standing(read(*GREEN)))
        fact = watchqueue.main_fact(state, REPO)
        self.assertEqual(fact["verdict"], "green")
        self.assertEqual(fact["sha"], "main1")


class AttributionTests(unittest.TestCase):
    def test_split_by_run_name(self):
        failing = [{"name": "tests", "conclusion": "failure"},
                   {"name": "lint", "conclusion": "failure"}]
        on_main = [{"name": "tests", "conclusion": "timed_out"}]
        own, carried = watchqueue.attribute(failing, on_main)
        self.assertEqual(own, [{"name": "lint", "conclusion": "failure"}])
        self.assertEqual(carried, [{"name": "tests", "conclusion": "failure"}])


class ResidualsTests(unittest.TestCase):
    def test_carry_stand_clear_and_dedup(self):
        state = watchverdict.new_state()
        red = watchqueue.main_standing(read(
            ("build", "completed", "success"), ("tests", "completed", "failure")))
        events = watchqueue.note_residuals(state, REPO, red, "queue", None, "test-desk")
        self.assertEqual([e["transition"] for e in events], ["residual-carried"])
        self.assertEqual(events[0]["run"], "tests")
        item = watchqueue.residuals_item(state, REPO)
        self.assertEqual([row["name"] for row in item["runs"]], ["tests"])
        self.assertEqual(item["runs"][0]["since_sha"], "main1")

        # The same head re-read carries nothing twice.
        events = watchqueue.note_residuals(state, REPO, red, "queue", None, "test-desk")
        self.assertEqual(events, [])
        self.assertEqual(len(watchqueue.residuals_item(state, REPO)["runs"]), 1)

        # A later settled head that no longer fails the run clears it.
        green = watchqueue.main_standing(read(*GREEN, sha="main2"))
        events = watchqueue.note_residuals(state, REPO, green, "queue", None, "test-desk")
        self.assertEqual([e["transition"] for e in events], ["residual-cleared"])
        self.assertEqual(watchqueue.residuals_item(state, REPO)["runs"], [])

    def test_unsettled_folds_nothing(self):
        state = watchverdict.new_state()
        standing = watchqueue.main_standing(read(("tests", "in_progress", None)))
        events = watchqueue.note_residuals(state, REPO, standing, "queue", None, "test-desk")
        self.assertEqual(events, [])
        self.assertEqual(watchqueue.residuals_item(state, REPO)["runs"], [])


class StandingTests(unittest.TestCase):
    def test_ready_held_waiting_unverified(self):
        state = watchverdict.new_state()
        row = watchqueue.pr_standing(state, entry(7), read(*GREEN, sha="h7"), pr_read("h7"), None)
        self.assertEqual(row["standing"], "ready")
        row = watchqueue.pr_standing(state, entry(7), read(*GREEN, sha="h7"), pr_read("h7", "dirty"), None)
        self.assertEqual(row["standing"], "held")
        row = watchqueue.pr_standing(state, entry(7), read(("tests", "in_progress", None), sha="h7"), pr_read("h7"), None)
        self.assertEqual(row["standing"], "waiting")
        no_state = {"number": 7, "head": {"sha": "h7", "ref": "feature"}, "base": {"ref": "main"}}
        row = watchqueue.pr_standing(state, entry(7), read(*GREEN, sha="h7"), no_state, None)
        self.assertEqual(row["standing"], "unverified")

    def test_red_attributed_against_main(self):
        state = watchverdict.new_state()
        main = {"sha": "main1", "verdict": "red",
                "failing": [{"name": "tests", "conclusion": "failure"}]}
        payload = read(("tests", "completed", "failure"),
                       ("lint", "completed", "failure"), sha="h7")
        row = watchqueue.pr_standing(state, entry(7), payload, pr_read("h7"), main)
        self.assertEqual(row["standing"], "red")
        self.assertEqual([f["name"] for f in row["own"]], ["lint"])
        self.assertEqual([f["name"] for f in row["carried"]], ["tests"])
        payload = read(("tests", "completed", "failure"), sha="h7")
        row = watchqueue.pr_standing(state, entry(7), payload, pr_read("h7"), main)
        self.assertEqual(row["own"], [])
        self.assertEqual([f["name"] for f in row["carried"]], ["tests"])

    def test_unknown_without_a_read_or_a_named_head(self):
        state = watchverdict.new_state()
        row = watchqueue.pr_standing(state, entry(7), None, None, None)
        self.assertEqual(row["standing"], "unknown")
        payload = read(*GREEN, sha="other")
        row = watchqueue.pr_standing(state, entry(7), payload, pr_read("h7"), None)
        self.assertEqual(row["standing"], "unknown")
        self.assertIn("no runs for the PR's standing head", row["problem"])


class OrderTests(unittest.TestCase):
    def test_registration_order_one_next_rest_behind(self):
        standings = [
            {"pr": 9, "standing": "ready"},
            {"pr": 4, "standing": "red"},
            {"pr": 7, "standing": "ready"},
        ]
        order = watchqueue.queue_order(standings)
        self.assertEqual(order["next"], 9)
        self.assertEqual(order["ready"], [9, 7])
        self.assertEqual(order["behind"], [7])
        order = watchqueue.queue_order([{"pr": 4, "standing": "red"}])
        self.assertEqual(order["next"], 0)
