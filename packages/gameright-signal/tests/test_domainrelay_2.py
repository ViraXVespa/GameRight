from __future__ import annotations
from domainrelaykit import *  # noqa: F401,F403
import os
import threading
import unittest
from gameright.signal import domainread, domainrelay, domainschema  # noqa: E402
from domainrelaykit import DESK, DSN_ENV, MAIN, OTHER_DESK, OTHER_SEAT, SEAT, SEAT2
from test_domainrelay_3 import DomainRelayPostgres_part2
from test_domainrelay_4 import DomainRelayPostgres_part3


class DomainRelayPostgresTests(unittest.TestCase, DomainRelayPostgres_part2, DomainRelayPostgres_part3):
    """The relay over a real Postgres server, in the
    domain suites' standing form: the class stands only
    where ``GAMERIGHT_TEST_POSTGRES_DSN`` names a
    reachable server the run may create a scratch
    database on; elsewhere it skips with the reason
    named."""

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

        cls._scratch = f"gr_relay_test_{uuid.uuid4().hex[:12]}"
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
        import psycopg

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        domainread.apply_read_layer(self.db)
        self.refresh_db = psycopg.connect(self.dsn, autocommit=True)
        self.writer = domainrelay.RelayWriter(self.db)
        self._fixtures()

    def tearDown(self):
        self.refresh_db.close()
        self.db.close()

    # -- standing fixtures -------------------------------

    def _worker(self, name, parent=None, kind="seat"):
        if parent is None:
            row = self.db.execute(
                "INSERT INTO workers (name, kind) VALUES (%s, %s) RETURNING id",
                (name, kind),
            ).fetchone()
        else:
            row = self.db.execute(
                "INSERT INTO workers (name, kind, parent_id)"
                " VALUES (%s, %s, %s) RETURNING id",
                (name, kind, parent),
            ).fetchone()
        self.db.commit()
        return int(row[0])

    def _fixtures(self):
        self.desk = self._worker(DESK, kind="desk")
        self.seat = self._worker(SEAT, parent=self.desk)
        self.seat2 = self._worker(SEAT2, parent=self.desk)
        self.other_desk = self._worker(OTHER_DESK, kind="desk")
        self.other_seat = self._worker(OTHER_SEAT, parent=self.other_desk)
        self.main = self._worker(MAIN, kind="desk")

    # -- helpers ------------------------------------------

    def _flag(self, worker_id):
        return self.db.execute(
            "SELECT direction_relay_id FROM workers WHERE id = %s",
            (worker_id,),
        ).fetchone()[0]

    def _standing(self):
        # The relay acts write the entry and the
        # worker's flag together; both stand in the
        # layer's views at the asking since Step 6e
        # (GR #2993) — the panels are their standing
        # views read live, so no refresh act stands
        # between the write and the read, and no
        # composed document carries them.
        return {
            "workers": domainread.read_panel(
                self.refresh_db, "workers"),
            "relay_entries": domainread.read_panel(
                self.refresh_db, "relay_entries"),
        }

    def _waiter(self, entry_id, asker=SEAT, timeout=30.0):
        """A waiter on its own two connections, as the
        ask call stands: a listening connection and an
        acting one, neither the desk's."""
        import psycopg

        box = {}

        def run():
            listen_db = psycopg.connect(self.dsn)
            act_db = psycopg.connect(self.dsn)
            try:
                box["entry"] = domainrelay.wait_for_answer(
                    listen_db, act_db, entry_id, asker, timeout=timeout)
            except Exception as exc:  # the box is the record
                box["error"] = exc
            finally:
                listen_db.close()
                act_db.close()

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread, box

    # -- the ask parks -------------------------------------

    def test_ask_parks_and_stands_in_the_standing_views(self):
        entry = self.writer.ask(SEAT, DESK, "the door names no job I hold")
        self.assertTrue(entry.open)
        self.assertEqual(entry.from_worker_name, SEAT)
        self.assertEqual(entry.target_worker_name, DESK)
        self.assertEqual(self._flag(self.seat), entry.id)
        state = self._standing()
        worker = next(w for w in state["workers"] if w["name"] == SEAT)
        self.assertTrue(worker["direction_requested"])
        self.assertEqual(worker["direction_relay_id"], entry.id)
        parked = next(
            e for e in state["relay_entries"] if e["id"] == entry.id)
        self.assertTrue(parked["open"])
        self.assertEqual(parked["message"], "the door names no job I hold")
        census = domainread.read_census(self.refresh_db)
        self.assertEqual(census["relay"], {"total": 1, "open": 1, "parked": 1})

    def test_ask_is_idempotent_by_flag_and_by_id(self):
        first = self.writer.ask(SEAT, DESK, "what does this error mean")
        again = self.writer.ask(SEAT, DESK, "what does this error mean")
        self.assertEqual(again.id, first.id)
        by_id = self.writer.ask(
            SEAT, DESK, "", relay_id=first.id)
        self.assertEqual(by_id.id, first.id)
        count = self.db.execute(
            "SELECT count(*) FROM relay_entries").fetchone()[0]
        self.assertEqual(count, 1)

    def test_reattach_to_another_workers_entry_refuses(self):
        entry = self.writer.ask(SEAT, DESK, "mine")
        with self.assertRaises(domainrelay.RelayRefusal):
            self.writer.ask(SEAT2, DESK, "", relay_id=entry.id)

    def test_resume_refuses_over_an_unanswered_entry(self):
        self.writer.ask(SEAT, DESK, "still waiting")
        with self.assertRaises(domainrelay.RelayRefusal):
            self.writer.resume(SEAT)
        self.assertIsNotNone(self._flag(self.seat))

    # -- the answer wakes ----------------------------------

    def test_answer_wakes_the_waiter_and_clears_its_flag(self):
        entry = self.writer.ask(SEAT, DESK, "which tree do I take")
        thread, box = self._waiter(entry.id)
        answered = self.writer.answer(
            entry.id, DESK, "the prepped one under your name")
        thread.join(timeout=35)
        self.assertFalse(thread.is_alive())
        self.assertNotIn("error", box)
        woken = box["entry"]
        self.assertEqual(woken.id, answered.id)
        self.assertEqual(woken.answer, "the prepped one under your name")
        self.assertEqual(woken.answered_by_name, DESK)
        self.assertIsNone(self._flag(self.seat))
        state = self._standing()
        worker = next(w for w in state["workers"] if w["name"] == SEAT)
        self.assertFalse(worker["direction_requested"])

    def test_close_by_hand_is_read_as_the_answer(self):
        entry = self.writer.ask(SEAT, DESK, "may I land this as it stands")
        thread, box = self._waiter(entry.id)
        self.writer.close(entry.id, DESK, "closed by the desk: land it")
        thread.join(timeout=35)
        self.assertFalse(thread.is_alive())
        self.assertEqual(box["entry"].answer, "closed by the desk: land it")
        self.assertIsNone(self._flag(self.seat))

    def test_second_answer_refuses(self):
        entry = self.writer.ask(SEAT, DESK, "once only")
        self.writer.answer(entry.id, DESK, "the answer")
        with self.assertRaises(domainrelay.RelayRefusal):
            self.writer.answer(entry.id, DESK, "a second answer")

    # -- the authority --------------------------------------


    # -- the rehearsed cases ---------------------------------


    # -- the desk's notice ------------------------------------


    # -- adoption on a standing database -----------------------


    # -- the two calls through the real CLI surface ------------
