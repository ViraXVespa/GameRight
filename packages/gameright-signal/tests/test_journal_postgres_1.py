from __future__ import annotations
from journalpostgreskit import *  # noqa: F401,F403
import os
import time
import unittest
import uuid
from gameright.signal.journal_postgres import JournalConnectionLost, JournalOpenLockTimeout, PostgresJournal  # noqa: E402
from journalpostgreskit import DSN_ENV, event
from test_journal_postgres_2 import PostgresJournal_part2


class PostgresJournalTests(unittest.TestCase, PostgresJournal_part2):
    @classmethod
    def setUpClass(cls):
        dsn = os.environ.get(DSN_ENV)
        if not dsn:
            raise unittest.SkipTest(
                f"{DSN_ENV} is not set — no Postgres server stands for this proof "
                "(board CI carries none; see #1091 for the standing witness)"
            )
        try:
            import psycopg
            from psycopg import conninfo
        except ImportError:
            raise unittest.SkipTest("psycopg is not installed — the postgres extra is the cure")
        try:
            maint = psycopg.connect(dsn, connect_timeout=5, autocommit=True)
        except Exception as exc:
            raise unittest.SkipTest(f"the named Postgres server does not answer: {exc}")
        cls._scratch = f"gr_sig_test_{uuid.uuid4().hex[:12]}"
        create = psycopg.sql.SQL("CREATE DATABASE {}")
        maint.execute(create.format(psycopg.sql.Identifier(cls._scratch)))
        maint.close()
        cls._maint_dsn = dsn
        cls.dsn = conninfo.make_conninfo(dsn, dbname=cls._scratch)

    @classmethod
    def tearDownClass(cls):
        import psycopg

        maint = psycopg.connect(cls._maint_dsn, connect_timeout=5, autocommit=True)
        maint.execute(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = %s",
            (cls._scratch,),
        )
        drop = psycopg.sql.SQL("DROP DATABASE IF EXISTS {}")
        maint.execute(drop.format(psycopg.sql.Identifier(cls._scratch)))
        maint.close()

    def setUp(self):
        self._journals: list[PostgresJournal] = []

    def tearDown(self):
        for journal in self._journals:
            journal.close()

    def _fresh(self) -> PostgresJournal:
        import psycopg

        conn = psycopg.connect(self.dsn, autocommit=True)
        # CASCADE: the journal's open lays the state view over
        # the table (stateview's schema statements, applied at
        # PostgresJournal's construction), so a bare drop fails
        # wherever the view stands. The journal constructed
        # below re-states the schema whole, view included —
        # the reset symmetric with the setup (GR #1304).
        conn.execute("DROP TABLE IF EXISTS events CASCADE")
        # The census counter drops with the table it counts
        # (GR #1684): journal_census is its own table, seeded
        # only when its row is absent, so a reset that left it
        # standing left every later test in this class counting
        # its predecessors' events through count() — the
        # no-event-lost specimen read red on journals that had
        # lost nothing. The open below re-creates the table
        # and reseeds it from the fresh events table.
        conn.execute("DROP TABLE IF EXISTS journal_census")
        conn.close()
        journal = PostgresJournal(self.dsn)
        self._journals.append(journal)
        return journal

    def test_append_read_tail_count_and_dedupe(self):
        journal = self._fresh()
        seqs = [journal.append(event(i)).seq for i in range(5)]
        assert seqs == [1, 2, 3, 4, 5]
        assert journal.count() == 5
        read = journal.read(from_seq=3)
        assert [seq for seq, _ in read.events] == [3, 4, 5]
        assert [seq for seq, _ in journal.tail(2).events] == [4, 5]
        assert read.dead_letters == []
        first = journal.append(event(9))
        again = journal.append(event(9))
        assert first.inserted and not again.inserted and again.seq == first.seq
        assert journal.count() == 6
        assert journal.verify().ok

    def test_chain_verify_and_tamper_evidence(self):
        import psycopg

        journal = self._fresh()
        for i in range(4):
            journal.append(event(i))
        assert journal.verify().ok
        conn = psycopg.connect(self.dsn, autocommit=True)
        conn.execute("DELETE FROM events WHERE seq = 2")
        conn.close()
        verdict = journal.verify()
        assert not verdict.ok and verdict.first_bad_seq is not None

    def test_no_update_or_delete_surface(self):
        journal = self._fresh()
        for name in ("update", "delete", "remove", "edit", "truncate"):
            assert not hasattr(journal, name), f"journal grew a {name} method"

    def _wedged_reader(self):
        """A reader transaction standing open on the events
        table (GR #1685's specimen): a connection that read
        the log and never closed its transaction."""
        import psycopg

        conn = psycopg.connect(self.dsn)
        conn.execute(
            "SELECT seq, envelope FROM events WHERE seq >= 1 ORDER BY seq"
        ).fetchall()
        return conn

    def _idle_in_transaction(self) -> int:
        import psycopg

        maint = psycopg.connect(self.dsn, autocommit=True)
        row = maint.execute(
            "SELECT count(*) FROM pg_stat_activity"
            " WHERE datname = current_database()"
            " AND state = 'idle in transaction'"
        ).fetchone()
        maint.close()
        return int(row[0])

    def test_open_completes_while_a_reader_stands_wedged(self):
        """The specimen reversed (GR #1685): with a reader
        transaction standing open on events, a fresh open on
        a standing deployment requests no lock the reader
        blocks — it completes inside the stated bound,
        answers, and appends continue through it."""
        journal = self._fresh()
        for i in range(3):
            journal.append(event(i, ingress="wedge-open"))
        before = journal.count()
        wedge = self._wedged_reader()
        try:
            assert self._idle_in_transaction() >= 1
            started = time.monotonic()
            second = PostgresJournal(self.dsn)
            self._journals.append(second)
            elapsed = time.monotonic() - started
            assert elapsed < 20.0, f"open took {elapsed:.1f}s behind a wedged reader"
            assert second.count() == before
            landed = second.append(event(7, ingress="wedge-open"))
            assert landed.inserted
            assert second.count() == before + 1
            assert journal.read(from_seq=landed.seq).events
        finally:
            wedge.close()

    def test_reads_leave_no_open_transaction(self):
        """The reader half (GR #1685): the main connection's
        reads close their transactions, so a journal that has
        only read stands idle holding nothing — no backend of
        this database rests idle in transaction."""
        journal = self._fresh()
        for i in range(3):
            journal.append(event(i, ingress="read-rest"))
        journal.read()
        journal.tail(2)
        journal.count()
        journal.standing_record()
        assert self._idle_in_transaction() == 0

    def test_migration_window_refuses_named_inside_its_bound(self):
        """The migration window against the wedge (GR #1685):
        with the schema form reset — a pre-cure database's
        standing — an open whose trigger migration meets the
        wedged reader refuses with JournalOpenLockTimeout
        inside its stated bound, never a hang; and once the
        wedge closes, the retried open stands the form."""
        journal = self._fresh()
        for i in range(2):
            journal.append(event(i, ingress="migration-bound"))
        import psycopg

        maint = psycopg.connect(self.dsn, autocommit=True)
        maint.execute("UPDATE journal_schema_form SET form = 0 WHERE id = 1")
        maint.close()
        wedge = self._wedged_reader()
        try:
            started = time.monotonic()
            with self.assertRaises(JournalOpenLockTimeout):
                PostgresJournal(self.dsn)
            elapsed = time.monotonic() - started
            assert elapsed >= 25.0, f"refusal came at {elapsed:.1f}s — not the bounded waits"
            assert elapsed < 150.0, f"refusal took {elapsed:.1f}s — past the stated bound"
        finally:
            wedge.close()
        retried = PostgresJournal(self.dsn)
        self._journals.append(retried)
        assert retried.count() == journal.count()
        maint = psycopg.connect(self.dsn, autocommit=True)
        row = maint.execute(
            "SELECT form FROM journal_schema_form WHERE id = 1"
        ).fetchone()
        maint.close()
        assert int(row[0]) >= 1
