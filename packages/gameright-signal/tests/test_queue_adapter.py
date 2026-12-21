"""The GPU queue adapter (§3.2) against scripted queue movement —
the fixture-queue shape of the §9 movement suite, queue items.

Record shapes are the queue's own, taken from live specimens: job
files as laptop-queue.py's submit writes them, feeder entries as
gpu_feeder.py stages them, result records as the runner stamps
them.
"""

import json
import unittest
from datetime import datetime, timedelta, timezone

from gameright.signal.queue_adapter import (
    CHAIN_STALLED, JOB_FAILED, JOB_FINISHED, JOB_QUEUED, JOB_REPEATING,
    JOB_STARTED, TENANT_IDLE, TENANT_VERIFICATION_ONLY, DictQueueSource,
    LiveQueueSource, QueueAdapter, QueueConfig, QueueReadError,
    classify_job, live_ps, snapshot_from_state, JobRecord, watch_ps)

T0 = datetime(2026, 12, 17, 5, 0, tzinfo=timezone.utc)

# This house's deployment, declared as configuration: the host
# and queue directory the live source reads, the coordinator
# that owns DepthDriver's queue work, the staged registry's
# surface name, the run shape this deployment counts as
# verification, and the desk that owns the channel's staging
# (derived from the standing staffing record — the desk
# holding the GPU pool). The adapter ships none of these as
# defaults.
HOUSE = QueueConfig(
    host="vira-laptop",
    queue_dir=r"C:\Users\Vira\Muse\queue",
    ssh_config="/home/hatch/.ssh/config",
    queue_repo="DepthDriver",
    sub_contacts={"DepthDriver": "DepthDriver HQ"},
    staged_surface="feeder",
    verification_markers=(("dd", "smoke"),),
    staging_owner="DepthDriver",
)


class Clock:
    def __init__(self):
        self.now = T0

    def __call__(self):
        return self.now

    def step(self, minutes=1):
        self.now += timedelta(minutes=minutes)
        return self.now


def job(job_id="job-a", **overrides):
    data = {
        "id": job_id,
        "title": f"DD #2340 specimen run {job_id}",
        "submitted_by": "hq-worker",
        "created_at": "2026-12-17T04:59:00-06:00",
        "priority": 2,
        "timeout_minutes": 240,
        "checkout": {"mode": "as-is"},
        "kind": "script",
        "issue": "DepthDriver#2340",
    }
    data.update(overrides)
    return data


def result(job_id="job-a", **overrides):
    data = {
        "id": job_id,
        "title": f"DD #2340 specimen run {job_id}",
        "submitted_by": "hq-worker",
        "kind": "script",
        "status": "succeeded",
        "exit_code": 0,
        "reason": None,
        "started_at": "2026-12-17T05:00:10-06:00",
        "finished_at": "2026-12-17T05:09:00-06:00",
    }
    data.update(overrides)
    return data


def entry(entry_id="entry-1", **overrides):
    data = {
        "id": entry_id,
        "title": f"DD #2340 staged run {entry_id}",
        "staged_at": "2026-12-17T04:58:00-06:00",
        "priority": 2,
        "kind": "script",
        "status": "staged",
        "issue": "DepthDriver#2340",
        "submitted_by": "hq-worker",
        "script": entry_id + ".ps1",
    }
    data.update(overrides)
    return data


def types(events):
    return [e.type for e in events]


class AdapterSequences(unittest.TestCase):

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


class DegradedSections(unittest.TestCase):
    """A section that fails to read freezes; it never empties."""

    def test_baseline_waits_for_one_whole_read(self):
        clock = Clock()
        source = DictQueueSource({}, clock=clock)
        adapter = QueueAdapter(source)
        source.set_state({"staged": [entry()]},
                         sections_ok={"staged": False})
        self.assertEqual(adapter.poll(), [])
        self.assertEqual(adapter.health()["degraded_sections"],
                         ["staged"])
        # The first whole read primes silently, history and all.
        clock.step()
        source.set_state({"staged": [entry()]})
        self.assertEqual(adapter.poll(), [])
        # Movement after the whole baseline announces normally.
        clock.step()
        source.set_state({"staged": [entry(), entry(id="entry-2")]})
        self.assertEqual(types(adapter.poll()), [JOB_QUEUED])

    def test_degraded_section_freezes_then_recovers_quietly(self):
        clock = Clock()
        source = DictQueueSource({"staged": [entry()]}, clock=clock)
        adapter = QueueAdapter(source)
        adapter.poll()
        # The registry read degrades and the entry is invisible:
        # no phantom vanishing, no events.
        clock.step()
        source.set_state({}, sections_ok={"staged": False})
        self.assertEqual(adapter.poll(), [])
        # While degraded, a second entry is staged (unseen).
        clock.step()
        source.set_state({"staged": [entry(), entry(id="entry-2")]},
                         sections_ok={"staged": False})
        self.assertEqual(adapter.poll(), [])
        # Recovery announces only the genuinely new entry — the
        # standing one does not flood back as catch-up.
        clock.step()
        source.set_state({"staged": [entry(), entry(id="entry-2")]})
        events = adapter.poll()
        self.assertEqual(types(events), [JOB_QUEUED])
        self.assertEqual(events[0].refs["feeder_entry"], "entry-2")


class BaselineOverLiveShapedRegistry(unittest.TestCase):
    """Regression, from the first live read (2026-12-17): a
    baseline taken over a registry whose entries already stand
    dispatched must absorb them — entry id and job id alike — so
    no standing history re-announces on the next poll."""

    def test_dispatched_history_stays_absorbed(self):
        clock = Clock()
        state = {"staged": [entry(status="dispatched",
                                  job_id="job-old")],
                 "done": [{"job": job(id="job-old"),
                           "result": result(id="job-old")}]}
        source = DictQueueSource(state, clock=clock)
        adapter = QueueAdapter(source)
        self.assertEqual(adapter.poll(), [])
        clock.step()
        self.assertEqual(adapter.poll(), [])
        clock.step()
        self.assertEqual(adapter.poll(), [])


class JournalBinding(unittest.TestCase):
    """The adapter emits the spine's envelope, bound to a journal
    by nothing but the append shape."""

    def test_sink_receives_every_event_poll_returns(self):
        class Sink:
            def __init__(self):
                self.events = []

            def append(self, event):
                self.events.append(event)
                return len(self.events)

        clock = Clock()
        source = DictQueueSource({}, clock=clock)
        sink = Sink()
        adapter = QueueAdapter(source, sink=sink)
        adapter.poll()
        clock.step()
        source.set_state({"pending": [job()]})
        events = adapter.poll()
        self.assertEqual(sink.events, events)
        self.assertEqual(types(sink.events), [JOB_QUEUED])

    def test_dedupe_identity_is_deterministic(self):
        # The same source movement, derived by two adapter
        # instances (a restart between them), keys and ids
        # identically — the journal fires it once.
        def run():
            clock = Clock()
            source = DictQueueSource({}, clock=clock)
            adapter = QueueAdapter(source)
            adapter.poll()
            clock.step()
            source.set_state({"pending": [job()]})
            return adapter.poll()

        first, second = run(), run()
        self.assertEqual([e.dedupe_key for e in first],
                         [e.dedupe_key for e in second])
        self.assertEqual([e.event_id for e in first],
                         [e.event_id for e in second])


class Classification(unittest.TestCase):

    def classify(self, config=HOUSE, **overrides):
        return classify_job(JobRecord.from_dict(job(**overrides)), config)

    def test_explicit_field_wins(self):
        self.assertEqual(self.classify(job_class="verification"),
                         "verification")
        self.assertEqual(self.classify(kind="dd", args=["smoke"],
                                       job_class="productive"),
                         "productive")

    def test_declared_marker_run_is_verification(self):
        # The house deployment declares (dd, smoke) as its
        # verification marker; the shape is the deployment's fact.
        self.assertEqual(self.classify(kind="dd", args=["smoke", "--x"],
                                       issue=None), "verification")

    def test_unconfigured_no_marker_is_declared(self):
        # Shipped defaults carry no deployment's markers: the same
        # run shape is unclassified until a deployment declares it.
        self.assertEqual(self.classify(None, kind="dd", args=["smoke"],
                                       issue=None), "unclassified")
        self.assertEqual(classify_job(
            JobRecord.from_dict(job(kind="dd", args=["smoke"],
                                    issue=None))), "unclassified")

    def test_another_deployments_markers(self):
        other = QueueConfig(verification_markers=(("ci", "verify"),))
        self.assertEqual(self.classify(other, kind="ci",
                                       args=["verify", "--all"],
                                       issue=None), "verification")
        self.assertEqual(self.classify(other, kind="dd", args=["smoke"],
                                       issue=None), "unclassified")

    def test_issue_linked_is_productive(self):
        self.assertEqual(self.classify(), "productive")

    def test_unclassified_never_silently_productive(self):
        self.assertEqual(self.classify(issue=None, kind="command"),
                         "unclassified")

    def test_lane_class_is_a_different_axis(self):
        # DD #2353's class_effective (cpu/gpu lane) says nothing
        # about purpose and must not be read as it.
        self.assertEqual(self.classify(issue=None, kind="command",
                                       class_effective="cpu"),
                         "unclassified")
        self.assertEqual(self.classify(kind="dd", args=["smoke"],
                                       issue=None, class_effective="cpu"),
                         "verification")


class SnapshotShapes(unittest.TestCase):

    def test_snapshot_from_state_keys_done_by_result(self):
        snap = snapshot_from_state({
            "pending": [job("job-p")],
            "running": [job("job-r", started_at="2026-12-17T05:01:00-06:00")],
            "done": [{"job": job("job-d"), "result": result("job-d")}],
            "staged": [entry()],
        }, T0)
        self.assertEqual(set(snap.pending), {"job-p"})
        self.assertEqual(snap.running["job-r"].started_at,
                         "2026-12-17T05:01:00-06:00")
        self.assertEqual(snap.done["job-d"].status, "succeeded")
        self.assertTrue(snap.staged["entry-1"].standing)

    def test_live_source_normalises_the_host_blob(self):
        blob = {
            "pending": [{"job": job("job-p"), "file_created": "x"}],
            "running": [{"job": job("job-r"),
                         "file_created": "2026-12-17T05:01:00-06:00"}],
            "done": [{"job": job("job-d"), "result": result("job-d")}],
            "staged": [entry()],
        }

        class Proc:
            returncode = 0
            stderr = ""
            stdout = "﻿" + json.dumps(blob)

        source = LiveQueueSource(config=HOUSE,
                                 runner=lambda *a, **k: Proc(),
                                 clock=lambda: T0)
        snap = source.snapshot()
        self.assertEqual(snap.running["job-r"].started_at,
                         "2026-12-17T05:01:00-06:00")
        self.assertEqual(set(snap.done), {"job-d"})

    def test_live_source_failure_is_a_read_error(self):
        class Proc:
            returncode = 1
            stderr = "host unreachable"
            stdout = ""

        source = LiveQueueSource(config=HOUSE,
                                 runner=lambda *a, **k: Proc())
        with self.assertRaises(QueueReadError):
            source.snapshot()

    def test_live_source_unconfigured_cannot_read(self):
        # No deployment declared: the read fails as a read error
        # naming the missing configuration — never a silent
        # empty queue, and the runner is never invoked.
        def runner(*a, **k):
            raise AssertionError("runner invoked unconfigured")

        source = LiveQueueSource(runner=runner)
        with self.assertRaises(QueueReadError) as ctx:
            source.snapshot()
        self.assertIn("QueueConfig", str(ctx.exception))

    def test_live_script_carries_the_declared_queue_dir(self):
        script = live_ps(r"C:\Users\Vira\Muse\queue")
        self.assertIn("$q = 'C:\\Users\\Vira\\Muse\\queue'", script)
        other = live_ps("/srv/queue")
        self.assertIn("$q = '/srv/queue'", other)
        self.assertNotIn("Vira", other)
        # The watcher's record never rides this script (its own
        # read, below): no lock path stands in the queue read.
        self.assertNotIn("smoke-watch", script)

    def test_watch_script_carries_the_declared_lock_path(self):
        script = watch_ps(
            r"C:\Users\Vira\AppData\Local\DepthDriver\smoke-watch.lock")
        self.assertIn("smoke-watch.lock", script)
        self.assertNotIn("__WATCH_LOCK__", script)

    def test_live_scripts_stay_inside_the_command_line_budget(self):
        # The host hands the read to its command shell, whose
        # line limit is 8191 chars: the powershell prefix plus
        # the base64 of the UTF-16LE script must fit inside it.
        # Measured live 2026-12-19 (GR #1251's deployment act):
        # the standing queue script encodes to 6,568 and reads;
        # at 8,496 the host refuses the read whole — "The
        # command line is too long" — which is why the watch
        # read rides its own script. Both scripts are held to
        # the budget here so the limit is checked, not
        # discovered.
        import base64
        prefix = "powershell -NoProfile -EncodedCommand "
        for script in (live_ps(r"C:\Users\Vira\Muse\queue"),
                       watch_ps(r"C:\Users\Vira\AppData\Local\Packages"
                                r"\PythonSoftwareFoundation.Python.3.11_qbz5n2kfra8p0"
                                r"\LocalCache\Roaming\DepthDriver\smoke-watch.lock")):
            encoded = base64.b64encode(
                script.encode("utf-16le")).decode("ascii")
            self.assertLessEqual(len(prefix) + len(encoded), 8191)

    def test_live_source_reads_the_watch_in_its_own_read(self):
        queue_blob = {"pending": [], "running": [], "done": [],
                      "staged": []}
        watch_record = {"live": True, "pid": 4242,
                        "started": "2026-12-17T04:40:00-06:00",
                        "activity": {"kind": "running",
                                     "case": "action:smooth@enemy/model",
                                     "since": "2026-12-17T05:01:00-06:00"}}
        replies = [queue_blob, watch_record]

        class Proc:
            returncode = 0
            stderr = ""

            def __init__(self, payload):
                self.stdout = "﻿" + json.dumps(payload)

        def runner(*a, **k):
            return Proc(replies.pop(0))

        config = QueueConfig(
            host="vira-laptop", queue_dir=r"C:\Users\Vira\Muse\queue",
            watch_lock_path=r"C:\Users\Vira\DepthDriver\smoke-watch.lock")
        source = LiveQueueSource(config=config, runner=runner,
                                 clock=lambda: T0)
        snap = source.snapshot()
        self.assertEqual(snap.watch["activity"]["case"],
                         "action:smooth@enemy/model")
        self.assertTrue(snap.sections_ok["watch"])

    def test_live_source_failed_watch_read_degrades_the_section(self):
        queue_blob = {"pending": [], "running": [], "done": [],
                      "staged": []}

        class GoodProc:
            returncode = 0
            stderr = ""
            stdout = "﻿" + json.dumps(queue_blob)

        class BadProc:
            returncode = 1
            stderr = "watch lock record unreadable"
            stdout = ""

        replies = [GoodProc(), BadProc()]

        def runner(*a, **k):
            return replies.pop(0)

        config = QueueConfig(
            host="vira-laptop", queue_dir=r"C:\Users\Vira\Muse\queue",
            watch_lock_path=r"C:\Users\Vira\DepthDriver\smoke-watch.lock")
        source = LiveQueueSource(config=config, runner=runner,
                                 clock=lambda: T0)
        snap = source.snapshot()
        # The queue read stands; the watch section degrades —
        # no record, and no fabricated tenancy.
        self.assertIsNone(snap.watch)
        self.assertFalse(snap.sections_ok["watch"])


CHAIN_ROUTES = {
    "chain-route": {
        "declared_by": "dd-desk",
        "declared_at": "2026-12-17T04:00:00-06:00",
        "window_minutes": 10,
        "issue": "DepthDriver#2340",
    },
}


def chain_entry(entry_id="chain-1", **overrides):
    # Staged 04:30 CST = 10:30 UTC; the ChainStallTests clock
    # stands at 10:35 UTC, so the entry opens 5 minutes into
    # its 10-minute window and the tests step across it.
    data = entry(entry_id, route="chain-route",
                 class_effective="cpu", cpus=2,
                 staged_at="2026-12-17T04:30:00-06:00")
    data.update(overrides)
    return data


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


# The live specimen of GR #1706 (2026-12-21): a job title's em
# dash stands in its host file as UTF-8 E2 80 94 — the queue's
# writer wrote it truly. The pre-cure read script decoded the
# file in the host's ANSI page and emitted the console's OEM
# page, so the dash crossed the wire as the byte triple
# 83 3F 22 (the ANSI-mangled string's OEM encoding: â, a lost
# € standing as ?, the closing quote best-fit as "), and this
# side's strict UTF-8 decode died on byte 0x83 — every poll,
# for a day, the gpu.* derivation dark. The fixtures below
# carry those real byte values.
SPECIMEN_TITLE = ("DD #2176 acceptance re-earn — the 16-entry "
                  "known-answer set under the cured instrument "
                  "(DD #2620, DD #2627, DD #2640)")
EM_DASH_UTF8 = "—".encode("utf-8")
EM_DASH_LEGACY = b"\x83\x3f\x22"


def wire_bytes(blob, legacy=False):
    """The read's document as bytes on the wire: pinned form
    (a UTF-8 BOM and the true UTF-8 document), or the legacy
    form (the same document with the specimen title's em dash
    standing as the byte triple the pre-cure host emitted)."""
    text = json.dumps(blob, ensure_ascii=False)
    if legacy:
        return text.encode("utf-8").replace(
            EM_DASH_UTF8, EM_DASH_LEGACY)
    import codecs
    return codecs.BOM_UTF8 + text.encode("utf-8")


def specimen_blob(done_title=SPECIMEN_TITLE):
    return {
        "pending": [], "running": [], "staged": [],
        "pending_cpu": [], "running_cpu": [], "chain_routes": {},
        "done": [{"job": job("job-2176", title=done_title),
                  "result": result("job-2176", title=done_title)}],
        "sections": {name: True for name in
                     ("pending", "running", "done", "staged",
                      "pending_cpu", "running_cpu", "chain_routes")},
    }


class WireEncoding(unittest.TestCase):
    """GR #1706: the queue read takes the host's stream in the
    encoding it is actually written in, tolerates a legacy
    stream, and never dies on the bytes."""

    def source_over(self, payload):
        class Proc:
            returncode = 0
            stderr = b""
            stdout = payload

        return LiveQueueSource(
            config=HOUSE, runner=lambda *a, **k: Proc(),
            clock=lambda: T0)

    def test_pinned_stream_decodes_the_true_title(self):
        snap = self.source_over(wire_bytes(specimen_blob())).snapshot()
        self.assertEqual(snap.jobs["job-2176"].title, SPECIMEN_TITLE)
        self.assertTrue(all(snap.sections_ok.values()))

    def test_legacy_stream_fails_as_a_named_read_error(self):
        # The specimen's own stream, byte for byte: the OEM
        # page folded the title's closing quote onto the
        # structural quote byte (0x22) inside the string, so
        # the document's JSON itself is broken. It cannot be
        # tolerated into a parse — and it no longer kills the
        # read raw: the failure stands in QueueReadError's
        # named form, which the adapter holds as UNKNOWN.
        source = self.source_over(
            wire_bytes(specimen_blob(), legacy=True))
        with self.assertRaises(QueueReadError):
            source.snapshot()

    def test_merely_misdecoded_stream_parses_whole(self):
        # A legacy stream whose damage is prose only: the
        # title's é written as the single ANSI byte 0xE9.
        # The ladder recovers it whole.
        blob = specimen_blob(done_title="DD café run — job-2176")
        payload = json.dumps(blob, ensure_ascii=False).encode("cp1252")
        snap = self.source_over(payload).snapshot()
        self.assertTrue(all(snap.sections_ok.values()))
        self.assertEqual(snap.jobs["job-2176"].title,
                         "DD café run — job-2176")
        self.assertTrue(snap.done["job-2176"].succeeded)

    def test_undecodable_stream_is_a_read_error(self):
        source = self.source_over(b"\x81\x8d not a document at all")
        with self.assertRaises(QueueReadError):
            source.snapshot()

    def test_runner_decode_error_is_a_read_error(self):
        def runner(*a, **k):
            raise UnicodeDecodeError(
                "utf-8", b"\x83", 0, 1, "invalid start byte")

        source = LiveQueueSource(config=HOUSE, runner=runner)
        with self.assertRaises(QueueReadError):
            source.snapshot()

    def test_decode_ladder(self):
        from gameright.signal.queue_source import decode_host_output
        self.assertEqual(decode_host_output(None), "")
        self.assertEqual(decode_host_output("text"), "text")
        self.assertEqual(
            decode_host_output("café —".encode("utf-8")), "café —")
        self.assertEqual(decode_host_output(b"caf\xe9"), "café")
        # A byte no candidate page carries: replaced, never raised.
        self.assertIn("�", decode_host_output(b"\x81"))

    def test_scripts_pin_the_wire_encoding(self):
        for script in (live_ps(r"C:\Users\Vira\Muse\queue"),
                       watch_ps(r"C:\Users\Vira\DepthDriver"
                                r"\smoke-watch.lock")):
            self.assertIn(
                "[Console]::OutputEncoding = [Text.Encoding]::UTF8",
                script)
            self.assertIn("Get-Content -Raw -Encoding UTF8", script)

    def test_adapter_survives_the_specimen_stream_and_recovers(self):
        # The recovery arc in the defect's own shape: the
        # specimen's legacy stream fails one poll in the named
        # form (no events, the error on the health line, the
        # queue UNKNOWN) — where the pre-cure code let a raw
        # UnicodeDecodeError escape the adapter and kill the
        # loop's cycle. The pinned stream then primes the
        # baseline, and the next diff derives the failure the
        # dark span existed to report.
        standing = specimen_blob()
        standing["done"] = []
        standing["running"] = [{
            "job": job("job-leg", title=SPECIMEN_TITLE),
            "file_created": "2026-12-17T05:01:00-06:00"}]
        fallen = specimen_blob()
        fallen["done"] = [{
            "job": job("job-leg", title=SPECIMEN_TITLE),
            "result": result("job-leg", title=SPECIMEN_TITLE,
                             status="failed", exit_code=1)}]
        payloads = [wire_bytes(specimen_blob(), legacy=True),
                    wire_bytes(standing), wire_bytes(fallen)]

        class Proc:
            returncode = 0
            stderr = b""

            def __init__(self, payload):
                self.stdout = payload

        source = LiveQueueSource(
            config=HOUSE,
            runner=lambda *a, **k: Proc(payloads.pop(0)),
            clock=lambda: T0)
        adapter = QueueAdapter(source, config=HOUSE)
        self.assertEqual(adapter.poll(), [])
        self.assertIsNotNone(adapter.last_error)
        self.assertEqual(adapter.poll(), [])
        self.assertIsNone(adapter.last_error)
        events = adapter.poll()
        self.assertIn(JOB_FAILED, types(events))
        self.assertIsNone(adapter.last_error)


if __name__ == "__main__":
    unittest.main()
