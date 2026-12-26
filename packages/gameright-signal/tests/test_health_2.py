from __future__ import annotations
from healthkit import *  # noqa: F401,F403
import json
import tempfile
import threading
import time
import unittest
from pathlib import Path
from gameright.signal.journal import (  # noqa: E402
    GENESIS,
    HEALTH_ADVANCE_BUDGET,
    SqliteJournal,
    _chain,
)
from healthkit import bulk_fill, event


class HealthScaleTests(unittest.TestCase):
    """At specimen scale the converged health answer is prompt:
    its cost is the count and the handful of rows appended
    since the last answer, not the journal's size."""

    def test_converged_health_is_prompt_at_scale(self):
        tmpdir = tempfile.TemporaryDirectory()
        journal = SqliteJournal(Path(tmpdir.name) / "j.db")
        total = 24000
        bulk_fill(journal, total)
        started = time.perf_counter()
        health = journal.health()
        elapsed = time.perf_counter() - started
        self.assertTrue(health.chain_ok)
        self.assertEqual(health.events, total)
        self.assertEqual(health.chain_verified_through, 0)
        self.assertLess(
            elapsed, 2.0,
            f"a health answer took {elapsed:.2f}s at "
            f"{total} events — the walk is back on the path")
        while journal.advance_verification(8192):
            pass
        self.assertEqual(journal.health().chain_verified_through, total)
        journal.close()
        tmpdir.cleanup()


class StoreWatchTests(unittest.TestCase):
    """The serve's own watch over its store (GR #1535): while
    the store's recovery stands inside its bound the serve
    serves on; a store that declares its connection lost ends
    the serve, so the deployment's restart-on-failure
    supervision fires — a live process serving nothing is the
    hang the issue files."""

    def test_the_watch_stops_the_server_when_the_store_gives_up(self):
        from gameright.signal.publish import _store_watch

        class FatalJournal:
            def __init__(self):
                self.fatal = False

            def connection_fatal(self):
                return self.fatal

        class RecordingServer:
            def __init__(self):
                self.stopped = threading.Event()

            def shutdown(self):
                self.stopped.set()

        journal = FatalJournal()
        server = RecordingServer()
        stop = threading.Event()
        watch = threading.Thread(
            target=_store_watch, args=(journal, server, stop), daemon=True)
        watch.start()
        try:
            self.assertFalse(server.stopped.wait(0.3))
            journal.fatal = True
            self.assertTrue(server.stopped.wait(5))
        finally:
            stop.set()
            watch.join(timeout=5)


class PostgresHealthTests(unittest.TestCase):
    """The health form against the live backend, gated the
    standing way: no DSN, no proof — board CI carries none;
    the witness stands where a server is named."""

    DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"

    @classmethod
    def setUpClass(cls):
        import os
        import uuid

        dsn = os.environ.get(cls.DSN_ENV)
        if not dsn:
            raise unittest.SkipTest(
                f"{cls.DSN_ENV} is not set — no Postgres server stands "
                "for this proof (board CI carries none)")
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
        create = psycopg.sql.SQL("CREATE DATABASE {}")
        maint.execute(create.format(psycopg.sql.Identifier(cls._scratch)))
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
        drop = psycopg.sql.SQL("DROP DATABASE IF EXISTS {}")
        maint.execute(drop.format(psycopg.sql.Identifier(cls._scratch)))
        maint.close()

    def _fresh(self):
        import psycopg

        from gameright.signal.journal_postgres import PostgresJournal

        conn = psycopg.connect(self.dsn, autocommit=True)
        # CASCADE, as in test_journal_postgres' reset (GR
        # #1304): the state view stands over the table once a
        # journal has opened, and the journal constructed
        # below re-states the schema whole.
        conn.execute("DROP TABLE IF EXISTS events CASCADE")
        conn.close()
        return PostgresJournal(self.dsn)

    def test_postgres_health_frontier(self):
        journal = self._fresh()
        for i in range(6):
            journal.append(event(f"p:{i}", 1000.0 + i))
        self.assertEqual(journal.advance_verification(2), 2)
        health = journal.health()
        self.assertTrue(health.chain_ok)
        self.assertEqual(health.events, 6)
        self.assertEqual(health.chain_verified_through, 2)
        self.assertEqual(journal.advance_verification(10), 4)
        self.assertEqual(journal.health().chain_verified_through, 6)
        journal.close()

    def test_postgres_health_latches_a_tamper(self):
        import psycopg

        journal = self._fresh()
        for i in range(4):
            journal.append(event(f"p:{i}", 1000.0 + i))
        journal.close()
        conn = psycopg.connect(self.dsn, autocommit=True)
        row = conn.execute(
            "SELECT envelope FROM events WHERE seq = 2").fetchone()
        envelope = json.loads(row[0])
        envelope["summary"] = "tampered"
        conn.execute("UPDATE events SET envelope = %s WHERE seq = 2",
                     (json.dumps(envelope, sort_keys=True),))
        conn.close()
        from gameright.signal.journal_postgres import PostgresJournal

        reopened = PostgresJournal(self.dsn)
        health = reopened.health()
        self.assertTrue(health.chain_ok)
        self.assertEqual(health.chain_verified_through, 0)
        verdict = reopened.verify()
        self.assertFalse(verdict.ok)
        self.assertEqual(verdict.first_bad_seq, 2)
        reopened.advance_verification(10)
        health = reopened.health()
        self.assertFalse(health.chain_ok)
        self.assertEqual(health.chain_first_bad_seq, 2)
        reopened.close()


if __name__ == "__main__":
    unittest.main()
