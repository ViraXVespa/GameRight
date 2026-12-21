"""The departure supervisor's journal equality (GR #1609).

A watched client that exits with no graceful-exit row leaves
the journal holding one departure. A client that wrote the
row leaves the journal unchanged. The read back is the
journal's own events.
"""

from __future__ import annotations

import io
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.departure import (  # noqa: E402
    DEPARTED, GRACEFUL_EXIT, main, open_and_supervise, supervise,
)
from gameright.signal.envelope import make_event  # noqa: E402
from gameright.signal.journal import SqliteJournal  # noqa: E402
from gameright.signal.staffing import Pool, open_members  # noqa: E402


def _canon(journal) -> list[str]:
    return [event.canonical() for _, event in journal.read().events]


def _finish(worker: str, desk: str = "Build"):
    return make_event(
        GRACEFUL_EXIT, occurred_at=10.0, observed_at=10.0, provenance="reported",
        source_key=f"grace:{worker}", source_record={"worker": worker},
        ingress="cli", sub_contact=desk, worker=worker,
        summary=f"{worker} stood down",
    )


def _start(worker: str, at: float, desk: str = "Build"):
    return make_event(
        "worker.started", occurred_at=at, observed_at=at,
        provenance="reported", source_key=f"start:{worker}:{at}",
        source_record={"worker": worker}, ingress="cli",
        sub_contact=desk, worker=worker, summary=f"{worker} started",
    )


def _finish_at(worker: str, at: float, desk: str = "Build"):
    return make_event(
        GRACEFUL_EXIT, occurred_at=at, observed_at=at, provenance="reported",
        source_key=f"grace:{worker}:{at}", source_record={"worker": worker},
        ingress="cli", sub_contact=desk, worker=worker,
        summary=f"{worker} stood down",
    )


class DepartureTests(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.journal = SqliteJournal(Path(self._tmpdir.name) / "journal.db")
        self._procs: list[subprocess.Popen] = []

    def tearDown(self):
        for proc in self._procs:
            if proc.poll() is None:
                proc.kill()
            proc.wait(timeout=5)
        self.journal.close()
        self._tmpdir.cleanup()

    def _spawn(self, seconds: float) -> subprocess.Popen:
        proc = subprocess.Popen(
            [sys.executable, "-c", f"import time; time.sleep({seconds})"],
        )
        self._procs.append(proc)
        return proc

    def _watch(self, pid: int, client: str = "seat", desk: str = "Build",
               now: float = 50.0):
        box: dict = {}

        def run():
            try:
                box["event"] = supervise(
                    self.journal, pid=pid, client=client, desk=desk, now=now,
                )
            except Exception as exc:
                box["error"] = exc

        thread = threading.Thread(target=run)
        thread.start()
        return thread, box

    def _still_waiting(self, thread, box):
        thread.join(0.2)
        self.assertNotIn("error", box)
        self.assertTrue(thread.is_alive())

    def _stopped(self, thread, box):
        thread.join(15)
        self.assertFalse(thread.is_alive(), "the watch did not return on exit")
        self.assertNotIn("error", box)

    def test_journal_equals_one_departure_when_no_graceful_row(self):
        proc = self._spawn(30)
        thread, box = self._watch(proc.pid)
        self._still_waiting(thread, box)
        proc.terminate()
        self._stopped(thread, box)
        event = box["event"]
        self.assertIsNotNone(event)
        self.assertEqual(event.type, DEPARTED)
        self.assertEqual(event.worker, "seat")
        self.assertEqual(event.sub_contact, "Build")
        self.assertEqual(event.provenance, "derived")
        self.assertEqual(event.ingress, "supervisor")
        self.assertEqual(_canon(self.journal), [event.canonical()])
        self.assertTrue(self.journal.verify().ok)
        again = supervise(
            self.journal, pid=proc.pid, client="seat", desk="Build", now=60.0,
        )
        self.assertIsNone(again)
        self.assertEqual(_canon(self.journal), [event.canonical()])

    def test_journal_equals_the_graceful_row_when_it_was_written(self):
        grace = _finish("seat")
        self.journal.append(grace)
        before = _canon(self.journal)
        proc = self._spawn(30)
        thread, box = self._watch(proc.pid)
        self._still_waiting(thread, box)
        proc.terminate()
        self._stopped(thread, box)
        self.assertIsNone(box["event"])
        self.assertEqual(_canon(self.journal), before)

    def test_an_earlier_lifecycles_finish_does_not_suppress(self):
        first = _start("seat", 1.0)
        grace = _finish_at("seat", 2.0)
        second = _start("seat", 3.0)
        for event in (first, grace, second):
            self.journal.append(event)
        proc = self._spawn(30)
        thread, box = self._watch(proc.pid)
        self._still_waiting(thread, box)
        proc.terminate()
        self._stopped(thread, box)
        event = box["event"]
        self.assertIsNotNone(event)
        self.assertEqual(event.type, DEPARTED)
        self.assertEqual(
            _canon(self.journal),
            [first.canonical(), grace.canonical(), second.canonical(),
             event.canonical()],
        )
        self.assertTrue(self.journal.verify().ok)
        again = supervise(
            self.journal, pid=proc.pid, client="seat", desk="Build", now=60.0,
        )
        self.assertIsNone(again)
        self.assertEqual(len(_canon(self.journal)), 4)

    def test_a_finish_inside_the_current_lifecycle_suppresses(self):
        start = _start("seat", 1.0)
        grace = _finish_at("seat", 2.0)
        self.journal.append(start)
        self.journal.append(grace)
        before = _canon(self.journal)
        proc = self._spawn(30)
        thread, box = self._watch(proc.pid)
        self._still_waiting(thread, box)
        proc.terminate()
        self._stopped(thread, box)
        self.assertIsNone(box["event"])
        self.assertEqual(_canon(self.journal), before)

    def test_a_finish_in_the_new_lifecycle_suppresses(self):
        rows = [
            _start("seat", 1.0), _finish_at("seat", 2.0),
            _start("seat", 3.0), _finish_at("seat", 4.0),
        ]
        for event in rows:
            self.journal.append(event)
        before = _canon(self.journal)
        missing = 2**31 - 1
        self.assertIsNone(supervise(
            self.journal, pid=missing, client="seat", desk="Build", now=70.0,
        ))
        self.assertEqual(_canon(self.journal), before)

    def test_already_gone_still_reads_the_journal(self):
        missing = 2**31 - 1
        event = supervise(
            self.journal, pid=missing, client="seat", desk="Build", now=70.0,
        )
        self.assertIsNotNone(event)
        self.assertEqual(_canon(self.journal), [event.canonical()])
        other = _finish("other")
        fresh = SqliteJournal(Path(self._tmpdir.name) / "other.db")
        try:
            fresh.append(other)
            departed = supervise(
                fresh, pid=missing, client="seat", desk="Build", now=80.0,
            )
            self.assertEqual(
                _canon(fresh), [other.canonical(), departed.canonical()],
            )
            fresh.append(_finish("seat"))
            before = _canon(fresh)
            self.assertIsNone(supervise(
                fresh, pid=missing, client="seat", desk="Build", now=90.0,
            ))
            self.assertEqual(_canon(fresh), before)
        finally:
            fresh.close()

    def test_sqlite_only_and_the_refusal_does_not_repeat_a_dsn(self):
        secret = "postgres://user:secret-token@localhost/journal"
        with self.assertRaises(ValueError) as caught:
            open_and_supervise(secret, pid=1, client="seat", desk="Build")
        self.assertNotIn("secret-token", str(caught.exception))
        self.assertNotIn("postgres://", str(caught.exception))

    def test_staffing_open_set_ends_on_the_departure(self):
        pool = Pool("cpu", "Build", ("ViraXVespa/GameRight",), 1)
        start = make_event(
            "worker.started", occurred_at=1.0, observed_at=1.0,
            provenance="reported", source_key="start:seat",
            source_record={"worker": "seat"}, ingress="cli",
            sub_contact="Build", worker="seat", summary="seat started",
        )
        left = make_event(
            DEPARTED, occurred_at=2.0, observed_at=2.0, provenance="derived",
            source_key="departure:seat:1", source_record={"worker": "seat"},
            ingress="supervisor", sub_contact="Build", worker="seat",
            summary="seat departed",
        )
        self.assertIn("seat", open_members([start], pool))
        self.assertEqual(open_members([start, left], pool), {})

    def test_the_page_fold_closes_the_worker_on_departure(self):
        from gameright.signal.statefold import Fold, type_class

        fold = Fold()
        started = {
            "type": "worker.started", "worker": "seat",
            "sub_contact": "Build", "occurred_at": 1.0,
            "provenance": "reported", "summary": "seat started",
        }
        left = {
            "type": "worker.departed", "worker": "seat",
            "sub_contact": "Build", "occurred_at": 2.0,
            "provenance": "derived", "summary": "seat departed",
        }
        fold.add(started)
        fold.finish()
        open_workers = [w for w in fold.workers.values() if w["open"]]
        self.assertEqual(len(open_workers), 1)
        fold.add(left)
        fold.finish()
        self.assertFalse(any(w["open"] for w in fold.workers.values()))
        self.assertEqual(type_class("worker.departed"), "terminal")

    def test_main_appends_one_and_prints_no_path(self):
        path = Path(self._tmpdir.name) / "cli.db"
        out, err = io.StringIO(), io.StringIO()
        old = sys.stdout, sys.stderr
        sys.stdout, sys.stderr = out, err
        try:
            code = main([
                "--journal", str(path), "--pid", str(2**31 - 1),
                "--client", "seat", "--desk", "Build",
            ])
        finally:
            sys.stdout, sys.stderr = old
        self.assertEqual(code, 0)
        self.assertEqual(out.getvalue(), "departure appended\n")
        self.assertEqual(err.getvalue(), "")
        journal = SqliteJournal(path)
        try:
            types = [event.type for _, event in journal.read().events]
        finally:
            journal.close()
        self.assertEqual(types, [DEPARTED])
