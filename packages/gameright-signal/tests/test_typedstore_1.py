from __future__ import annotations
from typedstorekit import *  # noqa: F401,F403
import os
import unittest
from pathlib import Path
from gameright.signal.sources import CommentRecord, IssueRecord  # noqa: E402
from gameright.signal.typedstore import StoreBoard, TypedStore, TypedStoreOpenLockTimeout  # noqa: E402
from typedstorekit import DSN_ENV, R, T0, record, worker_event


class TypedStoreTests(unittest.TestCase):
    """The typed store's specimens, over its one standing
    form (GR #2037): PostgreSQL, on a scratch database the
    suite's DSN gate names. The class stands only where
    ``GAMERIGHT_TEST_POSTGRES_DSN`` names a reachable
    server the run may create a scratch database on;
    elsewhere it skips with the reason named, in the
    suite's standing gated form. (The SQLite-form
    specimens archived with that form; the holders
    specimen's journal now stands as the derivation's own
    projection over the same database, the form the
    domain layer's append path carries.)"""

    @classmethod
    def setUpClass(cls):
        dsn = os.environ.get(DSN_ENV)
        if not dsn:
            raise unittest.SkipTest(
                f"{DSN_ENV} is not set — no Postgres server "
                "stands for this proof")
        try:
            import psycopg
            from psycopg import conninfo
        except ImportError:
            raise unittest.SkipTest(
                "psycopg is not installed — the postgres "
                "extra is the cure")
        try:
            maint = psycopg.connect(dsn, connect_timeout=5,
                                    autocommit=True)
        except Exception as exc:
            raise unittest.SkipTest(
                f"the named Postgres server does not answer: {exc}")
        import uuid

        cls._scratch = f"gr_typed1_test_{uuid.uuid4().hex[:12]}"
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

    def setUp(self):
        import psycopg

        conn = psycopg.connect(self.dsn, autocommit=True)
        conn.execute("DROP SCHEMA public CASCADE")
        conn.execute("CREATE SCHEMA public")
        conn.close()
        self.store = TypedStore(self.dsn)

    def tearDown(self):
        self.store.close()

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
            "SELECT label FROM typed_issue_labels WHERE repo = %s AND number = %s",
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
        # The claim stands when the triggering event lands
        # — a worker's start on the issue, projected by the
        # derivation into standing_claims in this store's
        # own database (the domain layer's append path
        # carries the projection; here it is driven
        # directly, over the same database) — and the
        # store's holders answer reads the derivation's
        # rows, in this store's full-name repo form.
        import psycopg

        from gameright.signal import standing

        self.store.table_issue_row(record(9))
        db = psycopg.connect(self.dsn)
        try:
            standing.ensure(db, postgres=True)
            db.commit()
            standing.project(
                db, worker_event("worker.started", T0, 9, "seat-one"),
                1, postgres=True)
            db.commit()
            self.assertEqual(self.store.holders(R, 9), ["seat-one"])
            self.assertEqual(
                self.store.standing_claims(), [(R, 9, "seat-one")])
            # The board reads the standing claim as the
            # claimed label — the comparison's grammar,
            # answered by the derivation.
            board = StoreBoard(self.store)
            self.assertIn("claimed", board.issue(R, 9).labels)
            standing.project(
                db, worker_event("worker.finished", T0 + 10, 9, "seat-one"),
                2, postgres=True)
            db.commit()
            self.assertEqual(self.store.holders(R, 9), [])
        finally:
            db.close()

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
