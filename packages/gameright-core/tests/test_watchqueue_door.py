from watchqueuekit import *  # noqa: F401,F403
import json
import tempfile
import unittest
from pathlib import Path
from gameright.core import definitions, watch, watchqueue, watchverdict
from watchqueuekit import GREEN, REPO, ctx_for, pr_read, read, text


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

    def test_queue_states_next_and_behind(self):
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
