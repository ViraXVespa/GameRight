from __future__ import annotations
from domainconditionskit import *  # noqa: F401,F403
import unittest
from gameright.signal import domainschema
from gameright.signal.domainwrite import deskqueue
from domainconditionskit import DSN


def _scratch_dsn() -> str:
    from urllib.parse import urlsplit, urlunsplit

    parts = urlsplit(DSN)
    return urlunsplit(parts._replace(path="/gr_deskqueue_test1"))


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class DeskPullQueuePostgresTests(unittest.TestCase):
    """GR #2304's specimens: a desk's pull-queue —
    the feed's items standing as desk_queue rows in
    the triaged order, the take idempotent on the
    desk's current work, the finish advancing the
    queue, held items untakeable until released.
    Against one scratch database, in the domain
    suites' form."""

    _scratch = "gr_deskqueue_test1"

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
        held = deskqueue.stand_item(
            self.db, "Grok Build", "Work DD #1062.",
            ["DD #1062"], held=True)
        self.db.commit()
        return first, second, held

    def test_items_stand_in_triaged_order_per_desk(self):
        first, second, held = self._stand_feed()
        deskqueue.stand_item(
            self.db, "Refactorer", "The harvest opens.",
            ["GR #2271"])
        self.db.commit()
        rows = deskqueue.standings(self.db, "Grok Build")
        self.assertEqual(
            [row[0] for row in rows],
            [first[0], second[0], held[0]])
        self.assertEqual(
            [row[5] for row in rows],
            ["queued", "queued", "held"])
        self.assertEqual(
            len(deskqueue.standings(self.db, "Refactorer")),
            1)
        self.assertEqual(
            deskqueue.standings(self.db, "GameRight"), [])

    def test_the_take_is_the_head_and_rereads_itself(self):
        first, second, held = self._stand_feed()
        taken = deskqueue.take_next(self.db, "Grok Build")
        self.db.commit()
        self.assertEqual(taken[0], first[0])
        self.assertEqual(taken[5], "taken")
        self.assertIsNotNone(taken[7])
        # A second take re-reads the desk's current
        # work — it does not advance past the item
        # the desk holds.
        again = deskqueue.take_next(self.db, "Grok Build")
        self.assertEqual(again[0], first[0])
        self.db.rollback()

    def test_a_finish_advances_the_queue(self):
        first, second, held = self._stand_feed()
        deskqueue.take_next(self.db, "Grok Build")
        finished, head = deskqueue.finish_taken(
            self.db, "Grok Build", "Landed whole.")
        self.db.commit()
        self.assertEqual(finished[0], first[0])
        self.assertEqual(finished[5], "finished")
        self.assertEqual(finished[9], "Landed whole.")
        self.assertIsNotNone(finished[8])
        self.assertEqual(head[0], second[0])
        # The held item is not the head the take
        # reaches: the queue drains before it.
        deskqueue.take_next(self.db, "Grok Build")
        finished, head = deskqueue.finish_taken(
            self.db, "Grok Build", "Landed whole.")
        self.db.commit()
        self.assertEqual(finished[0], second[0])
        self.assertIsNone(head)
        self.assertIsNone(
            deskqueue.take_next(self.db, "Grok Build"))
        self.db.rollback()

    def test_a_held_item_takes_only_after_release(self):
        first, second, held = self._stand_feed()
        self.assertIsNone(
            deskqueue.release_item(
                self.db, "Refactorer", held[0]))
        self.db.rollback()
        released = deskqueue.release_item(
            self.db, "Grok Build", held[0])
        self.db.commit()
        self.assertEqual(released[5], "queued")
        # Releasing what does not stand held refuses.
        self.assertIsNone(
            deskqueue.release_item(
                self.db, "Grok Build", held[0]))
        self.db.rollback()

    def test_a_finish_without_a_take_stands_refused(self):
        first, second, held = self._stand_feed()
        finished, head = deskqueue.finish_taken(
            self.db, "Grok Build", "Nothing taken.")
        self.assertIsNone(finished)
        self.assertEqual(head[0], first[0])
        self.db.rollback()

    def test_an_uncommitted_stand_stands_nowhere(self):
        deskqueue.stand_item(
            self.db, "Grok Build", "Rolled back.", {})
        self.db.rollback()
        self.assertEqual(
            deskqueue.standings(self.db, "Grok Build"),
            [])

    def test_a_stand_wakes_the_domain_channel(self):
        # The queue's wake (the delivery trigger's
        # form): a stand fires the domain channel
        # notice naming the table and the desk, so
        # the feeding driver is woken by the write,
        # never by a poll. A state change (the
        # release) fires it again.
        import json

        self.db.execute("LISTEN gameright_domain")
        self.db.commit()
        held = deskqueue.stand_item(
            self.db, "Grok Build", "Work DD #1062.",
            ["DD #1062"], held=True)
        self.db.commit()
        notes = list(self.db.notifies(timeout=5))
        payloads = [
            json.loads(note.payload) for note in notes
            if note.channel == "gameright_domain"]
        self.assertIn(
            {"id": held[0], "key": "Grok Build",
             "table": "desk_queue"}, payloads)
        deskqueue.release_item(self.db, "Grok Build", held[0])
        self.db.commit()
        notes = list(self.db.notifies(timeout=5))
        payloads = [
            json.loads(note.payload) for note in notes
            if note.channel == "gameright_domain"]
        self.assertIn(
            {"id": held[0], "key": "Grok Build",
             "table": "desk_queue"}, payloads)
        self.db.rollback()
