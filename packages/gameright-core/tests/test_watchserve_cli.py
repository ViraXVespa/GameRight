from watchservekit import *  # noqa: F401,F403
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from gameright.core import definitions, watch, watchserve, watchverdict
from watchservekit import FIXTURES, ctx_for, text


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.state = str(Path(self.tmp.name) / "watch.json")

    def tearDown(self):
        self.tmp.cleanup()

    def test_register_list_unregister_roundtrip(self):
        ctx, out = ctx_for("watch", "register", repo="example/repo", pr=7,
                           destination="test-desk", branch="feature",
                           state=self.state)
        status, _ = watch.register(ctx)
        self.assertEqual(status, "PASS")
        self.assertIn("example/repo #7", text(out))

        ctx, out = ctx_for("watch", "list", state=self.state)
        status, fields = watch.registrations(ctx)
        self.assertEqual(status, "INFO")
        self.assertEqual(fields["registrations"], 1)
        self.assertIn("test-desk", text(out))

        ctx, _ = ctx_for("watch", "unregister", repo="example/repo", pr=7,
                         state=self.state)
        status, _ = watch.unregister(ctx)
        self.assertEqual(status, "PASS")

        ctx, out = ctx_for("watch", "unregister", repo="example/repo", pr=7,
                           state=self.state)
        status, _ = watch.unregister(ctx)
        self.assertEqual(status, "FAIL")  # never registered: plain words
        self.assertIn("no registration stands", text(out))

    def test_register_refuses_missing_destination(self):
        ctx, out = ctx_for("watch", "register", repo="example/repo", pr=7,
                           destination="", branch="", state=self.state)
        status, _ = watch.register(ctx)
        self.assertEqual(status, "FAIL")
        self.assertIn("--destination", text(out))
        self.assertFalse(Path(self.state).exists())

    def test_reconcile_command_appends_the_event(self):
        ctx, _ = ctx_for("watch", "register", repo="example/repo", pr=7,
                         destination="test-desk", branch="feature",
                         state=self.state)
        watch.register(ctx)
        sink = str(Path(self.tmp.name) / "events.jsonl")
        ctx, out = ctx_for("watch", "reconcile", repo="example/repo", pr=7,
                           check_runs=str(FIXTURES / "reconcile_green.json"),
                           state=self.state, sink=sink)
        status, fields = watch.reconcile(ctx)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["events"], 1)
        lines = Path(sink).read_text().strip().splitlines()
        self.assertEqual(len(lines), 1)
        self.assertEqual(json.loads(lines[0])["source"], "reconcile")

    def test_reconcile_command_with_a_pr_read_fires_the_transition(self):
        ctx, _ = ctx_for("watch", "register", repo="example/repo", pr=7,
                         destination="test-desk", branch="feature",
                         state=self.state)
        watch.register(ctx)
        sink = str(Path(self.tmp.name) / "events.jsonl")
        ctx, out = ctx_for("watch", "reconcile", repo="example/repo", pr=7,
                           check_runs=str(FIXTURES / "reconcile_green.json"),
                           pr_read=str(FIXTURES / "reconcile_pr_dirty.json"),
                           state=self.state, sink=sink)
        status, fields = watch.reconcile(ctx)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["events"], 2)
        self.assertEqual(fields["transition"], "green-unmergeable")
        self.assertIn("green, unmergeable: main moved", text(out))
        lines = Path(sink).read_text().strip().splitlines()
        self.assertEqual(len(lines), 2)
        transition = json.loads(lines[1])
        self.assertEqual(transition["transition"], "green-unmergeable")
        self.assertEqual(transition["mergeable"], "conflicting")

    def test_reconcile_command_refuses_an_unreadable_pr_read(self):
        ctx, _ = ctx_for("watch", "register", repo="example/repo", pr=7,
                         destination="test-desk", branch="feature",
                         state=self.state)
        watch.register(ctx)
        ctx, out = ctx_for("watch", "reconcile", repo="example/repo", pr=7,
                           check_runs=str(FIXTURES / "reconcile_green.json"),
                           pr_read=str(Path(self.tmp.name) / "missing.json"),
                           state=self.state, sink="")
        status, fields = watch.reconcile(ctx)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "bad-read")
        self.assertIn("PR read", text(out))

    def test_reconcile_command_with_a_base_fact_fires_generated_stale(self):
        ctx, _ = ctx_for("watch", "register", repo="example/repo", pr=7,
                         destination="test-desk", branch="feature",
                         state=self.state)
        watch.register(ctx)
        runs = Path(self.tmp.name) / "runs.json"
        runs.write_text(json.dumps({"check_runs": [
            {"name": "generated", "status": "completed",
             "conclusion": "failure", "head_sha": "aaa111"},
            {"name": "ci", "status": "completed",
             "conclusion": "success", "head_sha": "aaa111"},
        ]}))
        fact = Path(self.tmp.name) / "fact.json"
        fact.write_text(json.dumps({
            "head_sha": "aaa111", "base_head": "ccc333",
            "merge_base": "bbb222",
        }))
        sink = str(Path(self.tmp.name) / "events.jsonl")
        ctx, out = ctx_for("watch", "reconcile", repo="example/repo", pr=7,
                           check_runs=str(runs), base_fact=str(fact),
                           state=self.state, sink=sink)
        status, fields = watch.reconcile(ctx)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["transition"], "generated-stale")
        self.assertIn("red, generated stale: main moved", text(out))
        lines = Path(sink).read_text().strip().splitlines()
        self.assertEqual(len(lines), 2)
        transition = json.loads(lines[1])
        self.assertEqual(transition["transition"], "generated-stale")
        self.assertEqual(transition["base_head"], "ccc333")

    def test_reconcile_command_refuses_an_unreadable_base_fact(self):
        ctx, _ = ctx_for("watch", "register", repo="example/repo", pr=7,
                         destination="test-desk", branch="feature",
                         state=self.state)
        watch.register(ctx)
        ctx, out = ctx_for("watch", "reconcile", repo="example/repo", pr=7,
                           check_runs=str(FIXTURES / "reconcile_green.json"),
                           base_fact=str(Path(self.tmp.name) / "missing.json"),
                           state=self.state, sink="")
        status, fields = watch.reconcile(ctx)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "bad-read")
        self.assertIn("base fact", text(out))

    def test_verdict_command_holds_a_single_delivery(self):
        payload = Path(self.tmp.name) / "one.json"
        delivery = json.loads((FIXTURES / "green.json").read_text())["events"][0]
        payload.write_text(json.dumps(delivery["payload"]))
        ctx, out = ctx_for("watch", "verdict", payload=str(payload),
                           event="check_run", repo="example/repo", pr=7,
                           destination="", signature="")
        status, fields = watchserve.verdict(ctx)
        self.assertEqual(status, "INFO")
        self.assertEqual(fields["events"], 0)
        self.assertIn("held:", text(out))

    def test_serve_refuses_without_a_secret(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            ctx, out = ctx_for("watch", "serve", host="", port=0,
                               state=self.state, sink="", secret_file="")
            status, fields = watchserve.serve(ctx)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "no-secret")
        self.assertIn("GAMERIGHT_WATCH_SECRET", text(out))
