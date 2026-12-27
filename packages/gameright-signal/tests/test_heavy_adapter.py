from __future__ import annotations
import json
import tempfile
import unittest
from pathlib import Path
from gameright.signal.heavy_adapter import (
    JOB_FAILED, JOB_FINISHED, JOB_QUEUED, JOB_STARTED,
    HeavyAdapter, HeavyQueueSource)
from gameright.signal.queue_model import QueueReadError


def record(job_id="20261227-000001-suite-aaaa", status="waiting",
           **over):
    base = {
        "id": job_id,
        "title": "a heavy job",
        "submitted_by": "seat-1",
        "door": "gameright",
        "job_class": "suite",
        "command": "run the suite",
        "cwd": "/home/hatch/workspace",
        "created_at": "2026-12-27T00:00:01+00:00",
        "status": status,
        "mode": "queued",
        "exit_code": None,
        "started_at": None,
        "finished_at": None,
    }
    base.update(over)
    return base


class DictSource:
    """The differ's source in a test's hand: records by id,
    or a read failure when armed."""

    def __init__(self, records=None):
        self._records = records or {}
        self.fail = False

    def set(self, records):
        self._records = records

    def records(self):
        if self.fail:
            raise QueueReadError("the read failed")
        return dict(self._records)


def types(events):
    return [e.type for e in events]


class HeavyAdapterSequences(unittest.TestCase):

    def setUp(self):
        self.source = DictSource()
        self.adapter = HeavyAdapter(self.source)

    def poll(self, records):
        self.source.set(records)
        return self.adapter.poll()

    def test_prime_is_silent_over_standing_state(self):
        standing = {
            "a": record("a", "waiting"),
            "b": record("b", "running",
                        started_at="2026-12-27T00:01:00+00:00"),
            "c": record("c", "done", exit_code=0,
                        started_at="2026-12-27T00:01:00+00:00",
                        finished_at="2026-12-27T00:02:00+00:00"),
        }
        self.assertEqual(self.poll(standing), [])
        # A standing job's later transition still diffs.
        moved = dict(standing)
        moved["b"] = record("b", "done", exit_code=0,
                            started_at="2026-12-27T00:01:00+00:00",
                            finished_at="2026-12-27T00:03:00+00:00")
        self.assertEqual(types(self.poll(moved)), [JOB_FINISHED])

    def test_new_job_lifecycle_fires_once_each_in_order(self):
        self.assertEqual(self.poll({}), [])
        job = record()
        self.assertEqual(types(self.poll({job["id"]: job})),
                         [JOB_QUEUED])
        self.assertEqual(self.poll({job["id"]: job}), [])
        running = record(status="running",
                         started_at="2026-12-27T00:01:00+00:00")
        self.assertEqual(types(self.poll({job["id"]: running})),
                         [JOB_STARTED])
        done = record(status="done", exit_code=0,
                      started_at="2026-12-27T00:01:00+00:00",
                      finished_at="2026-12-27T00:02:00+00:00")
        events = self.poll({job["id"]: done})
        self.assertEqual(types(events), [JOB_FINISHED])
        self.assertEqual(self.poll({job["id"]: done}), [])

    def test_first_seen_done_completes_the_chain(self):
        self.assertEqual(self.poll({}), [])
        done = record(status="done", exit_code=0,
                      started_at="2026-12-27T00:01:00+00:00",
                      finished_at="2026-12-27T00:02:00+00:00")
        events = self.poll({done["id"]: done})
        self.assertEqual(types(events),
                         [JOB_QUEUED, JOB_STARTED, JOB_FINISHED])
        self.assertTrue(events[0].refs["catch_up"])
        self.assertTrue(events[1].refs["catch_up"])

    def test_failed_carries_its_exit_code(self):
        self.assertEqual(self.poll({}), [])
        failed = record(status="failed", exit_code=3,
                        started_at="2026-12-27T00:01:00+00:00",
                        finished_at="2026-12-27T00:02:00+00:00")
        events = self.poll({failed["id"]: failed})
        self.assertEqual(types(events),
                         [JOB_QUEUED, JOB_STARTED, JOB_FAILED])
        self.assertEqual(events[-1].refs["exit_code"], 3)

    def test_spilled_stands_nonterminal_until_its_result(self):
        self.assertEqual(self.poll({}), [])
        spilled = record(status="spilled")
        self.assertEqual(types(self.poll({spilled["id"]: spilled})),
                         [JOB_QUEUED])
        done = record(status="done", exit_code=0,
                      finished_at="2026-12-27T00:05:00+00:00")
        self.assertEqual(types(self.poll({done["id"]: done})),
                         [JOB_STARTED, JOB_FINISHED])

    def test_event_carries_the_record_at_the_serves_read_point(self):
        self.assertEqual(self.poll({}), [])
        job = record()
        (event,) = self.poll({job["id"]: job})
        self.assertEqual(event.ingress, "heavy-queue")
        self.assertEqual(event.worker, "seat-1")
        self.assertEqual(event.refs["job"]["kind"], "suite")
        self.assertEqual(event.refs["job"]["submitted_by"], "seat-1")
        self.assertEqual(event.dedupe_key,
                         f"heavy.job_queued|heavy-queue:job:"
                         f"{job['id']}:queued")

    def test_failed_read_is_unknown_never_idle(self):
        job = record()
        self.assertEqual(self.poll({}), [])
        self.source.fail = True
        self.assertEqual(self.adapter.poll(), [])
        health = self.adapter.health()
        self.assertFalse(health["last_poll_ok"])
        self.assertIn("the read failed", health["last_error"])
        self.source.fail = False
        # The state never moved: the job still announces.
        self.assertEqual(types(self.poll({job["id"]: job})),
                         [JOB_QUEUED])


class HeavyQueueSourceTests(unittest.TestCase):

    def test_reads_the_state_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            jobs = Path(tmp) / "jobs"
            jobs.mkdir()
            (jobs / "x.json").write_text(
                json.dumps(record("x", "waiting")), encoding="utf-8")
            records = HeavyQueueSource(tmp).records()
            self.assertEqual(records["x"]["status"], "waiting")

    def test_missing_directory_is_a_failed_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(QueueReadError):
                HeavyQueueSource(tmp).records()

    def test_unparseable_record_is_a_failed_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            jobs = Path(tmp) / "jobs"
            jobs.mkdir()
            (jobs / "x.json").write_text("{not json",
                                         encoding="utf-8")
            with self.assertRaises(QueueReadError):
                HeavyQueueSource(tmp).records()


if __name__ == "__main__":
    unittest.main()
