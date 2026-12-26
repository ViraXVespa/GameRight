from __future__ import annotations
from journalpostgreskit import *  # noqa: F401,F403
import tempfile
import threading
import time
from pathlib import Path
from gameright.signal.envelope import make_event  # noqa: E402
from gameright.signal.journal import SqliteJournal, journal_backend_for, open_journal  # noqa: E402
from gameright.signal.journal_postgres import JournalConnectionLost, JournalOpenLockTimeout, PostgresJournal  # noqa: E402
from journalpostgreskit import event


class PostgresJournal_part2:
    def test_chain_matches_sqlite_over_the_same_history(self):
        journal = self._fresh()
        with tempfile.TemporaryDirectory() as tmp:
            lite = SqliteJournal(Path(tmp) / "journal.db")
            for i in range(6):
                journal.append(event(i))
                lite.append(event(i))
            assert journal.verify().ok and lite.verify().ok
            sql = "SELECT chain FROM events ORDER BY seq"
            pg_chains = [row[0] for row in journal._db.execute(sql)]
            lite_chains = [row[0] for row in lite._db.execute(sql)]
            assert pg_chains == lite_chains
            lite.close()

    def test_notify_arrives_on_append_and_not_on_duplicate(self):
        listener = self._fresh()
        writer = PostgresJournal(self.dsn)
        self._journals.append(writer)

        def listen(collect: list, timeout: float):
            for notice in listener.subscribe(timeout=timeout):
                collect.append(notice)

        notices: list = []
        thread = threading.Thread(target=listen, args=(notices, 5), daemon=True)
        thread.start()
        time.sleep(0.5)  # the LISTEN stands before the append
        ev = event(1)
        result = writer.append(ev)
        thread.join(timeout=10)
        assert len(notices) == 1
        assert notices[0].seq == result.seq
        assert (notices[0].event_id, notices[0].type) == (ev.event_id, ev.type)

        dup: list = []
        thread = threading.Thread(target=listen, args=(dup, 2), daemon=True)
        thread.start()
        time.sleep(0.5)
        assert not writer.append(ev).inserted  # a duplicate inserts nothing
        thread.join(timeout=8)
        assert dup == []  # and notifies nothing

    def test_concurrent_instances_no_event_lost(self):
        # Two instances appending at once — #983, in Postgres form.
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

    def test_append_recovers_after_the_backend_is_terminated(self):
        # GR #1535's sever, at the server: the journal's
        # standing connection is terminated under it, and the
        # next operation re-establishes inside the bound —
        # the store recovers; it does not hang on a connection
        # that will never answer again.
        import psycopg

        journal = self._fresh()
        journal.append(event(1))
        maint = psycopg.connect(self._maint_dsn, autocommit=True)
        maint.execute(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity"
            " WHERE datname = %s AND pid <> pg_backend_pid()",
            (self._scratch,),
        )
        maint.close()
        time.sleep(0.2)  # the termination lands before the next use
        result = journal.append(event(2))
        assert result.inserted
        assert journal.count() == 2
        assert journal.connection_state() == ("ok", None)
        assert journal.verify().ok

    def test_standing_prime_restores_the_rows_at_open(self):
        # GR #1690's specimen, reversed: a journal whose
        # standing rows are wiped under it — the #1656
        # switch's own state, rows never derived over a
        # standing log — derives them at the next open,
        # inside the migration window, and stamps form 2;
        # the open after performs no replay.
        import psycopg

        def worker(i, kind, at):
            return make_event(
                kind, occurred_at=at, observed_at=at,
                provenance="reported", source_key=f"prime:{i}",
                source_record={}, ingress="test",
                repo="ViraXVespa/GameRight", worker="w1",
                sub_contact="GameRight desk", summary=kind,
                line="Primed worker")

        conn = psycopg.connect(self.dsn, autocommit=True)
        for tbl in (
            "events", "journal_census", "journal_schema_form",
            "standing_prime", "standing_workers", "standing_items",
            "standing_desks", "standing_triggers", "standing_kinds",
            "standing_samples", "standing_figure_hits",
            "standing_gpu",
        ):
            conn.execute(f"DROP TABLE IF EXISTS {tbl} CASCADE")
        conn.close()
        journal = PostgresJournal(self.dsn)
        self._journals.append(journal)
        journal.append(worker(1, "worker.started", 3000.0))
        journal.append(worker(2, "worker.started", 3010.0))
        _head, record = journal.standing_record(3020.0)
        assert record["counts"]["workers"] == 1
        journal.close()
        conn = psycopg.connect(self.dsn, autocommit=True)
        samples = conn.execute(
            "SELECT COUNT(*) FROM standing_samples").fetchone()[0]
        assert samples == 2
        for tbl in (
            "standing_workers", "standing_items", "standing_desks",
            "standing_triggers", "standing_kinds",
            "standing_samples", "standing_figure_hits",
            "standing_gpu", "standing_prime",
        ):
            conn.execute(f"DELETE FROM {tbl}")
        conn.execute("DELETE FROM journal_schema_form")
        conn.close()
        primed = PostgresJournal(self.dsn)
        self._journals.append(primed)
        _head, record = primed.standing_record(3020.0)
        assert record["counts"]["workers"] == 1, record["counts"]
        worker_row = record["workers"]["GameRight desk|w1"]
        assert worker_row["open"]
        assert worker_row["face"]["line"] == "Primed worker"
        conn = psycopg.connect(self.dsn, autocommit=True)
        assert conn.execute(
            "SELECT COUNT(*) FROM standing_samples"
        ).fetchone()[0] == samples
        assert conn.execute(
            "SELECT form FROM journal_schema_form WHERE id = 1"
        ).fetchone()[0] == 2
        assert conn.execute(
            "SELECT primed_through FROM standing_prime WHERE id = 1"
        ).fetchone()[0] == 2
        conn.close()
        primed.close()
        again = PostgresJournal(self.dsn)
        self._journals.append(again)
        conn = psycopg.connect(self.dsn, autocommit=True)
        assert conn.execute(
            "SELECT COUNT(*) FROM standing_samples"
        ).fetchone()[0] == samples
        conn.close()

    def test_open_journal_dispatches_on_the_denomination(self):
        # self.dsn is a keyword conninfo (make_conninfo's form);
        # the maintenance DSN is the URI form. Both denominate
        # the Postgres store.
        journal = open_journal(self.dsn)
        self._journals.append(journal)
        assert isinstance(journal, PostgresJournal)
        uri_journal = open_journal(self._maint_dsn)
        self._journals.append(uri_journal)
        assert isinstance(uri_journal, PostgresJournal)
        with tempfile.TemporaryDirectory() as tmp:
            lite = open_journal(Path(tmp) / "journal.db")
            assert isinstance(lite, SqliteJournal)
            lite.close()
