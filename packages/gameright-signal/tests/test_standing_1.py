from __future__ import annotations
from standingkit import *  # noqa: F401,F403
import sqlite3
import tempfile
import unittest
from pathlib import Path
from gameright.signal.journal import SqliteJournal  # noqa: E402
from gameright.signal.typedstore import TypedStore  # noqa: E402
from standingkit import NOW, R, event


class StandingRowTests(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.path = Path(self._tmpdir.name) / "journal.db"
        self.journal = SqliteJournal(self.path)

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

    def test_lookups_use_the_event_indexes(self):
        self.journal.append(event("s1", "worker.started", NOW, worker="w1"))
        type_plan = " ".join(
            str(row) for row in self.journal._db.execute(
                "EXPLAIN QUERY PLAN SELECT seq FROM events WHERE type = ?",
                ("worker.started",),
            )
        )
        repo_plan = " ".join(
            str(row) for row in self.journal._db.execute(
                "EXPLAIN QUERY PLAN SELECT seq FROM events WHERE repo = ?",
                (R,),
            )
        )
        self.assertIn("events_by_type", type_plan)
        self.assertIn("events_by_repo", repo_plan)


class TypedReferenceTests(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.store = TypedStore(Path(self._tmpdir.name) / "journal.db")

    def tearDown(self):
        self.store.close()
        self._tmpdir.cleanup()

    def test_a_label_without_an_issue_is_rejected(self):
        # The claim half of this specimen stood on the typed
        # claims table's own foreign key (GR #1657); the
        # table retired with GR #1729 — claim standing is
        # the journal's derivation and references no typed
        # row. The label half stands as it stood.
        with self.assertRaises(sqlite3.IntegrityError):
            self.store._db.execute(
                "INSERT INTO typed_issue_labels (repo, number, label)"
                " VALUES (?, ?, ?)",
                (R, 404, "priority:high"))
        self.store._db.rollback()

    def test_an_issue_read_uses_an_index(self):
        self.store.table_issue_row({
            "repo": R, "number": 7, "title": "seven", "state": "open",
            "labels": ["priority:high"], "milestone": "",
            "updated_at": NOW, "body": "body text",
        })
        plan = " ".join(
            str(row) for row in self.store._db.execute(
                "EXPLAIN QUERY PLAN SELECT title FROM typed_issues"
                " WHERE repo = ? AND number = ?",
                (R, 7),
            )
        )
        self.assertTrue(
            "INDEX" in plan or "PRIMARY KEY" in plan,
            plan)
        got = self.store.issue_record(R, 7)
        self.assertEqual(got.body, "body text")
