from queueadapterkit import *  # noqa: F401,F403
import unittest
from datetime import datetime, timedelta, timezone
from gameright.signal.queue_adapter import (
    CHAIN_STALLED, JOB_FAILED, JOB_FINISHED, JOB_QUEUED, JOB_REPEATING,
    JOB_STARTED, TENANT_IDLE, TENANT_VERIFICATION_ONLY, DictQueueSource,
    LiveQueueSource, QueueAdapter, QueueConfig, QueueReadError,
    classify_job, live_ps, snapshot_from_state, JobRecord, watch_ps)
from queueadapterkit import CHAIN_ROUTES, Clock, HOUSE, chain_entry, entry, job, result, types


class ChainStallTests(unittest.TestCase):
    """gpu.chain_stalled (issue #1326): a staged entry on a
    declared chain route, not running past the declaration's
    window, fires once — with the release-condition carve-out
    for a live predecessor."""

    def setUp(self):
        self.clock = Clock()
        self.clock.now = datetime(2026, 12, 17, 10, 35,
                                  tzinfo=timezone.utc)
        self.source = DictQueueSource({}, clock=self.clock)
        self.adapter = QueueAdapter(self.source, config=HOUSE)

    def poll(self, state, minutes=1):
        self.clock.step(minutes)
        self.source.set_state(state)
        return self.adapter.poll()

    def state(self, entries, **over):
        state = {"staged": entries, "chain_routes": CHAIN_ROUTES}
        state.update(over)
        return state

    def test_chain_entry_past_the_window_fires_once(self):
        self.assertEqual(self.poll({}), [])  # baseline
        staged = [chain_entry()]  # staged 04:58, clock now ~05:02
        self.assertNotIn(CHAIN_STALLED, types(self.poll(self.state(staged))))
        events = self.poll(self.state(staged), minutes=10)
        stalled = [e for e in events if e.type == CHAIN_STALLED]
        self.assertEqual(len(stalled), 1)
        ev = stalled[0]
        self.assertEqual(ev.refs["route"], "chain-route")
        self.assertEqual(ev.refs["window_minutes"], 10)
        self.assertEqual(ev.refs["entry_class"], "cpu")
        self.assertEqual(ev.sub_contact, "DepthDriver HQ")
        self.assertEqual(
            ev.source_key,
            "gpu-queue:entry:chain-1:chain-stalled:"
            "2026-12-17T04:30:00-06:00")
        # Once per episode: standing past the window re-fires never.
        self.assertNotIn(CHAIN_STALLED,
                         types(self.poll(self.state(staged), minutes=10)))

    def test_undeclared_route_entry_never_fires(self):
        self.assertEqual(self.poll({}), [])
        staged = [entry("plain-1", route="some-other-route")]
        events = self.poll(self.state(staged), minutes=30)
        self.assertNotIn(CHAIN_STALLED, types(events))

    def test_no_declaration_record_no_fire(self):
        self.assertEqual(self.poll({}), [])
        events = self.poll({"staged": [chain_entry()]}, minutes=30)
        self.assertNotIn(CHAIN_STALLED, types(events))

    def test_baseline_primes_a_standing_stall_silently(self):
        # First whole read at a clock already past the window:
        # standing state emits nothing.
        self.clock.step(30)
        self.source.set_state(self.state([chain_entry()]))
        self.assertEqual(self.adapter.poll(), [])
        self.assertNotIn(CHAIN_STALLED,
                         types(self.poll(self.state([chain_entry()]))))

    def test_live_predecessor_entry_shelters_the_successor(self):
        self.assertEqual(self.poll({}), [])
        pred = entry("pred-1")
        succ = chain_entry("chain-succ", after_entry="pred-1")
        events = self.poll(self.state([pred, succ]), minutes=30)
        self.assertNotIn(CHAIN_STALLED, types(events))

    def test_dead_predecessor_job_is_no_shelter(self):
        self.assertEqual(self.poll({}), [])
        succ = chain_entry("chain-succ", after_job="job-dead")
        done = [{"job": job("job-dead"),
                 "result": result("job-dead", status="failed")}]
        events = self.poll(self.state([succ], done=done), minutes=30)
        self.assertIn(CHAIN_STALLED, types(events))

    def test_live_predecessor_job_shelters_the_successor(self):
        self.assertEqual(self.poll({}), [])
        succ = chain_entry("chain-succ", after_job="job-live")
        running_cpu = [job("job-live", class_effective="cpu")]
        events = self.poll(
            self.state([succ], running_cpu=running_cpu), minutes=30)
        self.assertNotIn(CHAIN_STALLED, types(events))

    def test_dispatched_chain_entry_is_not_stalled(self):
        self.assertEqual(self.poll({}), [])
        gone = chain_entry(status="dispatched",
                           dispatched_job_id="job-a")
        events = self.poll(self.state([gone]), minutes=30)
        self.assertNotIn(CHAIN_STALLED, types(events))
