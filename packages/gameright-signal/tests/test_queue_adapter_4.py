from queueadapterkit import *  # noqa: F401,F403
import json
import unittest
from gameright.signal.queue_adapter import (
    CHAIN_STALLED, JOB_FAILED, JOB_FINISHED, JOB_QUEUED, JOB_REPEATING,
    JOB_STARTED, TENANT_IDLE, TENANT_VERIFICATION_ONLY, DictQueueSource,
    LiveQueueSource, QueueAdapter, QueueConfig, QueueReadError,
    classify_job, live_ps, snapshot_from_state, JobRecord, watch_ps)
from queueadapterkit import HOUSE, T0, entry, job, result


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
