from __future__ import annotations
from standingkit import *  # noqa: F401,F403
import sqlite3
import tempfile
import unittest
from pathlib import Path
from gameright.signal.journal import SqliteJournal  # noqa: E402
from standingkit import NOW, event
from test_standing_3 import StandingPrime_part2


class StandingPrimeTests(unittest.TestCase, StandingPrime_part2):
    """The prime (GR #1690): a journal whose standing rows
    were never derived from its log derives them at open,
    once — and the record's panel figures are the fold's
    derivations, not constants."""

    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.path = Path(self._tmpdir.name) / "journal.db"

    def tearDown(self):
        self._tmpdir.cleanup()

    def _raw(self, sql, params=()):
        db = sqlite3.connect(str(self.path))
        try:
            rows = db.execute(sql, params).fetchall()
            db.commit()
            return rows
        finally:
            db.close()

    def _wipe_standing(self):
        for tbl in (
            "standing_workers", "standing_items", "standing_desks",
            "standing_triggers", "standing_kinds", "standing_samples",
            "standing_figure_hits", "standing_gpu", "standing_prime",
        ):
            self._raw(f"DELETE FROM {tbl}")

    def _seed_journal(self):
        journal = SqliteJournal(self.path)
        journal.append(event(
            "p1", "worker.started", NOW - 300, worker="w1",
            sub_contact="GameRight desk", summary="worker started",
            line="First worker"))
        journal.append(event(
            "p2", "worker.started", NOW - 200, worker="w2",
            sub_contact="GameRight desk", summary="worker started",
            line="Second worker"))
        journal.append(event(
            "p3", "worker.finished", NOW - 100, worker="w2",
            sub_contact="GameRight desk", summary="worker finished"))
        journal.append(event(
            "p4", "issue.opened", NOW - 50,
            refs={"issue": 1690}, summary="issue opened"))
        return journal

    def test_unprimed_rows_derive_at_open_once(self):
        journal = self._seed_journal()
        _head, record = journal.standing_record(NOW)
        self.assertEqual(record["counts"]["workers"], 1)
        samples = self._raw("SELECT COUNT(*) FROM standing_samples")[0][0]
        self.assertEqual(samples, 4)
        journal.close()
        self._wipe_standing()
        self.assertEqual(
            self._raw("SELECT COUNT(*) FROM standing_workers")[0][0], 0)
        primed = SqliteJournal(self.path)
        _head, record = primed.standing_record(NOW)
        self.assertEqual(record["counts"]["workers"], 1)
        worker = record["workers"]["GameRight desk|w1"]
        self.assertTrue(worker["open"])
        self.assertEqual(worker["face"]["line"], "First worker")
        self.assertFalse(record["workers"]["GameRight desk|w2"]["open"])
        self.assertEqual(
            self._raw("SELECT COUNT(*) FROM standing_samples")[0][0],
            samples)
        self.assertEqual(
            self._raw("SELECT primed_through FROM standing_prime"
                      " WHERE id = 1")[0][0], 4)
        primed.close()
        # A primed journal's open performs no replay: the
        # samples stand exactly where the prime left them.
        again = SqliteJournal(self.path)
        self.assertEqual(
            self._raw("SELECT COUNT(*) FROM standing_samples")[0][0],
            samples)
        again.close()

    def test_a_journal_born_empty_records_its_prime_at_zero(self):
        journal = SqliteJournal(self.path)
        self.assertEqual(
            self._raw("SELECT primed_through FROM standing_prime"
                      " WHERE id = 1")[0][0], 0)
        journal.append(event(
            "b1", "worker.started", NOW - 10, worker="w1",
            sub_contact="GameRight desk", summary="worker started",
            line="Born primed"))
        journal.close()
        again = SqliteJournal(self.path)
        self.assertEqual(
            self._raw("SELECT COUNT(*) FROM standing_samples")[0][0], 1)
        _head, record = again.standing_record(NOW)
        self.assertEqual(record["counts"]["workers"], 1)
        again.close()

    def test_the_panel_figures_are_derived(self):
        journal = SqliteJournal(self.path)
        journal.append(event(
            "h1", "worker.started", NOW - 7300, worker="old",
            sub_contact="GameRight desk", summary="worker started",
            line="Long silent"))
        journal.append(event(
            "h2", "trigger.fired", NOW - 3700,
            refs={"trigger": "t-old"}, summary="trigger fired"))
        journal.append(event(
            "h3", "worker.started", NOW - 600, worker="fresh",
            sub_contact="GameRight desk", summary="worker started",
            line="Moving now"))
        journal.append(event(
            "h4", "trigger.fired", NOW - 100,
            refs={"trigger": "t-new"}, summary="trigger fired"))
        journal.append(event(
            "h5", "trigger.fired", NOW,
            refs={"trigger": "t-head"}, summary="trigger fired"))
        _head, record = journal.standing_record(NOW)
        # The trailing hour is the corpus head's: the fresh
        # start and the two late firings — not the aged pair.
        self.assertEqual(record["journal"]["lastHour"], 3)
        # The stale aging: the old worker leaves the running
        # figure for the stale figure beside it.
        self.assertTrue(record["workers"]["GameRight desk|old"]["stale"])
        self.assertEqual(
            record["workers"]["GameRight desk|old"]["staleSince"],
            NOW - 7300)
        self.assertEqual(record["counts"]["workers"], 1)
        self.assertEqual(record["counts"]["workersStale"], 1)
        self.assertEqual(record["counts"]["jobHolders"], 0)
        # Worker traffic moved 600 seconds behind the head:
        # no silence stands.
        self.assertEqual(record["journal"]["workerLastAt"], NOW - 600)
        self.assertEqual(record["journal"]["workerSilentSeconds"], 600)
        self.assertFalse(record["journal"]["workerSilent"])
        journal.close()

    def test_worker_silence_reads_off_the_rows(self):
        journal = SqliteJournal(self.path)
        journal.append(event(
            "q1", "worker.started", NOW - 4000, worker="gone",
            sub_contact="GameRight desk", summary="worker started",
            line="Never finished"))
        journal.append(event(
            "q2", "trigger.fired", NOW,
            refs={"trigger": "t-head"}, summary="trigger fired"))
        _head, record = journal.standing_record(NOW)
        self.assertEqual(record["journal"]["workerSilentSeconds"], 4000)
        self.assertTrue(record["journal"]["workerSilent"])
        journal.close()

    def test_a_job_holder_stands_outside_the_worker_count(self):
        journal = SqliteJournal(self.path)
        journal.append(event(
            "j1", "worker.started", NOW - 60, worker="gpu-queue",
            sub_contact="gpu-queue", summary="worker started",
            line="Holding the channel",
            refs={"job_id": "job-1", "issue": "GameRight#1690"}))
        _head, record = journal.standing_record(NOW)
        holder = record["workers"]["gpu-queue|gpu-queue"]
        self.assertTrue(holder["open"])
        self.assertTrue(holder["jobHolder"])
        self.assertEqual(record["counts"]["jobHolders"], 1)
        self.assertEqual(record["counts"]["workers"], 0)
        journal.close()

    def test_the_series_read_is_bounded(self):
        journal = SqliteJournal(self.path)
        for i in range(1500):
            journal.append(event(
                f"s{i}", "trigger.fired", NOW - 1500 + i,
                refs={"trigger": "t"}, summary="trigger fired"))
        series = journal.standing_series()
        self.assertLessEqual(len(series["pts"]), 1440)
        self.assertEqual(series["pts"][-1]["t"], float(NOW - 1) * 1000.0)
        self.assertEqual(series["t1"], float(NOW - 1) * 1000.0)
        journal.close()
