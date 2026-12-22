"""The typed store (GR #1565): the chain's facts in typed
tables — issues, deliveries, evaluations, and the desk
and component registries — answered by query, in the
journal's own database.

The specimens: a board record tables whole and reads back
in the sources' own shape; claim standing is NOT among
the tables (GR #1729) — it is the journal's derivation,
and the store's holders answer reads that derivation in
the same database, so a board record's claim comments
table nothing and a worker's start on the issue is what
stands the claim; a delivery is a row whose delivered
mark is the acknowledgement; an evaluation's outcome
stands in the store, refused and failed included; the
drawn set derives from the registry, never from an
enumeration taken by hand.
"""

from __future__ import annotations

import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.envelope import make_event  # noqa: E402
from gameright.signal.journal import SqliteJournal  # noqa: E402
from gameright.signal.sources import CommentRecord, IssueRecord  # noqa: E402
from gameright.signal.typedstore import StoreBoard, TypedStore, TypedStoreOpenLockTimeout  # noqa: E402

DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"

R = "ViraXVespa/GameRight"
T0 = 1_000_000.0


def worker_event(kind: str, at: float, number: int, worker: str):
    return make_event(
        kind, occurred_at=at, observed_at=at, provenance="reported",
        source_key=f"test:{kind}:{number}:{worker}:{at}",
        ingress="test", repo="GameRight", worker=worker,
        sub_contact="GameRight",
        refs={"issue_ref": f"GameRight#{number}"},
        summary=f"GameRight#{number} {kind}",
    )


def record(number: int, **kw) -> dict:
    base = IssueRecord(repo=R, number=number, title=f"issue {number}",
                       state="open", **kw)
    return base.record_dict()


class TypedStoreTests(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.store = TypedStore(Path(self._tmpdir.name) / "journal.db")

    def tearDown(self):
        self.store.close()
        self._tmpdir.cleanup()

    def test_issue_row_reads_back_in_record_shape(self):
        self.store.table_issue_row(record(
            7, labels=("priority:high",), body="the standing body"))
        got = self.store.issue_record(R, 7)
        self.assertIsNotNone(got)
        self.assertEqual(got.title, "issue 7")
        self.assertEqual(got.state, "open")
        self.assertEqual(got.body, "the standing body")
        self.assertIn("priority:high", got.labels)
        label_rows = self.store._db.execute(
            "SELECT label FROM typed_issue_labels WHERE repo = ? AND number = ?",
            (R, 7),
        ).fetchall()
        self.assertEqual([row[0] for row in label_rows], ["priority:high"])

    def test_board_text_tables_no_claim(self):
        # GR #1729: a board record's claim comments are not
        # folded into any table — claim standing is the
        # journal's derivation, and the boundary tables the
        # issue row alone.
        rec = record(9, comments=(
            CommentRecord(id="c1", author="ViraXVespa",
                          body="/claim\nAgent: seat-one\nRow: none — door:signal\nDate: 2026-12-20",
                          created_at=T0, updated_at=T0),
        ))
        self.store.table_issue_row(rec)
        self.assertEqual(self.store.holders(R, 9), [])
        self.assertEqual(self.store.standing_claims(), [])

    def test_holders_answer_from_the_journal_derivation(self):
        # The claim stands when the journal's triggering
        # event lands — a worker's start on the issue,
        # appended to the journal this store shares its
        # database with — and the store's holders answer
        # reads the derivation's rows, in this store's
        # full-name repo form.
        self.store.table_issue_row(record(9))
        journal = SqliteJournal(Path(self._tmpdir.name) / "journal.db")
        try:
            journal.append(worker_event("worker.started", T0, 9, "seat-one"))
            self.assertEqual(self.store.holders(R, 9), ["seat-one"])
            self.assertEqual(
                self.store.standing_claims(), [(R, 9, "seat-one")])
            # The board reads the standing claim as the
            # claimed label — the comparison's grammar,
            # answered by the derivation.
            board = StoreBoard(self.store)
            self.assertIn("claimed", board.issue(R, 9).labels)
            journal.append(
                worker_event("worker.finished", T0 + 10, 9, "seat-one"))
            self.assertEqual(self.store.holders(R, 9), [])
        finally:
            journal.close()

    def test_delivery_is_a_row_and_the_mark_is_the_ack(self):
        self.store.register_desk("GameRight", "chat-123")
        first = self.store.add_delivery(
            desk="GameRight", kind="staffing.wake", summary="a wake",
            refs={"feed": "job-failed"}, at=T0)
        second = self.store.add_delivery(
            desk="GameRight", kind="staffing.understaffed", summary="a gap",
            refs={}, at=T0 + 1)
        rows = self.store.undelivered("GameRight")
        self.assertEqual([r["id"] for r in rows], [first, second])
        self.assertEqual(rows[0]["chat_id"], "chat-123")
        self.assertEqual(self.store.mark_delivered([first], T0 + 2), 1)
        self.assertEqual([r["id"] for r in self.store.undelivered("GameRight")],
                         [second])
        # A second ack of the same row marks nothing — the
        # mark is the state, read back, not a counter.
        self.assertEqual(self.store.mark_delivered([first], T0 + 3), 0)

    def test_evaluations_stand_including_refusals(self):
        self.assertIsNone(self.store.last_evaluation("staffing"))
        self.store.record_evaluation(
            "staffing", at=T0, outcome="refused",
            detail="2 dead letters", dead_letters=2)
        last = self.store.last_evaluation("staffing")
        self.assertEqual(last["outcome"], "refused")
        self.assertEqual(last["dead_letters"], 2)
        self.assertEqual(self.store.unreadable_rows("staffing"), 2)
        self.store.record_evaluation("staffing", at=T0 + 5, outcome="ok")
        self.assertEqual(self.store.last_evaluation("staffing")["outcome"], "ok")

    def test_drawn_set_derives_from_the_registry(self):
        self.store.seed_components()
        self.store.register_desk("GameRight", "chat-123")
        drawn = self.store.drawn_set()
        names = {c["name"] for c in drawn["components"]}
        # GR #1560's carried inventory: the deployment
        # updater and the publish door stand in the set, and
        # the staffing derivation stands in its re-derived
        # form.
        self.assertIn("deployment-updater", names)
        self.assertIn("publish-door", names)
        self.assertIn("staffing-evaluation", names)
        self.assertIn("wake-delivery", names)
        self.assertEqual(drawn["desks"],
                         [{"desk": "GameRight", "chat_id": "chat-123"}])

    def test_store_board_states_only_what_the_store_carries(self):
        board = StoreBoard(self.store)
        self.assertEqual(board.issues(R), [])
        self.assertEqual(board.prs(R), [])
        self.assertIsNone(board.pr(R, 1))
        self.assertTrue(self.store.issues_table_empty(R))
        self.store.table_issue_row(record(3))
        self.assertFalse(self.store.issues_table_empty(R))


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
