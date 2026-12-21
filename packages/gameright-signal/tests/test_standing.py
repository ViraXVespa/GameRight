"""Standing rows (GR #1656, #1657, #1658).

The page reads rows projected at append. The events table
stays the movements log. Health, tail, and the feed's
journal total do not scan it. A typed label or claim
references an issue row, and the lookups the page's reads
use are indexed.
"""

from __future__ import annotations

import json
import sqlite3
import sys
import tempfile
import threading
import time
import unittest
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import statefold  # noqa: E402
from gameright.signal.envelope import make_event  # noqa: E402
from gameright.signal.journal import SqliteJournal  # noqa: E402
from gameright.signal.publish import make_handler  # noqa: E402
from gameright.signal.tokens import TokenStore  # noqa: E402
from gameright.signal.typedstore import TypedStore  # noqa: E402

R = "ViraXVespa/GameRight"
NOW = time.time()


def event(source_key, type_, at, **fields):
    fields.setdefault("provenance", "reported")
    fields.setdefault("ingress", "test")
    fields.setdefault("repo", R)
    return make_event(
        type_, occurred_at=at, observed_at=at,
        source_key=source_key, source_record={}, **fields)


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


class StandingRouteTests(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.journal = SqliteJournal(Path(self._tmpdir.name) / "journal.db")
        tokens = TokenStore(Path(self._tmpdir.name) / "tokens.json")
        self.token = tokens.issue("reader")
        self.server = ThreadingHTTPServer(
            ("127.0.0.1", 0),
            make_handler(self.journal, tokens, "hook-secret"))
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def tearDown(self):
        self.server.shutdown()
        self.journal.close()
        self._tmpdir.cleanup()

    def get(self, path, token=None):
        request = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}")
        if token:
            request.add_header("Authorization", f"Bearer {token}")
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, json.loads(response.read())

    def test_state_does_not_fold_the_log(self):
        self.journal.append(event(
            "s1", "worker.started", NOW, worker="w1",
            sub_contact="GameRight", line="Projected"))
        with mock.patch.object(
                statefold, "build_record",
                side_effect=AssertionError("the fold ran")):
            status, data = self.get("/state")
        self.assertEqual(status, 200)
        self.assertEqual(data["envelope"], "signaling-state/1")
        self.assertEqual(
            data["state"]["workers"]["GameRight|w1"]["face"]["line"],
            "Projected")
        status, health = self.get("/health")
        self.assertEqual(status, 200)
        self.assertEqual(health["events"], 1)
        self.assertEqual(health["chain_verified_through"], 0)

    def test_tail_is_bounded(self):
        for i in range(80):
            self.journal.append(event(
                f"t{i}", "worker.activity", NOW + i, worker="w1",
                sub_contact="GameRight", summary=f"step {i}"))
        _status, page = self.get("/tail", token=self.token)
        seqs = [row["seq"] for row in page["events"]]
        self.assertEqual(len(seqs), 50)
        self.assertEqual(seqs[0], 31)
        self.assertEqual(seqs[-1], 80)
        self.assertEqual(page["latest"], 80)
        _status, window = self.get("/tail?from=10&limit=5", token=self.token)
        self.assertEqual(
            [row["seq"] for row in window["events"]], [10, 11, 12, 13, 14])


class TypedReferenceTests(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.store = TypedStore(Path(self._tmpdir.name) / "journal.db")

    def tearDown(self):
        self.store.close()
        self._tmpdir.cleanup()

    def test_a_label_or_claim_without_an_issue_is_rejected(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.store.set_claim(R, 404, "nobody", taken=True, at=NOW)
        self.store._db.rollback()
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


if __name__ == "__main__":
    unittest.main()
