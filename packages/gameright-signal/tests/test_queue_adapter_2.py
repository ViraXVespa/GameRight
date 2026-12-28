from queueadapterkit import *  # noqa: F401,F403
from gameright.signal.queue_adapter import (
    CHAIN_STALLED, JOB_FAILED, JOB_FINISHED, JOB_QUEUED, JOB_REPEATING,
    JOB_STARTED, TENANT_IDLE, TENANT_VERIFICATION_ONLY, DictQueueSource,
    LiveQueueSource, QueueAdapter, QueueConfig, QueueReadError,
    classify_job, live_ps, snapshot_from_state, JobRecord, watch_ps)
from queueadapterkit import entry, job, result, types


class AdapterSequences_part2:
    def test_watch_waiting_or_dead_holds_nothing(self):
        waiting = {"live": True, "pid": 4242,
                   "started": "2026-12-17T04:40:00-06:00",
                   "activity": {"kind": "waiting", "case": None,
                                "label": None, "since": None}}
        dead = {"live": False, "pid": 4242,
                "started": "2026-12-17T04:40:00-06:00",
                "activity": {"kind": "running",
                             "case": "action:smooth@enemy/model",
                             "label": "Make the body pictures",
                             "since": "2026-12-17T05:01:00-06:00"}}
        self.poll({})
        # A live watch between cases holds nothing.
        self.assertEqual(types(self.poll({"staged": [entry()],
                                          "watch": waiting})),
                         [JOB_QUEUED])
        # A dead holder's record is no tenancy, however its last
        # activity read.
        self.assertEqual(self.poll({"staged": [entry()],
                                    "watch": dead}), [])

    def test_job_movements_carry_the_job_in_their_refs(self):
        # GR #2470: the serve composes the job's resource
        # row from refs["job"] — the job's declared kind,
        # its submitter, its submit's own stamp. A movement
        # published without it composes a row with the kind
        # and the submitter standing empty.
        direct = job("job-a", kind="dd", submitted_by="dd-seat")
        events = self.poll({"pending": [direct]})
        self.assertEqual(types(events), [JOB_QUEUED])
        carried = events[0].refs["job"]
        self.assertEqual(carried["id"], "job-a")
        self.assertEqual(carried["kind"], "dd")
        self.assertEqual(carried["submitted_by"], "dd-seat")
        self.assertEqual(carried["created_at"],
                         "2026-12-17T04:59:00-06:00")
        self.assertEqual(carried["issue"], "DepthDriver#2340")

    def test_queue_tenant_stands_over_the_watch(self):
        # Both surfaces occupied: the queue job is the tenant of
        # record and the watch form does not double the signal.
        smoke = job("job-smoke", kind="dd", args=["smoke", "--coverage"],
                    issue=None, title="smoke re-earn drain")
        watch = {"live": True, "pid": 4242,
                 "started": "2026-12-17T04:40:00-06:00",
                 "activity": {"kind": "running",
                              "case": "action:smooth@enemy/model",
                              "label": "Make the body pictures",
                              "since": "2026-12-17T05:01:00-06:00"}}
        self.poll({"running": [smoke]})
        events = self.poll({"running": [smoke], "staged": [entry()],
                            "watch": watch})
        self.assertEqual(types(events),
                         [JOB_QUEUED, TENANT_VERIFICATION_ONLY])
        self.assertEqual(events[-1].refs["tenant_source"], "queue")
        self.assertEqual(events[-1].refs["tenant_job"], "job-smoke")

    def test_degraded_watch_section_freezes_its_record(self):
        watch = {"live": True, "pid": 4242,
                 "started": "2026-12-17T04:40:00-06:00",
                 "activity": {"kind": "running",
                              "case": "action:smooth@enemy/model",
                              "label": "Make the body pictures",
                              "since": "2026-12-17T05:01:00-06:00"}}
        self.poll({})
        fired = self.poll({"staged": [entry()], "watch": watch})
        self.assertEqual(types(fired),
                         [JOB_QUEUED, TENANT_VERIFICATION_ONLY])
        # The watch section fails to read: its last good record
        # freezes — the standing condition neither re-fires nor
        # clears on a section the read could not carry.
        self.clock.step()
        self.source.set_state({"staged": [entry()]},
                              sections_ok={"watch": False})
        self.assertEqual(self.adapter.poll(), [])

    def test_repeating_job_is_named_once_per_recurrence(self):
        self.poll({"running": [job()]})           # baseline, running
        failed = self.poll({"done": [{"job": job(), "result": result(
            status="failed", exit_code=1, reason="wedge")}]})
        self.assertEqual(types(failed), [JOB_FAILED, TENANT_IDLE])
        again = self.poll({"running": [job()],
                           "done": [{"job": job(), "result": result(
                               status="failed", exit_code=1,
                               reason="wedge")}]})
        self.assertEqual(types(again), [JOB_REPEATING])
        self.assertEqual(again[0].refs["prior_result_status"], "failed")
        self.assertEqual(self.poll({"running": [job()],
                                    "done": [{"job": job(), "result":
                                              result(status="failed",
                                                     exit_code=1,
                                                     reason="wedge")}]}),
                         [])

    def test_outage_is_unknown_never_idle_and_recovery_completes(self):
        self.poll({})
        self.source.set_state(None)
        self.clock.step()
        self.assertEqual(self.adapter.poll(), [])
        health = self.adapter.health()
        self.assertFalse(health["last_poll_ok"])
        self.assertIsNotNone(health["last_error"])
        # During the outage a whole job lived and died unseen.
        done = self.poll({"done": [{"job": job(), "result": result()}]})
        self.assertEqual(types(done),
                         [JOB_QUEUED, JOB_STARTED, JOB_FINISHED])
        self.assertTrue(all(e.refs.get("catch_up") in (True, None)
                            for e in done))
        self.assertEqual(done[0].refs["catch_up"], True)
        self.assertTrue(self.adapter.health()["last_poll_ok"])
        self.assertEqual(self.poll(
            {"done": [{"job": job(), "result": result()}]}), [])

    def test_cold_start_baseline_emits_nothing(self):
        first = self.poll({
            "running": [job()],
            "staged": [entry()],
            "done": [{"job": job("job-old"),
                      "result": result("job-old")}],
        })
        self.assertEqual(first, [])
        # But its transitions still diff from the baseline.
        done = self.poll({
            "staged": [entry()],
            "done": [{"job": job("job-old"),
                      "result": result("job-old")},
                     {"job": job(), "result": result()}],
        })
        self.assertEqual(types(done), [JOB_FINISHED])
