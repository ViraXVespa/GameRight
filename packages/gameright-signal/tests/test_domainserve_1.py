from __future__ import annotations
from domainservekit import *  # noqa: F401,F403
import unittest
from domainservekit import _StubWriter, _bare_serve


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

    def test_gpu_flat_event_without_a_job_is_refused_named(self):
        # GR #2482: a job-less GPU event in the flat shape
        # the adapter published before it carried the job
        # is refused at composition — the crossing form
        # that composed its job from the event's worker
        # and flat refs (GR #2470) is struck, its held
        # population drained. The answer names the
        # refusal and no writer call is made: nothing is
        # written, and no empty kind reaches the table.
        event = {
            "type": "gpu.job_finished", "worker": "dd-seat",
            "occurred_at": 1_700_000_000.0,
            "refs": {"job_id": "job-1", "job_class": "unclassified"},
        }
        writes, unmapped = self.serve.route_event(event)
        self.assertEqual(writes, ["resource.no_job"])
        self.assertEqual(unmapped, [])
        self.assertEqual(self.writer.calls, [])

    def test_heavy_job_movements_land_on_the_heavy_cpu_queue(self):
        event = {
            "type": "heavy.job_started",
            "occurred_at": 1_700_000_000.0,
            "refs": {"job": {"id": "h1", "kind": "suite",
                             "issue": "",
                             "created_at": "2026-12-27T00:00:01Z",
                             "submitted_by": "seat-1"}},
        }
        writes, unmapped = self.serve.route_event(event)
        self.assertEqual(writes, ["resource.stubbed"])
        self.assertEqual(unmapped, [])
        self.assertEqual(self.writer.calls,
                         [("resource_transition", "heavy-cpu",
                           "started")])

    def test_heavy_non_movement_is_named_unmapped(self):
        writes, unmapped = self.serve.route_event(
            {"type": "heavy.tenant_idle", "refs": {}})
        self.assertEqual(writes, [])
        self.assertEqual(unmapped, ["heavy.tenant_idle"])
        self.assertEqual(self.writer.calls, [])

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

