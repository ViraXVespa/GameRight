from __future__ import annotations
from standingkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from fakejournalkit import FakeJournal  # noqa: E402
from standingkit import NOW, event
from test_standing_3 import StandingPrime_part2


class StandingPrimeTests(unittest.TestCase, StandingPrime_part2):
    """The standing record's derived figures: the panel
    figures are the fold's derivations, not constants —
    carried by the in-memory journal fake (GR #2037; the
    prime-at-open specimens judged the file store's own
    open and archived with it)."""

    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.path = Path(self._tmpdir.name) / "journal.db"

    def tearDown(self):
        self._tmpdir.cleanup()

    def test_the_panel_figures_are_derived(self):
        journal = FakeJournal(self.path)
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
        journal = FakeJournal(self.path)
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
        journal = FakeJournal(self.path)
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
        journal = FakeJournal(self.path)
        for i in range(1500):
            journal.append(event(
                f"s{i}", "trigger.fired", NOW - 1500 + i,
                refs={"trigger": "t"}, summary="trigger fired"))
        series = journal.standing_series()
        self.assertLessEqual(len(series["pts"]), 1440)
        self.assertEqual(series["pts"][-1]["t"], float(NOW - 1) * 1000.0)
        self.assertEqual(series["t1"], float(NOW - 1) * 1000.0)
        journal.close()
