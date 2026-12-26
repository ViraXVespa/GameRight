from __future__ import annotations
from typedstorekit import *  # noqa: F401,F403
import os
import time
import unittest
from gameright.signal.typedstore import StoreBoard, TypedStore, TypedStoreOpenLockTimeout  # noqa: E402
from typedstorekit import DSN_ENV, R, T0, record


class TypedStorePostgresTests(unittest.TestCase):
    """The typed store over a real Postgres server (GR #1687):
    the transaction discipline only that backend can prove —
    a read leaving no backend idle in transaction, and the
    open's bounded window against a wedged reader. The class
    stands only where ``GAMERIGHT_TEST_POSTGRES_DSN`` names a
    reachable server the run may create a scratch database
    on; elsewhere it skips with the reason named, in the
    journal tests' standing form."""

    @classmethod
    def setUpClass(cls):
        dsn = os.environ.get(DSN_ENV)
        if not dsn:
            raise unittest.SkipTest(
                f"{DSN_ENV} is not set — no Postgres server stands for this proof"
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
        import uuid

        cls._scratch = f"gr_typed_test_{uuid.uuid4().hex[:12]}"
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
        self._stores: list[TypedStore] = []

    def tearDown(self):
        for store in self._stores:
            store.close()

    def _fresh(self) -> TypedStore:
        import psycopg

        conn = psycopg.connect(self.dsn, autocommit=True)
        for table in (
            "typed_issue_labels", "typed_claims", "typed_issues",
            "typed_deliveries", "typed_evaluations", "typed_desks",
            "typed_components",
        ):
            conn.execute(f"DROP TABLE IF EXISTS {table} CASCADE")
        conn.close()
        store = TypedStore(self.dsn)
        self._stores.append(store)
        return store

    def _wedged_reader(self, table: str):
        """A reader transaction standing open on a typed
        table (GR #1687's specimen): a connection that read
        the table and never closed its transaction."""
        import psycopg

        conn = psycopg.connect(self.dsn)
        conn.execute(f"SELECT * FROM {table} LIMIT 1").fetchall()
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

    def test_reads_leave_no_open_transaction(self):
        """The reader half (GR #1687): the store's reads
        close their transactions, so a store that has only
        read stands idle holding nothing — no backend of
        this database rests idle in transaction."""
        store = self._fresh()
        store.table_issue_row(record(7, body="the standing body"))
        store.record_evaluation("census", at=T0, outcome="ok")
        store.issue_records(R)
        store.issue_record(R, 7)
        store.standing_claims()
        store.holders(R, 7)
        store.issues_table_empty(R)
        store.desk_chat("GameRight")
        store.desks()
        store.undelivered()
        store.last_evaluation("census")
        store.unreadable_rows("census")
        store.components()
        store.drawn_set()
        self.assertEqual(self._idle_in_transaction(), 0)

    def test_open_completes_while_a_reader_stands_wedged(self):
        """The specimen reversed (GR #1687): with a reader
        transaction standing open on typed_issues, a fresh
        open on a standing database requests no lock the
        reader blocks — it completes inside the stated
        bound, answers, and writes continue through it."""
        store = self._fresh()
        store.table_issue_row(record(7, body="the standing body"))
        store.close()
        self._stores.remove(store)
        wedge = self._wedged_reader("typed_issues")
        try:
            self.assertGreaterEqual(self._idle_in_transaction(), 1)
            started = time.monotonic()
            second = TypedStore(self.dsn)
            self._stores.append(second)
            elapsed = time.monotonic() - started
            self.assertLess(elapsed, 20.0,
                            f"open took {elapsed:.1f}s behind a wedged reader")
            got = second.issue_record(R, 7)
            self.assertIsNotNone(got)
            self.assertEqual(got.body, "the standing body")
            second.record_evaluation("census", at=T0, outcome="ok")
            self.assertEqual(second.last_evaluation("census")["outcome"], "ok")
        finally:
            wedge.close()

    def test_open_refuses_named_inside_its_bound_when_migration_blocked(self):
        """The open's window against the wedge (GR #1687):
        with the body column dropped — a pre-body database's
        standing — an open whose ALTER meets the wedged
        reader refuses with TypedStoreOpenLockTimeout inside
        its stated bound, never a hang; and once the wedge
        closes, the retried open stands the form."""
        store = self._fresh()
        store.table_issue_row(record(7, body="the standing body"))
        store.close()
        self._stores.remove(store)
        import psycopg

        maint = psycopg.connect(self.dsn, autocommit=True)
        maint.execute("ALTER TABLE typed_issues DROP COLUMN body")
        maint.close()
        wedge = self._wedged_reader("typed_issues")
        try:
            started = time.monotonic()
            with self.assertRaises(TypedStoreOpenLockTimeout):
                TypedStore(self.dsn)
            elapsed = time.monotonic() - started
            self.assertGreaterEqual(
                elapsed, 25.0,
                f"refusal came at {elapsed:.1f}s — not the bounded waits")
            self.assertLess(
                elapsed, 150.0,
                f"refusal took {elapsed:.1f}s — past the stated bound")
        finally:
            wedge.close()
        retried = TypedStore(self.dsn)
        self._stores.append(retried)
        self.assertIsNotNone(retried.issue_record(R, 7))
        # The column the open stood carries a body again.
        retried.table_issue_row(record(7, body="the standing body"))
        got = retried.issue_record(R, 7)
        self.assertIsNotNone(got)
        self.assertEqual(got.body, "the standing body")


if __name__ == "__main__":
    unittest.main()
