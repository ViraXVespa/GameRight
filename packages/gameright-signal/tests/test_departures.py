"""The departure derivation (GR #1584): a NOTIFY subscriber
of the signal store that disconnects without a graceful
exit stands journaled by the store itself.

The pure derivation is proved here over registry rows and
activity pairs as data — the noting's whole judgment: a
backend standing under its own pid and start derives
nothing; a backend gone with no grace standing earns one
``worker.departed`` naming the client, addressed to its
desk; either grace — the journal's finishing route for
the client at or after its subscription — closes the row
with no entry; a reused pid is a different backend. The
staffing fold's reading is proved with it: the entry ends
the worker's open lifecycle as a finish does.

The store class stands only where
``GAMERIGHT_TEST_POSTGRES_DSN`` names a reachable server
the run may create a scratch database on (the Postgres
journal suite's standing form); elsewhere it skips with
the reason named. Against the real server it proves the
acceptance whole: a subscription's backend terminated
server-side — the subscriber given no chance to stand
down — is journaled by the store's own noting, exactly
once; a subscription closed in order writes nothing; and
a vanished subscriber whose journal holds its finish is
verified graceful by the journal route and writes
nothing.
"""

from __future__ import annotations

import os
import sys
import threading
import time
import unittest
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import departures  # noqa: E402
from gameright.signal import staffing  # noqa: E402
from gameright.signal.envelope import make_event  # noqa: E402

NOW = 5000.0


def row(**over):
    base = {
        "id": 7, "client": "seat-1", "desk": "GameRight",
        "backend_pid": 4242, "backend_start": 1000.0,
        "client_addr": "127.0.0.1", "client_port": 55100,
        "subscribed_at": 2000.0, "ended_at": None,
    }
    base.update(over)
    return base


class DerivationTests(unittest.TestCase):
    def test_a_standing_backend_derives_nothing(self):
        result = departures.derive_departures(
            [row()], {(4242, 1000.0)}, {}, NOW)
        self.assertEqual(result.departures, [])
        self.assertEqual(result.graced, [])

    def test_a_vanished_backend_with_no_grace_earns_its_entry(self):
        result = departures.derive_departures([row()], set(), {}, NOW)
        self.assertEqual(result.graced, [])
        (standing, event), = result.departures
        self.assertEqual(standing["id"], 7)
        self.assertEqual(event.type, "worker.departed")
        self.assertEqual(event.worker, "seat-1")
        self.assertEqual(event.sub_contact, "GameRight")
        self.assertEqual(event.provenance, "derived")
        self.assertEqual(event.ingress, "store")
        # One entry per subscription, ever: the source key is
        # the registry row's identity, so a re-derived
        # departure dedupes at the journal.
        self.assertEqual(event.source_key, "departure:7")
        self.assertEqual(event.dedupe_key,
                         departures.departure_event(row(), NOW).dedupe_key)
        self.assertEqual(event.refs["backend_pid"], 4242)
        self.assertEqual(event.refs["client_addr"], "127.0.0.1")
        self.assertEqual(event.refs["derivation"], "departure")

    def test_a_reused_pid_is_a_different_backend(self):
        # The pid stands again — under a later start. The
        # original backend is gone; the departure stands.
        result = departures.derive_departures(
            [row()], {(4242, 3000.0)}, {}, NOW)
        self.assertEqual(len(result.departures), 1)
        self.assertEqual(result.graced, [])

    def test_the_journal_route_verifies_grace(self):
        # The journal holds the client's finish at or after
        # its subscription: it exited by its own record,
        # whatever its connection did — no entry, and the
        # row stands in the pass's graced set for the caller
        # to close.
        result = departures.derive_departures(
            [row()], set(), {"seat-1": 2500.0}, NOW)
        self.assertEqual(result.departures, [])
        self.assertEqual([r["id"] for r in result.graced], [7])

    def test_a_finish_before_the_subscription_graces_nothing(self):
        # An earlier session's finish is not this session's
        # stand-down: the finish predates the subscription.
        result = departures.derive_departures(
            [row()], set(), {"seat-1": 1500.0}, NOW)
        self.assertEqual(len(result.departures), 1)
        self.assertEqual(result.graced, [])

    def test_another_clients_finish_graces_nothing(self):
        result = departures.derive_departures(
            [row()], set(), {"seat-2": 2500.0}, NOW)
        self.assertEqual(len(result.departures), 1)

    def test_ended_rows_are_not_candidates(self):
        ended = row(ended_at=4000.0)
        result = departures.derive_departures([ended], set(), {}, NOW)
        self.assertEqual(result.departures, [])
        self.assertEqual(result.graced, [])
        self.assertEqual(departures.open_subscriptions([ended, row()]),
                         [row()])

    def test_each_departed_subscription_earns_its_own_entry(self):
        rows = [row(), row(id=8, client="seat-2", backend_pid=4243)]
        result = departures.derive_departures(
            rows, {(4243, 1000.0)}, {}, NOW)
        self.assertEqual([e.worker for _r, e in result.departures],
                         ["seat-1"])


class StaffingReadingTests(unittest.TestCase):
    """The staffing derivation reads departures from the
    store's entries: a departed event ends the worker's
    open lifecycle as a finish does (GR #1584's
    acceptance, last clause)."""

    def _pool(self):
        return staffing.Pool(name="game", desk="GameRight",
                             repos=("ViraXVespa/GameRight",), order=1)

    def _started(self):
        return make_event(
            "worker.started", occurred_at=2000.0, observed_at=2000.0,
            provenance="reported", source_key="test:start:seat-1",
            source_record={}, ingress="test", sub_contact="GameRight",
            worker="seat-1", refs={"issue_ref": "GameRight#1584"})

    def test_a_departed_worker_leaves_the_open_set(self):
        departed = departures.departure_event(row(), NOW)
        members = staffing.open_members(
            [self._started(), departed], self._pool())
        self.assertEqual(members, {})

    def test_without_the_entry_the_worker_stands_open(self):
        members = staffing.open_members([self._started()], self._pool())
        self.assertIn("seat-1", members)


DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"


class PostgresDepartureTests(unittest.TestCase):
    """The store's noting against a real server, in the
    Postgres journal suite's gated form."""

    @classmethod
    def setUpClass(cls):
        dsn = os.environ.get(DSN_ENV)
        if not dsn:
            raise unittest.SkipTest(
                f"{DSN_ENV} is not set — no Postgres server stands for "
                "this proof (board CI carries none; see #1091)")
        try:
            import psycopg
            from psycopg import conninfo
        except ImportError:
            raise unittest.SkipTest(
                "psycopg is not installed — the postgres extra is the cure")
        try:
            maint = psycopg.connect(dsn, connect_timeout=5, autocommit=True)
        except Exception as exc:
            raise unittest.SkipTest(
                f"the named Postgres server does not answer: {exc}")
        cls._scratch = f"gr_sig_test_{uuid.uuid4().hex[:12]}"
        maint.execute(psycopg.sql.SQL("CREATE DATABASE {}").format(
            psycopg.sql.Identifier(cls._scratch)))
        maint.close()
        cls._maint_dsn = dsn
        cls.dsn = conninfo.make_conninfo(dsn, dbname=cls._scratch)

    @classmethod
    def tearDownClass(cls):
        import psycopg

        maint = psycopg.connect(cls._maint_dsn, connect_timeout=5,
                                autocommit=True)
        maint.execute(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity"
            " WHERE datname = %s", (cls._scratch,))
        maint.execute(psycopg.sql.SQL("DROP DATABASE {}").format(
            psycopg.sql.Identifier(cls._scratch)))
        maint.close()

    def setUp(self):
        from gameright.signal.journal_postgres import PostgresJournal

        self.journal = PostgresJournal(self.dsn)

    def tearDown(self):
        self.journal.close()

    # -- helpers -------------------------------------------

    def _subscribe_in_thread(self, client: str, desk: str):
        """Stand one subscription up in a thread and return
        (thread, holder): the holder collects its notices
        and any error its loop ends on."""
        holder: dict = {"notices": [], "error": None}

        def run():
            try:
                for notice in self.journal.subscribe(
                        timeout=30.0, client=client, desk=desk):
                    holder["notices"].append(notice)
            except Exception as exc:  # the killed backend's word
                holder["error"] = exc

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread, holder

    def _registry_rows(self, client: str):
        import psycopg

        with psycopg.connect(self.dsn, autocommit=True) as db:
            return db.execute(
                "SELECT id, client, desk, backend_pid, ended_at, ending,"
                " departed_seq FROM subscriptions WHERE client = %s"
                " ORDER BY id", (client,)
            ).fetchall()

    def _await_registry(self, client: str):
        deadline = time.time() + 15.0
        while time.time() < deadline:
            rows = self._registry_rows(client)
            if rows:
                return rows
            time.sleep(0.1)
        self.fail(f"the registry never recorded {client}'s subscription")

    def _kill_backend(self, pid: int):
        import psycopg

        with psycopg.connect(self.dsn, autocommit=True) as db:
            db.execute("SELECT pg_terminate_backend(%s)", (pid,))

    def _departed_events(self, worker: str):
        read = self.journal.read()
        return [ev for _seq, ev in read.events
                if ev.type == "worker.departed" and ev.worker == worker]

    # -- the acceptance's three shapes ----------------------

    def test_a_killed_subscriber_is_journaled_by_the_store(self):
        thread, _holder = self._subscribe_in_thread("seat-killed",
                                                    "GameRight")
        (row,) = self._await_registry("seat-killed")
        _id, _client, _desk, pid, _ended, _ending, _seq = row
        # The subscriber is given no chance to stand down:
        # its backend is terminated server-side, as a killed
        # process or a lost host presents to the store.
        self._kill_backend(pid)
        thread.join(timeout=15.0)

        appended = [ev for ev in self.journal.note_departures(time.time())
                    if ev.worker == "seat-killed"]
        self.assertEqual(len(appended), 1)
        event = appended[0]
        self.assertEqual(event.type, "worker.departed")
        self.assertEqual(event.worker, "seat-killed")
        self.assertEqual(event.sub_contact, "GameRight")
        # The record reads back whole from the journal.
        (standing,) = self._departed_events("seat-killed")
        self.assertEqual(standing.dedupe_key, event.dedupe_key)
        self.assertEqual(standing.refs["backend_pid"], pid)
        # The registry row closed as departed, naming the
        # entry's sequence; a second noting writes nothing.
        (row,) = self._registry_rows("seat-killed")
        self.assertEqual(row[5], "departed")
        self.assertIsNotNone(row[6])
        self.assertEqual(self.journal.note_departures(time.time()), [])
        self.assertEqual(len(self._departed_events("seat-killed")), 1)

    def test_a_subscription_closed_in_order_writes_nothing(self):
        gen = self.journal.subscribe(timeout=0.5, client="seat-polite",
                                     desk="GameRight")
        for _notice in gen:
            pass  # the timeout ends it, in order
        (row,) = self._await_registry("seat-polite")
        self.assertEqual(row[5], "graceful")
        self.assertEqual(
            [ev for ev in self.journal.note_departures(time.time())
             if ev.worker == "seat-polite"], [])
        self.assertEqual(self._departed_events("seat-polite"), [])

    def test_a_finish_in_the_journal_verifies_grace(self):
        thread, _holder = self._subscribe_in_thread("seat-finished",
                                                    "GameRight")
        (row,) = self._await_registry("seat-finished")
        pid = row[3]
        self._kill_backend(pid)
        thread.join(timeout=15.0)
        # Its connection died — but the journal holds its
        # finishing route, at a moment after it subscribed:
        # it exited by its own record, and no entry stands.
        finish = make_event(
            "worker.finished", occurred_at=time.time(),
            observed_at=time.time(), provenance="reported",
            source_key="test:finish:seat-finished", source_record={},
            ingress="test", sub_contact="GameRight",
            worker="seat-finished", refs={"issue_ref": "GameRight#1584"})
        self.journal.append(finish)
        self.assertEqual(
            [ev for ev in self.journal.note_departures(time.time())
             if ev.worker == "seat-finished"], [])
        self.assertEqual(self._departed_events("seat-finished"), [])
        (row,) = self._registry_rows("seat-finished")
        self.assertEqual(row[5], "graceful")


if __name__ == "__main__":
    unittest.main()
