"""The resource queue system (GR #1726): one queue design,
the resources as config entries in it.

The specimens run over temp state dirs: the config declares
two resources of the one design; admission refuses in plain
words (an unknown class, an incomplete payload — ready-to-run
is the price of entry); the runner admits under the cap with
the gate class standing off it; wait carries the laptop
queue's exit codes; and every lifecycle transition stands in
the journal through the system's own carriage.
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.journal import SqliteJournal  # noqa: E402
from gameright.signal.resourcequeue import (  # noqa: E402
    FAILED, QUEUED, RUNNING, SUCCEEDED, QueueConfig, QueueRefusal,
    ResourceQueue,
)


def _config(tmp: Path, **overrides) -> QueueConfig:
    entry = {
        "name": "heavy-cpu", "state_dir": "cpu-state", "cap": 1,
        "enforcement": "on",
        "classes": [{"name": "suite"},
                    {"name": "gate", "counts_against_cap": False}],
        "journal": str(tmp / "journal.db"),
    }
    entry.update(overrides)
    path = tmp / "queues.json"
    path.write_text(json.dumps({"resources": [entry]}), encoding="utf-8")
    return QueueConfig.load(path)


class ResourceQueueTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.queue = ResourceQueue(_config(self.tmp).entry("heavy-cpu"))

    def tearDown(self):
        self._tmp.cleanup()

    def _submit(self, **kw):
        kw.setdefault("title", "a job")
        kw.setdefault("submitted_by", "seat")
        kw.setdefault("job_class", "suite")
        kw.setdefault("command", "true")
        return self.queue.submit(**kw)

    # -- the config: one system, resources as entries -----------

    def test_packaged_config_declares_both_resources(self):
        config = QueueConfig.packaged()
        self.assertEqual(sorted(config.entries), ["gpu", "heavy-cpu"])
        gpu = config.entry("gpu")
        self.assertEqual(gpu.cap, 1)
        self.assertTrue(gpu.class_rule("gpu").counts_against_cap)
        cpu = config.entry("heavy-cpu")
        self.assertFalse(cpu.class_rule("gate").counts_against_cap)
        self.assertTrue(cpu.class_rule("suite").counts_against_cap)

    def test_unknown_resource_refuses_naming_the_declared(self):
        config = _config(self.tmp)
        with self.assertRaises(QueueRefusal) as caught:
            config.entry("quantum")
        self.assertIn("heavy-cpu", str(caught.exception))

    # -- admission: declared, complete, or refused ---------------

    def test_unknown_class_refused_naming_the_bad_value(self):
        with self.assertRaises(QueueRefusal) as caught:
            self._submit(job_class="bogus")
        self.assertIn("'bogus'", str(caught.exception))
        self.assertIn("suite", str(caught.exception))

    def test_incomplete_payload_refused(self):
        with self.assertRaises(QueueRefusal):
            self._submit(command="", argv=())
        with self.assertRaises(QueueRefusal):
            self._submit(title="  ")
        with self.assertRaises(QueueRefusal):
            self._submit(submitted_by="")
        with self.assertRaises(QueueRefusal):
            self._submit(cwd=str(self.tmp / "does-not-stand"))

    def test_insane_enforcement_refused_never_defaulted(self):
        queue = ResourceQueue(_config(self.tmp, enforcement="sideways")
                              .entry("heavy-cpu"))
        with self.assertRaises(QueueRefusal) as caught:
            queue.submit(title="x", submitted_by="seat", job_class="suite",
                         command="true")
        self.assertIn("sideways", str(caught.exception))

    # -- the runner: the cap, FIFO, priority, the gate class ------

    def test_cap_admits_one_and_the_gate_class_stands_off_it(self):
        with mock.patch.object(ResourceQueue, "_spawn", lambda self, job: None):
            first = self._submit(title="first")
            second = self._submit(title="second")
            gate = self._submit(title="gate", job_class="gate")
            started = self.queue.admit()
            self.assertEqual(started, [first["id"], gate["id"]])
            self.assertEqual(self.queue.record(second["id"])["status"], QUEUED)
            self.assertEqual(self.queue.record(first["id"])["status"], RUNNING)

    def test_priority_admits_ahead_of_submission_order(self):
        with mock.patch.object(ResourceQueue, "_spawn", lambda self, job: None):
            low = self._submit(title="low", priority=0)
            high = self._submit(title="high", priority=5)
            self.assertEqual(self.queue.admit(), [high["id"]])
            self.assertEqual(self.queue.record(low["id"])["status"], QUEUED)

    def test_enforcement_off_records_and_admits_at_once(self):
        queue = ResourceQueue(_config(self.tmp, enforcement="off")
                              .entry("heavy-cpu"))
        with mock.patch.object(ResourceQueue, "_spawn", lambda self, job: None):
            record = queue.submit(title="now", submitted_by="seat",
                                  job_class="suite", command="true")
            self.assertEqual(record["enforcement"], "off")
            self.assertEqual(queue.record(record["id"])["status"], RUNNING)

    # -- execution and the wait discipline -------------------------

    def test_run_one_and_wait_exit_codes(self):
        ok = self._submit(title="ok", command="echo hello")
        self.assertEqual(self.queue.run_one(ok["id"]), 0)
        self.assertEqual(self.queue.wait(ok["id"], timeout=5), 0)
        record = self.queue.record(ok["id"])
        self.assertEqual(record["status"], SUCCEEDED)
        log = Path(self.queue.entry.state_dir) / "logs" / f"{ok['id']}.log"
        self.assertIn("hello", log.read_text(encoding="utf-8"))

        bad = self._submit(title="bad", command="exit 7")
        self.assertEqual(self.queue.run_one(bad["id"]), 7)
        self.assertEqual(self.queue.wait(bad["id"], timeout=5), 7)
        self.assertEqual(self.queue.record(bad["id"])["status"], FAILED)

        argv = self._submit(title="argv", command="", argv=(sys.executable, "-c", "pass"))
        self.assertEqual(self.queue.run_one(argv["id"]), 0)

    def test_wait_unknown_and_timeout_are_two(self):
        self.assertEqual(self.queue.wait("no-such-job", timeout=1), 2)
        pending = self._submit(title="pending")
        self.assertEqual(self.queue.wait(pending["id"], timeout=0.2), 2)

    # -- the carriage: the lifecycle stands in the journal ---------

    def test_lifecycle_stands_in_the_journal(self):
        job = self._submit(title="carried", command="true")
        self.queue.run_one(job["id"])
        journal = SqliteJournal(self.tmp / "journal.db")
        result = journal.read()
        types = [event.type for _, event in result.events]
        self.assertEqual(types, ["resource.job_queued", "resource.job_finished"])
        event = result.events[0][1]
        self.assertEqual(event.ingress, "resource-monitor")
        self.assertEqual(event.refs["resource"], "heavy-cpu")
        self.assertEqual(event.refs["job"], job["id"])
        journal.close()

    def test_refusal_is_journaled_and_no_record_queues(self):
        with self.assertRaises(QueueRefusal):
            self._submit(job_class="bogus")
        self.assertEqual(self.queue.records(), [])
        journal = SqliteJournal(self.tmp / "journal.db")
        types = [event.type for _, event in journal.read().events]
        self.assertEqual(types, ["resource.job_refused"])
        journal.close()

    def test_carriage_failure_is_stamped_never_blocking(self):
        # Force the failure: the journal's parent path is a plain
        # file, so no journal can open at the named place.
        blocker = self.tmp / "blocker"
        blocker.write_text("not a directory", encoding="utf-8")
        queue = ResourceQueue(_config(self.tmp, journal=str(blocker / "j.db"))
                              .entry("heavy-cpu"))
        record = queue.submit(title="unstamped", submitted_by="seat",
                              job_class="suite", command="true")
        self.assertEqual(record["status"], QUEUED)
        self.assertTrue(record.get("carriage_error"))


if __name__ == "__main__":
    unittest.main()
