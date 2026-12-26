from __future__ import annotations
from standingkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from fakejournalkit import FakeJournal  # noqa: E402
from standingkit import NOW, R, event


class StandingRowTests(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.path = Path(self._tmpdir.name) / "journal.db"
        self.journal = FakeJournal(self.path)

    def tearDown(self):
        self.journal.close()
        self._tmpdir.cleanup()

    def test_an_append_projects_the_worker_and_a_finish_closes_it(self):
        self.journal.append(event(
            "s1", "worker.started", NOW - 30, worker="w1",
            sub_contact="GameRight desk",
            summary="worker started", line="On the row"))
        _head, record = self.journal.standing_record(NOW)
        worker = record["workers"]["GameRight desk|w1"]
        self.assertTrue(worker["open"])
        self.assertEqual(worker["face"]["line"], "On the row")
        self.assertEqual(record["counts"]["workers"], 1)
        self.assertEqual(record["journal"]["total"], 1)
        self.journal.append(event(
            "s2", "worker.finished", NOW - 10, worker="w1",
            sub_contact="GameRight desk", summary="worker finished"))
        _head, record = self.journal.standing_record(NOW)
        self.assertFalse(record["workers"]["GameRight desk|w1"]["open"])
        self.assertEqual(record["counts"]["workers"], 0)
        self.assertEqual(record["journal"]["total"], 2)
        self.assertEqual(self.journal.count(), 2)
        health = self.journal.health()
        self.assertEqual(health.events, 2)
        self.assertEqual(health.chain_verified_through, 0)
        self.assertTrue(health.chain_ok)
        self.assertTrue(self.journal.verify().ok)

    def test_a_departure_closes_the_standing_worker(self):
        self.journal.append(event(
            "d1", "worker.started", NOW - 20, worker="w9",
            sub_contact="GameRight desk", summary="worker started"))
        self.journal.append(event(
            "d2", "worker.departed", NOW - 5, worker="w9",
            sub_contact="GameRight desk", summary="worker departed"))
        _head, record = self.journal.standing_record(NOW)
        self.assertFalse(record["workers"]["GameRight desk|w9"]["open"])
        self.assertEqual(record["counts"]["workers"], 0)
