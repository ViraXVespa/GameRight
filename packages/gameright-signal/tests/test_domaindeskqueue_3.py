from __future__ import annotations
from domainconditionskit import *  # noqa: F401,F403
import unittest
from gameright.signal import domainschema
from gameright.signal.domainwrite import deskqueue
from domainconditionskit import DSN


def _scratch_dsn() -> str:
    from urllib.parse import urlsplit, urlunsplit

    parts = urlsplit(DSN)
    return urlunsplit(parts._replace(path="/gr_deskqueue_test3"))


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class DeskQueueFinishItemPostgresTests(unittest.TestCase):
    """GR #2331's specimens: the by-id finish — a
    standing row closes by its id on its outcome.
    Its two callers stand as the specimens: a
    session's finish naming its own item (the
    feeding driver's printed finish act carries
    the item's id, and the named row is the row
    that closes), and a desk's supersede close of
    a standing item whose charge was re-formed
    elsewhere — the re-formed item stands first,
    the superseded row closes naming the re-stand,
    and no ghost row stands beside its re-form.
    Against one scratch database, in the domain
    suites' form."""

    _scratch = "gr_deskqueue_test3"

    @classmethod
    def setUpClass(cls):
        import psycopg
        from psycopg import sql

        cls.dsn = _scratch_dsn()
        maint = psycopg.connect(DSN, autocommit=True)
        drop = sql.SQL("DROP DATABASE IF EXISTS {}")
        create = sql.SQL("CREATE DATABASE {}")
        maint.execute(drop.format(sql.Identifier(cls._scratch)))
        maint.execute(create.format(sql.Identifier(cls._scratch)))
        maint.close()

    @classmethod
    def tearDownClass(cls):
        import psycopg
        from psycopg import sql

        maint = psycopg.connect(DSN, autocommit=True)
        drop = sql.SQL("DROP DATABASE IF EXISTS {}")
        maint.execute(drop.format(sql.Identifier(cls._scratch)))
        maint.close()

    def setUp(self):
        import psycopg

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        self.addCleanup(self.db.close)

    def _stand_feed(self):
        first = deskqueue.stand_item(
            self.db, "Grok Build", "Work GR #2301.",
            ["GR #2301"])
        second = deskqueue.stand_item(
            self.db, "Grok Build", "Work course 1.",
            ["GR #2249"])
        third = deskqueue.stand_item(
            self.db, "Grok Build", "Work course 2.",
            ["GR #2028"])
        self.db.commit()
        return first, second, third

    def test_a_held_row_closes_by_id_on_its_outcome(self):
        first, second, third = self._stand_feed()
        deskqueue.hold_item(self.db, "Grok Build", first[0])
        self.db.commit()
        finished, head = deskqueue.finish_item(
            self.db, "Grok Build", first[0],
            "Superseded: re-stood with its mode in "
            "its text.")
        self.db.commit()
        # The named row closes whole: its place,
        # its charge, its refs preserved, its
        # outcome standing as the close's word.
        self.assertEqual(finished[0], first[0])
        self.assertEqual(finished[5], "finished")
        self.assertEqual(finished[2], first[2])
        self.assertEqual(finished[3], first[3])
        self.assertIsNotNone(finished[8])
        self.assertEqual(
            finished[9],
            "Superseded: re-stood with its mode in "
            "its text.")
        # The advance reads back in the same act:
        # the head is the next queued row.
        self.assertEqual(head[0], second[0])
        self.db.rollback()

    def test_a_queued_row_closes_by_id(self):
        first, second, third = self._stand_feed()
        finished, head = deskqueue.finish_item(
            self.db, "Grok Build", second[0],
            "Withdrawn by the desk.")
        self.db.commit()
        self.assertEqual(finished[0], second[0])
        self.assertEqual(finished[5], "finished")
        # The take lands on the row that stands
        # ahead of the closed one, in order.
        taken = deskqueue.take_next(self.db, "Grok Build")
        self.db.commit()
        self.assertEqual(taken[0], first[0])
        self.db.rollback()

    def test_the_named_taken_row_is_the_row_that_closes(self):
        first, second, third = self._stand_feed()
        taken = deskqueue.take_next(self.db, "Grok Build")
        self.db.commit()
        self.assertEqual(taken[0], first[0])
        # The driver's printed form: the finish
        # names the item's own id. The named row
        # closes — and the desk's current work
        # no longer re-reads as it.
        finished, head = deskqueue.finish_item(
            self.db, "Grok Build", first[0],
            "Landed whole.")
        self.db.commit()
        self.assertEqual(finished[0], first[0])
        self.assertEqual(finished[5], "finished")
        self.assertIsNotNone(finished[7])
        self.assertEqual(head[0], second[0])
        taken = deskqueue.take_next(self.db, "Grok Build")
        self.db.commit()
        self.assertEqual(taken[0], second[0])
        self.db.rollback()

    def test_the_supersede_sequence_leaves_no_ghost(self):
        first, second, third = self._stand_feed()
        deskqueue.hold_item(self.db, "Grok Build", first[0])
        self.db.commit()
        # The re-formed item stands first, held,
        # with its mode in its text.
        reformed = deskqueue.stand_item(
            self.db, "Grok Build",
            "Work GR #2301, in the pool form: "
            "orchestrator mode, parallel takes, "
            "per-item returns.",
            ["GR #2301"], held=True)
        self.db.commit()
        self.assertEqual(reformed[5], "held")
        # The superseded row closes by id, its
        # outcome naming the re-stand.
        finished, head = deskqueue.finish_item(
            self.db, "Grok Build", first[0],
            f"Superseded by #{reformed[0]}, re-stood "
            "with its mode in its text (GR #2331).")
        self.db.commit()
        self.assertEqual(finished[0], first[0])
        rows = deskqueue.standings(self.db, "Grok Build")
        by_id = {row[0]: row for row in rows}
        self.assertEqual(by_id[first[0]][5], "finished")
        self.assertEqual(by_id[reformed[0]][5], "held")
        self.assertIn("pool form", by_id[reformed[0]][3])
        # No take lands on either: the finished
        # row stands closed and the re-form
        # stands held at its place.
        taken = deskqueue.take_next(self.db, "Grok Build")
        self.db.commit()
        self.assertEqual(taken[0], second[0])
        self.db.rollback()

    def test_the_by_id_finish_refuses_what_does_not_stand(self):
        first, second, third = self._stand_feed()
        # Another desk's row is not this act's.
        finished, head = deskqueue.finish_item(
            self.db, "Refactorer", first[0],
            "Not this desk's to close.")
        self.assertIsNone(finished)
        self.db.rollback()
        # An absent row refuses.
        finished, head = deskqueue.finish_item(
            self.db, "Grok Build", 999999,
            "No such row.")
        self.assertIsNone(finished)
        self.db.rollback()
        # A finished row stands closed on its
        # outcome; the by-id finish does not
        # close it twice.
        deskqueue.finish_item(
            self.db, "Grok Build", first[0],
            "Landed whole.")
        self.db.commit()
        finished, head = deskqueue.finish_item(
            self.db, "Grok Build", first[0],
            "Closed again.")
        self.assertIsNone(finished)
        self.db.rollback()
        rows = deskqueue.standings(self.db, "Grok Build")
        by_id = {row[0]: row for row in rows}
        self.assertEqual(by_id[first[0]][9], "Landed whole.")
        self.db.rollback()
