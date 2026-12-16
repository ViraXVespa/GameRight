"""The landing queue (issue #745): the watcher's
ordering half and the attribution of reds.

The core pins: the base branch's standing judged
from one read, attribution by run name, the one
standing residuals item (carry, stand, clear, and
the dedup of its transitions), each PR standing
class, and the denominated order — registration
order, one next, the rest provisional behind it.
The door pins: the queue over saved reads in a
directory, the verdict events it fires beside its
denominations, the residuals item written into
the watch state, and the refusals.

No test touches live GitHub: the reads are saved
files, as the reconciler's are.
"""
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import definitions, watch, watchqueue, watchverdict
from gameright.core.contract import Reporter
from gameright.core.registry import Context, Registry

REPO = "example/repo"


def ctx_for(group: str, name: str, **args):
    registry = Registry()
    definitions.register(registry)
    command = registry.get(group, name)
    out = Reporter(io.StringIO())
    return Context(command, SimpleNamespace(**args), out, registry), out


def text(out) -> str:
    return "\n".join(out.buffered)


def read(*runs, sha="main1"):
    """One check-runs read: (name, status, conclusion)
    triples at one head sha."""
    return {
        "total_count": len(runs),
        "check_runs": [
            {"name": name, "status": status, "conclusion": conclusion,
             "head_sha": sha, "started_at": "2026-12-15T10:00:00Z"}
            for name, status, conclusion in runs
        ],
    }


def pr_read(sha, state="clean"):
    return {
        "number": 7,
        "mergeable": state != "dirty",
        "mergeable_state": state,
        "head": {"sha": sha, "ref": "feature"},
        "base": {"ref": "main"},
    }


GREEN = (("build", "completed", "success"), ("tests", "completed", "success"))


def entry(pr, destination="test-desk"):
    return {"repo": REPO, "pr": pr, "destination": destination, "branch": ""}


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


class DoorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.state = str(self.root / "watch.json")
        self.reads = self.root / "reads"
        self.reads.mkdir()
        self.sink = str(self.root / "events.jsonl")

    def tearDown(self):
        self.tmp.cleanup()

    def register(self, pr):
        ctx, _ = ctx_for("watch", "register", repo=REPO, pr=pr,
                         destination="test-desk", branch="", state=self.state)
        status, _ = watch.register(ctx)
        assert status == "PASS"

    def put(self, name, payload):
        path = self.reads / name
        path.write_text(json.dumps(payload))
        return str(path)

    def queue(self, main_read=""):
        ctx, out = ctx_for("watch", "queue", repo=REPO, reads=str(self.reads),
                           main_read=main_read, destination="", state=self.state,
                           sink=self.sink)
        return watchqueue.queue(ctx), out

    def test_no_registrations_is_info(self):
        (status, fields), out = self.queue()
        self.assertEqual(status, "INFO")
        self.assertEqual(fields["registered"], 0)
        self.assertIn("no PRs are registered", text(out))

    def test_queue_denominates_next_and_behind(self):
        self.register(7)
        self.register(9)
        self.put("pr-7-check-runs.json", read(*GREEN, sha="h7"))
        self.put("pr-7-read.json", pr_read("h7"))
        self.put("pr-9-check-runs.json", read(*GREEN, sha="h9"))
        nine = pr_read("h9")
        nine["number"] = 9
        self.put("pr-9-read.json", nine)
        main = self.put("main.json", read(*GREEN))
        (status, fields), out = self.queue(main_read=main)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["next"], 7)
        self.assertEqual(fields["ready"], 2)
        lines = text(out)
        self.assertIn("next landing: #7", lines)
        self.assertIn("standing behind #7", lines)
        self.assertIn("main: green at main1", lines)
        # The reads fired the watcher's own settled events too.
        events = [json.loads(line) for line in Path(self.sink).read_text().splitlines()]
        self.assertEqual({event["pr"] for event in events}, {7, 9})

    def test_red_on_main_is_carried_not_taxed(self):
        self.register(7)
        self.put("pr-7-check-runs.json", read(
            ("tests", "completed", "failure"), ("build", "completed", "success"), sha="h7"))
        self.put("pr-7-read.json", pr_read("h7"))
        main = self.put("main.json", read(
            ("tests", "completed", "failure"), ("build", "completed", "success")))
        (status, fields), out = self.queue(main_read=main)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["next"], 0)
        self.assertEqual(fields["residuals"], 1)
        self.assertEqual(fields["carried"], 1)
        lines = text(out)
        self.assertIn("carried to the residuals item, not taxed to this PR", lines)
        self.assertIn("residuals item: 1 carried red(s) standing", lines)
        state = json.loads(Path(self.state).read_text())
        self.assertEqual([row["name"] for row in state["residuals"][REPO]["runs"]], ["tests"])
        events = [json.loads(line) for line in Path(self.sink).read_text().splitlines()]
        carried = [e for e in events if e.get("transition") == "residual-carried"]
        self.assertEqual(len(carried), 1)
        self.assertEqual(carried[0]["run"], "tests")

        # The fix lands forward: main's next settled read is green,
        # the carried run clears, and the PR's re-read is its own.
        main2 = self.put("main2.json", read(*GREEN, sha="main2"))
        (status, fields), out = self.queue(main_read=main2)
        self.assertEqual(fields["residuals"], 0)
        self.assertEqual(fields["cleared"], 1)
        self.assertIn("main: green at main2", text(out))

    def test_missing_read_stands_unknown_and_blocks_nothing(self):
        self.register(7)
        self.register(9)
        self.put("pr-9-check-runs.json", read(*GREEN, sha="h9"))
        nine = pr_read("h9")
        nine["number"] = 9
        self.put("pr-9-read.json", nine)
        (status, fields), out = self.queue()
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["next"], 9)
        self.assertIn("#7: unknown", text(out))
        self.assertIn("no settled read of the base branch stands", text(out))

    def test_unreadable_main_read_refuses(self):
        self.register(7)
        bad = self.root / "bad.json"
        bad.write_text("not json")
        ctx, out = ctx_for("watch", "queue", repo=REPO, reads=str(self.reads),
                           main_read=str(bad), destination="", state=self.state,
                           sink=self.sink)
        status, fields = watchqueue.queue(ctx)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "bad-read")

    def test_bad_repo_refuses(self):
        ctx, out = ctx_for("watch", "queue", repo="noslash", reads="",
                           main_read="", destination="", state=self.state, sink="")
        status, fields = watchqueue.queue(ctx)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "bad-registration")


if __name__ == "__main__":
    unittest.main()
