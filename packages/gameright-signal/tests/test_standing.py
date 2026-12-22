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


class StandingPrimeTests(unittest.TestCase):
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

    def test_a_pre_rule_success_row_clears_at_open(self):
        # GR #1728's relic clear: a standing row the old
        # writing projected for a successful firing is
        # derived state under no rule now; the open under
        # the rule clears it, and a failure's row stands.
        journal = SqliteJournal(self.path)
        journal.append(event(
            "x1", "trigger.fired", NOW - 100,
            refs={"trigger": "t-fail", "outcome": "failed"},
            summary="trigger fired"))
        self._raw(
            "INSERT INTO standing_triggers"
            " (tkey, repo, at, outcome, detail) VALUES"
            " ('t-old', '', ?, 'delivered', '')",
            (NOW - 50,))
        journal.close()
        again = SqliteJournal(self.path)
        _head, record = again.standing_record(NOW)
        self.assertEqual(
            [f["key"] for f in record["triggers"]["fired"]],
            ["t-fail"])
        again.close()

    def test_a_trigger_row_stands_on_its_failures_only(self):
        # GR #1728, the receipts rule, at the projection: a
        # successful firing's receipt projects no standing
        # row, and a later success does not move a row a
        # failure stands on — the standing row is the
        # trigger's last tracked (failed) firing.
        journal = SqliteJournal(self.path)
        journal.append(event(
            "r1", "trigger.fired", NOW - 300,
            refs={"trigger": "t-quiet", "outcome": "quiet"},
            summary="trigger fired"))
        journal.append(event(
            "r2", "trigger.fired", NOW - 200,
            refs={"trigger": "t-fail", "outcome": "failed",
                  "detail": "the firing errored"},
            summary="trigger fired"))
        journal.append(event(
            "r3", "trigger.fired", NOW - 100,
            refs={"trigger": "t-fail", "outcome": "delivered"},
            summary="trigger fired"))
        _head, record = journal.standing_record(NOW)
        fired = record["triggers"]["fired"]
        self.assertEqual([f["key"] for f in fired], ["t-fail"])
        self.assertEqual(fired[0]["outcome"], "failed")
        self.assertEqual(fired[0]["at"], NOW - 200)
        journal.close()


class FlagStopStandingTests(unittest.TestCase):
    """The flag stop on the standing rows (GR #1693): the
    filing's proof — a seat stopped on a flag in a staged
    act stands on the record as stopped-on-flag in the
    same minute, from the projection's rows; its clearance
    event closes the state and the read-back agrees; the
    specimen is the census's frozen tree replayed in
    miniature (a stop, a span, a release), each transition
    read off the one projection."""

    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.path = Path(self._tmpdir.name) / "journal.db"
        self.journal = SqliteJournal(self.path)

    def tearDown(self):
        self.journal.close()
        self._tmpdir.cleanup()

    def test_stop_span_release_read_off_the_projection(self):
        j = self.journal
        j.append(event(
            "f1", "worker.started", NOW - 3600, worker="seat-a",
            sub_contact="GameRight desk",
            refs={"issue_ref": "GameRight#1693"},
            summary="worker started", line="At work"))
        # The stop, read back in the same minute it lands.
        j.append(event(
            "f2", "worker.flag_stopped", NOW - 60, worker="seat-a",
            sub_contact="GameRight desk",
            refs={"issue_ref": "GameRight#1693",
                  "species": "review-checkpoint",
                  "act_blocked": "the opening reads",
                  "tree": "seat-1693-flag-signal"},
            summary="worker stopped on a flag",
            line="Stopped on a review checkpoint"))
        _head, record = j.standing_record(NOW)
        worker = record["workers"]["GameRight desk|seat-a"]
        self.assertTrue(worker["open"])
        self.assertEqual(worker["flagStop"], {
            "species": "review-checkpoint",
            "act": "the opening reads",
            "tree": "seat-1693-flag-signal", "at": NOW - 60})
        # Not working, not vanished: the count names it.
        self.assertEqual(record["counts"]["workers"], 0)
        self.assertEqual(record["counts"]["workersFlagStopped"], 1)
        self.assertFalse(worker["stale"])
        # The clearance closes the state; the read-back
        # agrees.
        j.append(event(
            "f3", "worker.flag_cleared", NOW - 30, worker="seat-a",
            sub_contact="GameRight desk",
            refs={"issue_ref": "GameRight#1693",
                  "clearance": "review-pass"},
            summary="flag stop cleared", line="Cleared"))
        _head, record = j.standing_record(NOW)
        worker = record["workers"]["GameRight desk|seat-a"]
        self.assertIsNone(worker["flagStop"])
        self.assertEqual(record["counts"]["workers"], 1)
        self.assertEqual(record["counts"]["workersFlagStopped"], 0)

    def test_a_prime_rederives_the_stop_from_the_log(self):
        # The prime is the append path's own derivation
        # replayed: a primed journal's stop rows are the
        # rows its appends built, by construction.
        j = self.journal
        j.append(event(
            "p1", "worker.started", NOW - 3600, worker="seat-a",
            sub_contact="GameRight desk",
            refs={"issue_ref": "GameRight#1693"},
            summary="worker started"))
        j.append(event(
            "p2", "worker.flag_stopped", NOW - 60, worker="seat-a",
            sub_contact="GameRight desk",
            refs={"issue_ref": "GameRight#1693",
                  "species": "approval",
                  "act_blocked": "the push",
                  "tree": "seat-1693-flag-signal"},
            summary="worker stopped on a flag"))
        _head, before = j.standing_record(NOW)
        from gameright.signal import standing
        standing.prime(j._db, postgres=False)
        _head, after = j.standing_record(NOW)
        self.assertEqual(
            after["workers"]["GameRight desk|seat-a"]["flagStop"],
            before["workers"]["GameRight desk|seat-a"]["flagStop"])
        self.assertEqual(after["counts"]["workersFlagStopped"], 1)

    def test_a_stop_with_no_start_stands_on_the_rows(self):
        j = self.journal
        j.append(event(
            "g1", "worker.flag_stopped", NOW - 60,
            worker="seat-ghost", sub_contact="GameRight desk",
            refs={"issue_ref": "GameRight#1693",
                  "species": "approval",
                  "act_blocked": "the first read",
                  "tree": "tree-ghost"},
            summary="worker stopped on a flag"))
        _head, record = j.standing_record(NOW)
        worker = record["workers"]["GameRight desk|seat-ghost"]
        self.assertFalse(worker["open"])
        self.assertEqual(worker["flagStop"]["species"], "approval")
        self.assertEqual(worker["flagStop"]["tree"], "tree-ghost")

    def test_a_finish_closes_the_stop_on_the_rows(self):
        j = self.journal
        j.append(event(
            "c1", "worker.started", NOW - 3600, worker="seat-a",
            sub_contact="GameRight desk",
            refs={"issue_ref": "GameRight#1693"},
            summary="worker started"))
        j.append(event(
            "c2", "worker.flag_stopped", NOW - 3000, worker="seat-a",
            sub_contact="GameRight desk",
            refs={"issue_ref": "GameRight#1693",
                  "species": "review-checkpoint",
                  "act_blocked": "the reads", "tree": "tree-1"},
            summary="worker stopped on a flag"))
        j.append(event(
            "c3", "worker.finished", NOW - 60, worker="seat-a",
            sub_contact="GameRight desk",
            refs={"issue_ref": "GameRight#1693"},
            summary="worker finished"))
        _head, record = j.standing_record(NOW)
        worker = record["workers"]["GameRight desk|seat-a"]
        self.assertFalse(worker["open"])
        self.assertIsNone(worker["flagStop"])
        self.assertEqual(record["counts"]["workersFlagStopped"], 0)


if __name__ == "__main__":
    unittest.main()
