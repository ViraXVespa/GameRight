"""The Postgres journal store (GR #1091), over a real server:
the journal contract's standing specimens against the optional
backend, plus the two proofs only this backend can give — a
NOTIFY arriving at a LISTENing consumer on append, and the chain
reading identically over the same history under both backends.

The suite in unittest form. The class stands only where
``GAMERIGHT_TEST_POSTGRES_DSN`` names a reachable server the run
may create a scratch database on; everywhere else it skips with
the reason named. Board CI carries no Postgres today — that gap
is denominated on #1091; the standing witness is the proof run
against the deployment host's own PostgreSQL, recorded there.
"""

from __future__ import annotations

import os
import sys
import tempfile
import threading
import time
import unittest
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.envelope import make_event  # noqa: E402
from gameright.signal.journal import SqliteJournal, open_journal  # noqa: E402
from gameright.signal.journal_postgres import PostgresJournal  # noqa: E402

DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"


def event(i: int, ingress: str = "test"):
    return make_event(
        "issue.updated",
        occurred_at=2000.0 + i,
        observed_at=2000.0 + i,
        provenance="reported",
        source_key=f"test:{ingress}:{i}",
        source_record={"i": i},
        ingress=ingress,
        repo="ViraXVespa/GameRight",
        summary=f"event {i}",
    )


class PostgresJournalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        dsn = os.environ.get(DSN_ENV)
        if not dsn:
            raise unittest.SkipTest(
                f"{DSN_ENV} is not set — no Postgres server stands for this "
                "proof (board CI carries none; see #1091 for the standing witness)"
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
        maint.execute(
            psycopg.sql.SQL("CREATE DATABASE {}").format(
                psycopg.sql.Identifier(cls._scratch)
            )
        )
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
        maint.execute(
            psycopg.sql.SQL("DROP DATABASE IF EXISTS {}").format(
                psycopg.sql.Identifier(cls._scratch)
            )
        )
        maint.close()

    def setUp(self):
        self._journals: list[PostgresJournal] = []

    def tearDown(self):
        for journal in self._journals:
            journal.close()

    def _fresh(self) -> PostgresJournal:
        import psycopg

        conn = psycopg.connect(self.dsn, autocommit=True)
        conn.execute("DROP TABLE IF EXISTS events")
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
            assert not hasattr(journal, name), f"journal grew a {name} method — it is append-only"

    def test_chain_matches_sqlite_over_the_same_history(self):
        journal = self._fresh()
        with tempfile.TemporaryDirectory() as tmp:
            sqlite_journal = SqliteJournal(Path(tmp) / "journal.db")
            for i in range(6):
                journal.append(event(i))
                sqlite_journal.append(event(i))
            assert journal.verify().ok and sqlite_journal.verify().ok
            pg_chains = [
                row[0]
                for row in journal._db.execute("SELECT chain FROM events ORDER BY seq")
            ]
            lite_chains = [
                row[0]
                for row in sqlite_journal._db.execute("SELECT chain FROM events ORDER BY seq")
            ]
            assert pg_chains == lite_chains
            sqlite_journal.close()

    def test_notify_arrives_on_append_and_not_on_duplicate(self):
        listener = self._fresh()
        writer = PostgresJournal(self.dsn)
        self._journals.append(writer)
        notices: list = []

        def listen(collect: list, timeout: float):
            for notice in listener.subscribe(timeout=timeout):
                collect.append(notice)

        thread = threading.Thread(target=listen, args=(notices, 5), daemon=True)
        thread.start()
        time.sleep(0.5)  # the LISTEN stands before the append
        ev = event(1)
        result = writer.append(ev)
        thread.join(timeout=10)
        assert len(notices) == 1
        assert notices[0].seq == result.seq
        assert notices[0].event_id == ev.event_id and notices[0].type == ev.type

        dup_notices: list = []
        thread = threading.Thread(target=listen, args=(dup_notices, 2), daemon=True)
        thread.start()
        time.sleep(0.5)
        assert not writer.append(ev).inserted  # a duplicate inserts nothing
        thread.join(timeout=8)
        assert dup_notices == []  # and notifies nothing

    def test_concurrent_instances_no_event_lost(self):
        # Two journal instances (two processes' shape) appending at
        # once: the advisory lock serializes them, every event is
        # journaled once, the sequences are a clean 1..2N, and the
        # chain still verifies — the #983 concern, in Postgres form.
        first = self._fresh()
        second = PostgresJournal(self.dsn)
        self._journals.append(second)
        per_ingress = 30

        def publish(journal, ingress: str, offset: int):
            for i in range(per_ingress):
                journal.append(event(offset + i, ingress=ingress))

        threads = [
            threading.Thread(target=publish, args=(first, "ingress-a", 0)),
            threading.Thread(target=publish, args=(second, "ingress-b", 10_000)),
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        assert first.count() == 2 * per_ingress
        seqs = [seq for seq, _ in first.read().events]
        assert seqs == list(range(1, 2 * per_ingress + 1))
        assert first.verify().ok

    def test_open_journal_dispatches_on_the_denomination(self):
        journal = open_journal(self.dsn)
        self._journals.append(journal)
        assert isinstance(journal, PostgresJournal)
        with tempfile.TemporaryDirectory() as tmp:
            lite = open_journal(Path(tmp) / "journal.db")
            assert isinstance(lite, SqliteJournal)
            lite.close()


if __name__ == "__main__":
    unittest.main()
