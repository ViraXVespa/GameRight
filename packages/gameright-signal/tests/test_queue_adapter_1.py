from queueadapterkit import *  # noqa: F401,F403
import unittest
from datetime import datetime, timedelta, timezone
from gameright.signal.queue_adapter import (
    CHAIN_STALLED, JOB_FAILED, JOB_FINISHED, JOB_QUEUED, JOB_REPEATING,
    JOB_STARTED, TENANT_IDLE, TENANT_VERIFICATION_ONLY, DictQueueSource,
    LiveQueueSource, QueueAdapter, QueueConfig, QueueReadError,
    classify_job, live_ps, snapshot_from_state, JobRecord, watch_ps)
from queueadapterkit import Clock, HOUSE, entry, job, result, types
from test_queue_adapter_2 import AdapterSequences_part2


class AdapterSequences(unittest.TestCase, AdapterSequences_part2):

    def setUp(self):
        self.clock = Clock()
        self.source = DictQueueSource({}, clock=self.clock)
        self.adapter = QueueAdapter(self.source, config=HOUSE)

    def poll(self, state):
        self.clock.step()
        self.source.set_state(state)
        return self.adapter.poll()

    def test_direct_job_lifecycle_fires_once_each_in_order(self):
        self.assertEqual(self.poll({}), [])  # baseline
        self.assertEqual(types(self.poll({"pending": [job()]})),
                         [JOB_QUEUED])
        self.assertEqual(self.poll({"pending": [job()]}), [])
        self.assertEqual(types(self.poll({"running": [job()]})),
                         [JOB_STARTED])
        done = self.poll({"done": [{"job": job(), "result": result()}]})
        # The finish and the channel going idle are one poll's two
        # facts: the job's terminal event, then the tenant edge.
        self.assertEqual(types(done), [JOB_FINISHED, TENANT_IDLE])
        self.assertEqual(self.poll(
            {"done": [{"job": job(), "result": result()}]}), [])
        finished = done[0]
        self.assertEqual(finished.provenance, "observed")
        self.assertEqual(finished.ingress, "gpu-queue")
        self.assertEqual(finished.repo, "DepthDriver")
        self.assertEqual(finished.sub_contact, "DepthDriver HQ")
        self.assertEqual(finished.worker, "hq-worker")
        self.assertEqual(finished.refs["job_class"], "productive")
        self.assertEqual(finished.refs["result_status"], "succeeded")
        self.assertIsNone(finished.refs["staged_next"])
        self.assertEqual(
            finished.occurred_at,
            datetime.fromisoformat("2026-12-17T05:09:00-06:00")
            .timestamp())
        self.assertEqual(finished.source_key,
                         "gpu-queue:job:job-a:result:"
                         "2026-12-17T05:09:00-06:00")

    def test_feeder_job_announced_once_at_staging(self):
        self.assertEqual(self.poll({}), [])
        self.assertEqual(types(self.poll({"staged": [entry()]})),
                         [JOB_QUEUED])
        dispatched = entry(status="dispatched", job_id="job-a")
        # The dispatch and the job file land together: no second
        # queued event for the same movement.
        self.assertEqual(self.poll({"staged": [dispatched],
                                    "pending": [job(feeder_entry="entry-1")]}),
                         [])
        self.assertEqual(types(self.poll(
            {"staged": [dispatched],
             "running": [job(feeder_entry="entry-1")]})), [JOB_STARTED])

    def test_finish_names_the_staged_successor(self):
        self.poll({})
        self.poll({"running": [job()],
                   "staged": [entry("entry-2")]})
        done = self.poll({"done": [{"job": job(), "result": result()}],
                          "staged": [entry("entry-2")]})
        self.assertEqual(types(done), [JOB_FINISHED])
        self.assertEqual(done[0].refs["staged_next"], "entry-2")

    def test_finish_with_no_successor_fires_tenant_idle_once(self):
        self.poll({})
        self.poll({"running": [job()]})
        done = self.poll({"done": [{"job": job(), "result": result()}]})
        self.assertEqual(types(done), [JOB_FINISHED, TENANT_IDLE])
        # The none-staged signal names its owner (issue #1251):
        # the terminal event and the idle edge both carry the
        # deployment's declared staging owner in their refs,
        # and the idle summary names it in prose.
        self.assertEqual(done[0].refs["staging_owner"], "DepthDriver")
        self.assertEqual(done[1].refs["staging_owner"], "DepthDriver")
        self.assertIn("Staging owner: DepthDriver", done[1].summary)
        self.assertEqual(self.poll(
            {"done": [{"job": job(), "result": result()}]}), [])

    def test_idle_names_no_owner_when_none_is_declared(self):
        # An unconfigured deployment ships no owner: the refs
        # carry None and the summary names nobody — an unnamed
        # owner is honest, a baked-in one is not.
        clock = Clock()
        source = DictQueueSource({}, clock=clock)
        adapter = QueueAdapter(source, config=QueueConfig())

        def poll(state):
            clock.step()
            source.set_state(state)
            return adapter.poll()

        poll({})
        poll({"running": [job()]})
        done = poll({"done": [{"job": job(), "result": result()}]})
        self.assertEqual(types(done), [JOB_FINISHED, TENANT_IDLE])
        self.assertIsNone(done[0].refs["staging_owner"])
        self.assertIsNone(done[1].refs["staging_owner"])
        self.assertNotIn("Staging owner", done[1].summary)

    def test_failed_job_carries_its_reason(self):
        self.poll({})
        self.poll({"running": [job()]})
        failed = self.poll({"done": [{"job": job(), "result": result(
            status="failed", exit_code=3, reason="ComfyUI died")}]})
        self.assertEqual(types(failed), [JOB_FAILED, TENANT_IDLE])
        self.assertEqual(failed[0].refs["exit_code"], 3)
        self.assertEqual(failed[0].refs["reason"], "ComfyUI died")
        self.assertIn("ComfyUI died", failed[0].summary)

    def test_verification_tenant_while_productive_waits(self):
        smoke = job("job-smoke", kind="dd", args=["smoke", "--coverage"],
                    issue=None, title="smoke re-earn drain")
        self.poll({"running": [smoke]})
        events = self.poll({"running": [smoke], "staged": [entry()]})
        self.assertEqual(types(events),
                         [JOB_QUEUED, TENANT_VERIFICATION_ONLY])
        self.assertEqual(events[-1].refs["tenant_job"], "job-smoke")
        self.assertEqual(events[-1].refs["tenant_source"], "queue")
        self.assertEqual(events[-1].refs["waiting_job"], "entry-1")
        # Standing condition: no re-fire while it merely persists.
        self.assertEqual(self.poll({"running": [smoke],
                                    "staged": [entry()]}), [])

    def test_watch_tenant_while_productive_waits(self):
        # The resident watcher's tenancy never enters the queue
        # (issue #1251): its own record — a live holder, activity
        # running a case — is the observable surface, and the
        # ordering signal fires from it in the same event form.
        watch = {"live": True, "pid": 4242,
                 "started": "2026-12-17T04:40:00-06:00",
                 "activity": {"kind": "running",
                              "case": "action:smooth@enemy/model",
                              "label": "Make the body pictures",
                              "since": "2026-12-17T05:01:00-06:00"}}
        self.poll({})
        events = self.poll({"staged": [entry()], "watch": watch})
        self.assertEqual(types(events),
                         [JOB_QUEUED, TENANT_VERIFICATION_ONLY])
        fired = events[-1]
        self.assertEqual(fired.refs["tenant_source"], "smoke-watch")
        self.assertEqual(fired.refs["tenant_job"],
                         "smoke-watch:action:smooth@enemy/model")
        self.assertEqual(fired.refs["watch_case"],
                         "action:smooth@enemy/model")
        self.assertEqual(fired.refs["job_class"], "verification")
        self.assertEqual(fired.refs["waiting_job"], "entry-1")
        self.assertIn("resident smoke watch", fired.summary)
        # Standing condition: no re-fire while it merely persists.
        self.assertEqual(self.poll({"staged": [entry()],
                                    "watch": watch}), [])
