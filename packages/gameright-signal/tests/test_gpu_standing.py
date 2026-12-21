"""The GPU section's standing rows (GR #1663).

A corpus of queued, started, finished, and idle GPU events
— the parity feed's channel, plus a finish, a retraction, a
done-surface catch-up, and a queue read — projects through
the append. The standing record's GPU section is the fold's
own section. GET /state reads the rows and does not fold
the log. The postgres placeholder path projects the same
rows.
"""

from __future__ import annotations

import json
import sqlite3
import sys
import tempfile
import threading
import unittest
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import statefold  # noqa: E402
from gameright.signal.envelope import make_event  # noqa: E402
from gameright.signal.gpustanding import (  # noqa: E402
    ensure_gpu, project_gpu, read_gpu)
from gameright.signal.journal import SqliteJournal  # noqa: E402
from gameright.signal.publish import make_handler  # noqa: E402
from gameright.signal.standing import _DB  # noqa: E402
from gameright.signal.tokens import TokenStore  # noqa: E402

NOW = 1_800_000_000.0


def gpu(key, type_, at, summary=None, **refs):
    return make_event(
        type_, occurred_at=at, observed_at=at,
        provenance="observed", source_key=key, source_record={},
        ingress="queue-poller", summary=summary or type_, refs=refs)


def corpus():
    """Occurred order, which is also the append order.

    The parity feed's idle, the late alias onto entry-3,
    and the staged entry-8, then a job that finishes, a
    catch-up the queue already marks done, a retraction,
    and the queue read's recovery.
    """
    done = {"job_id": "job-done", "feeder_entry": "entry-done",
            "job_title": "Done bake", "job_class": "productive",
            "issue": "DepthDriver#2341"}
    return [
        gpu("idle-1", "gpu.tenant_idle", NOW - 9000,
            summary="GPU tenant idle"),
        gpu("q-un", "gpu.queue_unreadable", NOW - 8000,
            summary="GPU queue unreadable: ssh failed"),
        gpu("start-7", "gpu.job_started", NOW - 5000,
            job_id="job-7", job_title="Mesh bake",
            job_class="productive", issue="DepthDriver#2340"),
        gpu("q-done", "gpu.job_queued", NOW - 4900, **done),
        gpu("start-done", "gpu.job_started", NOW - 4800, **done),
        gpu("fin-done", "gpu.job_finished", NOW - 4700, **done),
        gpu("alias-7", "gpu.job_queued", NOW - 4600,
            job_id="job-7", feeder_entry="entry-3",
            job_title="Mesh bake", staged_next="entry-done"),
        gpu("q-8", "gpu.job_queued", NOW - 4500,
            job_id="job-8", feeder_entry="entry-8",
            job_title="Smoke pass"),
        gpu("catchup", "gpu.job_queued", NOW - 4400,
            job_id="job-old", feeder_entry="entry-old",
            job_title="Already done", queue_surface="done"),
        gpu("retract", "gpu.job_retracted", NOW - 4300,
            job_id="job-x", feeder_entry="entry-x",
            job_title="Pulled"),
        gpu("repeat", "gpu.job_repeating", NOW - 4200,
            job_id="job-7", feeder_entry="entry-3"),
        gpu("q-read", "gpu.queue_readable", NOW - 4100,
            summary="GPU queue readable: the read recovered"),
        gpu("q-old", "gpu.queue_unreadable", NOW - 8500,
            summary="an older read must not win"),
        gpu("idle-2", "gpu.tenant_idle", NOW - 4000,
            summary="GPU tenant idle again"),
    ]


def folded_gpu(events):
    return statefold.build_record(
        [(i, event) for i, event in enumerate(events, start=1)],
        now=NOW, samples=[])["gpu"]


class GpuStandingTests(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.journal = SqliteJournal(
            Path(self._tmpdir.name) / "journal.db")

    def tearDown(self):
        self.journal.close()
        self._tmpdir.cleanup()

    def test_the_corpus_matches_the_fold(self):
        events = corpus()
        kinds = {event.type for event in events}
        self.assertTrue(
            {"gpu.job_queued", "gpu.job_started",
             "gpu.job_finished", "gpu.tenant_idle"} <= kinds)
        _head, empty = self.journal.standing_record(NOW)
        self.assertEqual(empty["gpu"]["jobs"], {})
        self.assertIsNone(empty["gpu"]["tenant"])
        self.assertEqual(empty["gpu"]["staged"], [])
        self.assertIsNone(empty["gpu"]["queueRead"])
        self.assertTrue(empty["gpu"]["rest"])
        self.assertFalse(empty["gpu"]["held"])
        for event in events:
            self.journal.append(event)
        _head, record = self.journal.standing_record(NOW)
        gpu_rec = record["gpu"]
        self.assertEqual(gpu_rec, folded_gpu(events))
        self.assertEqual(gpu_rec["tenant"], "entry-3")
        self.assertEqual(gpu_rec["jobs"]["entry-3"]["status"], "running")
        self.assertEqual(gpu_rec["jobs"]["entry-done"]["status"], "finished")
        self.assertEqual(gpu_rec["jobs"]["entry-old"]["status"], "finished")
        self.assertEqual(gpu_rec["jobs"]["entry-x"]["status"], "retracted")
        self.assertIn("entry-8", gpu_rec["staged"])
        self.assertIn("entry-done", gpu_rec["staged"])
        self.assertNotIn("entry-old", gpu_rec["staged"])
        self.assertEqual(gpu_rec["idle"]["summary"], "GPU tenant idle again")
        self.assertEqual(gpu_rec["queueRead"]["state"], "readable")
        self.assertFalse(gpu_rec["rest"])
        self.assertFalse(gpu_rec["held"])
        for field in ("id", "title", "cls", "issue", "status",
                      "queuedAt", "startedAt", "endedAt",
                      "stagedNext", "feederEntry"):
            self.assertIn(field, gpu_rec["jobs"]["entry-3"])


class GpuPostgresPathTests(unittest.TestCase):
    def test_the_postgres_placeholders_project_the_same_section(self):
        class _Shim:
            def __init__(self, db):
                self._db = db

            def execute(self, sql, params=()):
                return self._db.execute(sql.replace("%s", "?"), params)

            def commit(self):
                self._db.commit()

        events = corpus()
        raw = sqlite3.connect(":memory:")
        try:
            c = _DB(_Shim(raw), postgres=True)
            ensure_gpu(c)
            for event in events:
                project_gpu(c, event.to_dict())
            self.assertEqual(read_gpu(c), folded_gpu(events))
        finally:
            raw.close()


class GpuRouteTests(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.journal = SqliteJournal(
            Path(self._tmpdir.name) / "journal.db")
        tokens = TokenStore(Path(self._tmpdir.name) / "tokens.json")
        self.server = ThreadingHTTPServer(
            ("127.0.0.1", 0),
            make_handler(self.journal, tokens, "hook-secret"))
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def tearDown(self):
        self.server.shutdown()
        self.journal.close()
        self._tmpdir.cleanup()

    def get(self, path):
        with urllib.request.urlopen(
                f"http://127.0.0.1:{self.port}{path}", timeout=30) as response:
            return response.status, json.loads(response.read())

    def test_state_reads_the_gpu_rows(self):
        events = corpus()
        for event in events:
            self.journal.append(event)
        expected = folded_gpu(events)
        with mock.patch.object(
                statefold, "build_record",
                side_effect=AssertionError("the fold ran")):
            status, data = self.get("/state")
            status_i, initial = self.get("/state?initial=1")
            status_p, patch = self.get("/state?from_seq=0")
        self.assertEqual(status, 200)
        self.assertEqual(data["state"]["gpu"], expected)
        self.assertEqual(status_i, 200)
        self.assertEqual(initial["state"]["gpu"], expected)
        self.assertEqual(status_p, 200)
        self.assertEqual(patch["subjects"]["gpu"], expected)


if __name__ == "__main__":
    unittest.main()
