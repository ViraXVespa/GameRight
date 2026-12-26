from __future__ import annotations
from domainservekit import *  # noqa: F401,F403
import os
import unittest
from gameright.signal import publish
from domainservekit import _Http, _StubWriter, _bare_serve, _free_port


class RouteEventTests(unittest.TestCase):
    """The publication routing's dispositions, by type."""

    def setUp(self):
        self.writer = _StubWriter()
        self.serve = _bare_serve(self.writer)

    def test_worker_lifecycle_lands_through_worker_event(self):
        writes, unmapped = self.serve.route_event(
            {"type": "worker.started", "worker": "seat-1", "refs": {}})
        self.assertEqual(writes, ["worker.stubbed"])
        self.assertEqual(unmapped, [])
        self.assertEqual(self.writer.calls,
                         [("worker_event", "worker.started")])

    def test_heartbeat_missed_takes_the_death_turn(self):
        writes, unmapped = self.serve.route_event(
            {"type": "worker.heartbeat_missed", "worker": "seat-1",
             "refs": {}})
        self.assertEqual(writes, ["worker.stubbed"])
        self.assertEqual(self.writer.calls,
                         [("worker_event", "worker.died")])

    def test_journal_only_worker_data_is_named_unmapped(self):
        for etype in ("worker.screen", "worker.activity"):
            writes, unmapped = self.serve.route_event(
                {"type": etype, "worker": "seat-1", "refs": {}})
            self.assertEqual(writes, [])
            self.assertEqual(unmapped, [etype])
        self.assertEqual(self.writer.calls, [])

    def test_gpu_job_movements_land_on_the_resource_queue(self):
        event = {
            "type": "gpu.job_failed", "occurred_at": 1_700_000_000.0,
            "refs": {"job": {"id": "j1", "kind": "mesh",
                             "issue": "DepthDriver#1013",
                             "created_at": "2026-12-22T00:00:00Z",
                             "feeder_entry": "feeder-1"}},
        }
        writes, unmapped = self.serve.route_event(event)
        self.assertEqual(writes, ["resource.stubbed"])
        self.assertEqual(unmapped, [])
        self.assertEqual(self.writer.calls,
                         [("resource_transition", "gpu", "failed")])

    def test_gpu_channel_derivations_are_named_unmapped(self):
        for etype in ("gpu.tenant_idle", "gpu.tenant_verification_only",
                      "gpu.chain_stalled"):
            writes, unmapped = self.serve.route_event(
                {"type": etype, "refs": {}})
            self.assertEqual(writes, [])
            self.assertEqual(unmapped, [etype])

    def test_trigger_fired_lands_through_trigger_firing(self):
        writes, unmapped = self.serve.route_event(
            {"type": "trigger.fired",
             "refs": {"trigger": "queue-poller", "outcome": "failed",
                      "detail": "the read refused"}})
        self.assertEqual(writes, ["trigger.stubbed"])
        self.assertEqual(self.writer.calls,
                         [("trigger_firing", "queue-poller", "failed")])

    def test_an_unknown_type_is_named_never_dropped(self):
        writes, unmapped = self.serve.route_event(
            {"type": "staffing.wake", "refs": {}})
        self.assertEqual(writes, [])
        self.assertEqual(unmapped, ["staffing.wake"])


class ComposedJournalServeTests(unittest.TestCase):
    """The journal serve's composed stand-up, in its
    unchanged form (GR #1813's second acceptance leg):
    ``serve()`` over a journal in a temp dir opens it and
    serves the journal form — the health answer carries
    the journal's fields, a publication appends, the feed
    and the state fold read it back. No Postgres stands
    for this proof: the JSONL backend carries it."""

    def test_the_journal_serve_stands_as_it_always_has(self):
        import tempfile
        import threading
        import time

        from gameright.signal.tokens import TokenStore

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        journal_path = os.path.join(tmp.name, "journal.jsonl")
        tokens_path = os.path.join(tmp.name, "tokens.json")
        token = TokenStore(tokens_path).issue("gameright")
        port = _free_port()
        thread = threading.Thread(
            target=publish.serve,
            args=(journal_path, tokens_path, "test-secret",
                  "127.0.0.1", port),
            daemon=True, name="composed-journal-serve")
        thread.start()
        http = _Http(f"http://127.0.0.1:{port}", token)

        answer = http.wait_for_health()
        self.assertIn("events", answer)
        self.assertIn("chain_ok", answer)
        self.assertNotIn("domain", answer)

        status, answer = http.call("POST", "/events", {
            "type": "worker.started", "source_key": "composed:journal:1",
            "worker": "seat-1", "sub_contact": "GameRight",
            "occurred_at": time.time(),
            "refs": {"issue_ref": "GameRight#1813"},
            "summary": "Worker seat-1 started.",
        })
        self.assertEqual(status, 202)
        self.assertTrue(answer["inserted"])

        status, answer = http.call("GET", "/feed")
        self.assertEqual(status, 200)
        self.assertEqual(len(answer["events"]), 1)
        self.assertEqual(answer["journalTotal"], 1)

        status, answer = http.call("GET", "/state")
        self.assertEqual(status, 200)
        self.assertIn("state", answer)
