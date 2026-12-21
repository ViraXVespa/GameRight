"""The Postgres journal store (GR #1091), over a real server:
the contract's specimens against the optional backend, plus the
two proofs only it can give — a NOTIFY arriving at a LISTENing
consumer on append, and the chain reading identically over the
same history under both backends. The server class stands only
where ``GAMERIGHT_TEST_POSTGRES_DSN`` names a reachable server
the run may create a scratch database on; elsewhere it skips
with the reason named (board CI carries no Postgres today —
that gap is denominated on #1091).
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import threading
import time
import unittest
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import journal_postgres  # noqa: E402
from gameright.signal.envelope import make_event  # noqa: E402
from gameright.signal.journal import SqliteJournal, journal_backend_for, open_journal  # noqa: E402
from gameright.signal.journal_postgres import JournalConnectionLost, JournalOpenLockTimeout, PostgresJournal  # noqa: E402
from gameright.signal.setup import mask_dsn, run_setup  # noqa: E402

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


class JournalDenominationTests(unittest.TestCase):
    """The denomination verdict and the DSN mask — no server:
    both DSN forms name Postgres, paths name their stores, and
    no form of the mask passes a password through. (The conninfo
    verdict is the cure for the misroute the server class's
    dispatch specimen caught: a keyword conninfo used to fall
    through to the JSONL store.)"""

    def test_backend_verdicts(self):
        cases = {
            "postgres://u@h:5432/db": "postgres",
            "postgresql://u@h/db": "postgres",
            "host=h dbname=d user=u": "postgres",
            "dbname=d password=x": "postgres",
            "journal.db": "sqlite",
            "journal.sqlite3": "sqlite",
            "journal.jsonl": "jsonl",
            "some/dir/journal": "jsonl",
        }
        for ref, want in cases.items():
            assert journal_backend_for(ref) == want, ref

    def test_mask_dsn_conninfo_form(self):
        masked = mask_dsn("host=db.local port=5432 dbname=journal password=s3cret")
        assert "s3cret" not in masked
        assert "db.local" in masked and "journal" in masked
        quoted = mask_dsn("dbname=journal password='a b c'")
        assert "a b c" not in quoted and "journal" in quoted


class SetupDenominationTests(unittest.TestCase):
    """The backend denomination at setup — no server needed: the
    refusals are the denomination working."""

    def test_mask_dsn_hides_the_password(self):
        masked = mask_dsn("postgres://agent:secret@dbhost:5432/journal?sslmode=require")
        assert "secret" not in masked and "sslmode" not in masked
        assert masked == "postgres://agent@dbhost:5432/journal"

    def test_setup_default_is_sqlite_and_stands(self):
        with tempfile.TemporaryDirectory() as tmp:
            found = run_setup(tmp, ["ViraXVespa/GameRight"], ["orchestrator"])
            assert found.status == "PASS"
            assert found.fields["journal_backend"] == "sqlite"
            config = json.loads((Path(tmp) / "deployment.json").read_text(encoding="utf-8"))
            assert config["journal"] == str(Path(tmp) / "journal.db")

    def test_setup_refuses_bad_denominations_before_writing(self):
        cases = [
            {"journal_backend": "postgres", "journal_dsn": ""},  # no DSN named
            {"journal_backend": "mysql", "journal_dsn": "x"},  # no such backend
        ]
        for kwargs in cases:
            with self.subTest(**kwargs), tempfile.TemporaryDirectory() as tmp:
                found = run_setup(tmp, [], [], **kwargs)
                assert found.status == "FAIL"
                assert not (Path(tmp) / "deployment.json").exists()

    def test_setup_refuses_an_unreachable_postgres_before_writing(self):
        with tempfile.TemporaryDirectory() as tmp:
            found = run_setup(
                tmp, [], [],
                journal_backend="postgres",
                journal_dsn="postgres://postgres@127.0.0.1:1/postgres?connect_timeout=2",
            )
            assert found.status == "FAIL"
            assert found.fields["reason"] == "postgres journal did not open"
            assert not (Path(tmp) / "deployment.json").exists()
            assert "127.0.0.1" in "\n".join(found.lines)


class FakeOperationalError(Exception):
    """The driver's lost-connection word, in the fake's form."""


class FakeInterfaceError(Exception):
    """The driver's used-after-close word, in the fake's form."""


class FakeUniqueViolation(Exception):
    pass


class FakeCursor:
    def __init__(self, rows=()):
        self._rows = list(rows)

    def fetchone(self):
        return self._rows[0] if self._rows else None

    def fetchall(self):
        return list(self._rows)

    def __iter__(self):
        return iter(self._rows)


class FakeServer:
    """The recovery specimens' server: while ``up`` stands it
    answers connects and statements; dropped, every standing
    connection raises the lost-connection error and every
    connect is refused — the filed specimen's sever, in
    process, so the recovery's logic carries a proof on any
    machine (the live sever stands in the DSN-gated class
    above). Its table is the handful of statements the
    journal's main-connection paths speak."""

    def __init__(self):
        self.up = True
        self.rows = 0
        self.dedupe: dict[str, int] = {}
        self.head_chain = None

    def connect(self, dsn, **kwargs):
        if not self.up:
            raise FakeOperationalError("connection to server refused")
        return FakeConnection(self)


class FakeConnection:
    def __init__(self, server: FakeServer):
        self._server = server
        self.closed = False

    def execute(self, sql, params=()):
        if self.closed or not self._server.up:
            raise FakeOperationalError("the connection is closed")
        server = self._server
        if "COUNT(*)" in sql or "events_total" in sql:
            return FakeCursor([(server.rows,)])
        if "COALESCE(MAX(seq)" in sql:
            return FakeCursor([(server.rows,)])
        if "WHERE dedupe_key" in sql:
            seq = server.dedupe.get(params[0])
            return FakeCursor([(seq,)] if seq is not None else [])
        if "RETURNING seq" in sql:
            server.rows += 1
            server.dedupe[params[1]] = server.rows
            server.head_chain = params[8]
            return FakeCursor([(server.rows,)])
        if "SELECT chain FROM events" in sql:
            return FakeCursor([(server.head_chain,)] if server.rows else [])
        return FakeCursor()

    def commit(self):
        if self.closed or not self._server.up:
            raise FakeOperationalError("the connection is closed")

    def rollback(self):
        pass

    def close(self):
        self.closed = True


class FakePsycopg:
    """The psycopg module's shape, over a FakeServer — the
    store's ``_driver`` seam is where it plugs in."""

    OperationalError = FakeOperationalError
    InterfaceError = FakeInterfaceError

    class errors:  # noqa: N801 - the driver's own shape
        UniqueViolation = FakeUniqueViolation

    def __init__(self, server: FakeServer):
        self._server = server

    def connect(self, dsn, **kwargs):
        return self._server.connect(dsn, **kwargs)


class ConnectionRecoveryTests(unittest.TestCase):
    """The connection supervision (GR #1535), over the fake
    driver: an operation that meets a lost connection recovers
    inside the bound when the server returns; the bound
    exhausted, the store latches lost and refuses with the
    reason named; and the health answer names the recovering
    state while a recovery stands in flight."""

    def setUp(self):
        self.server = FakeServer()
        self._real_driver = journal_postgres._driver
        journal_postgres._driver = lambda: FakePsycopg(self.server)
        self._real_shape = (
            journal_postgres.RECOVERY_BOUND_SECONDS,
            journal_postgres.RECOVERY_BACKOFF_START,
            journal_postgres.RECOVERY_BACKOFF_CAP,
        )
        # The recovery's clock at specimen scale: the bound and
        # the backoff shrink so a test lives in fractions of a
        # second; the shape — retries on a backoff inside a
        # stated bound — is the standing form's own.
        journal_postgres.RECOVERY_BOUND_SECONDS = 5.0
        journal_postgres.RECOVERY_BACKOFF_START = 0.01
        journal_postgres.RECOVERY_BACKOFF_CAP = 0.05

    def tearDown(self):
        journal_postgres._driver = self._real_driver
        (journal_postgres.RECOVERY_BOUND_SECONDS,
         journal_postgres.RECOVERY_BACKOFF_START,
         journal_postgres.RECOVERY_BACKOFF_CAP) = self._real_shape

    def test_an_operation_recovers_when_the_server_returns(self):
        journal = PostgresJournal("postgres://fake/journal")
        journal.append(event(1))
        assert journal.count() == 1
        # The sever: the server drops, and returns while the
        # recovery the next operation opens stands inside its
        # bound.
        self.server.up = False
        timer = threading.Timer(0.3, setattr, args=(self.server, "up", True))
        timer.start()
        try:
            result = journal.append(event(2))
        finally:
            timer.join()
        assert result.inserted
        assert journal.count() == 2
        assert journal.connection_state() == ("ok", None)
        journal.close()

    def test_the_bound_exhausted_latches_lost_and_refuses(self):
        journal_postgres.RECOVERY_BOUND_SECONDS = 0.4
        journal = PostgresJournal("postgres://fake/journal")
        journal.append(event(1))
        self.server.up = False
        with self.assertRaises(JournalConnectionLost):
            journal.append(event(2))
        assert journal.connection_fatal()
        assert journal.connection_state()[0] == "lost"
        # Every later operation refuses with the reason named,
        # at once — no second wait, and no silent hang.
        with self.assertRaises(JournalConnectionLost):
            journal.count()
        with self.assertRaises(JournalConnectionLost):
            journal.health()
        journal.close()

    def test_health_names_the_recovering_state(self):
        journal = PostgresJournal("postgres://fake/journal")
        journal.append(event(1))
        assert journal.health().store_state == "ok"
        self.server.up = False
        outcome: dict = {}

        def blocked_append():
            try:
                outcome["result"] = journal.append(event(2))
            except Exception as exc:  # the flip below lands first
                outcome["error"] = exc

        worker = threading.Thread(target=blocked_append)
        worker.start()
        try:
            deadline = time.time() + 5
            while journal.connection_state()[0] != "recovering":
                assert time.time() < deadline
                time.sleep(0.01)
            health = journal.health()
            assert health.store_state == "recovering"
            assert health.chain_ok is False
            assert "5s bound" in health.store_detail
            assert health.events == 1  # the last count the store answered
        finally:
            self.server.up = True
            worker.join(timeout=10)
        assert outcome["result"].inserted
        assert journal.health().store_state == "ok"
        journal.close()


if __name__ == "__main__":
    unittest.main()
