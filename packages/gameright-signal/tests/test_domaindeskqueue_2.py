from __future__ import annotations
from domainconditionskit import *  # noqa: F401,F403
import unittest
from gameright.signal import domainschema
from gameright.signal.domainwrite import deskqueue
from domainconditionskit import DSN


def _scratch_dsn() -> str:
    from urllib.parse import urlsplit, urlunsplit

    parts = urlsplit(DSN)
    return urlunsplit(parts._replace(path="/gr_deskqueue_test2"))


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class DeskQueueHoldPostgresTests(unittest.TestCase):
    """GR #2326's specimens: the hold act — a queued
    or taken item stands held at its place, the
    take passes it by, release stands it queued
    again and the take lands. The specimen the card
    answers: the Author's stand-down pausing items
    in a live queue, where the machinery's only
    forms were finish-and-restand by an operator's
    hand. Against one scratch database, in the
    domain suites' form."""

    _scratch = "gr_deskqueue_test2"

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

    def test_a_held_head_is_passed_by_and_taken_after_release(self):
        first, second, third = self._stand_feed()
        held = deskqueue.hold_item(
            self.db, "Grok Build", first[0])
        self.db.commit()
        # The hold preserves the item whole: its
        # place, its charge, its refs — only the
        # standing changes.
        self.assertEqual(held[5], "held")
        self.assertEqual(held[2], first[2])
        self.assertEqual(held[3], first[3])
        self.assertEqual(held[4], first[4])
        self.assertIsNone(held[7])
        # The take passes the held head by and
        # lands on the next queued item.
        taken = deskqueue.take_next(self.db, "Grok Build")
        self.db.commit()
        self.assertEqual(taken[0], second[0])
        deskqueue.finish_taken(
            self.db, "Grok Build", "Landed whole.")
        self.db.commit()
        # The take works the rest of the queue
        # around the held item, and with the queue
        # drained past it no take lands on it: the
        # held item holds its place without
        # holding the queue.
        taken = deskqueue.take_next(self.db, "Grok Build")
        self.db.commit()
        self.assertEqual(taken[0], third[0])
        deskqueue.finish_taken(
            self.db, "Grok Build", "Landed whole.")
        self.db.commit()
        self.assertIsNone(
            deskqueue.take_next(self.db, "Grok Build"))
        self.db.rollback()
        # Release stands it queued at its place,
        # and the take lands on it.
        released = deskqueue.release_item(
            self.db, "Grok Build", first[0])
        self.db.commit()
        self.assertEqual(released[5], "queued")
        self.assertEqual(released[2], first[2])
        taken = deskqueue.take_next(self.db, "Grok Build")
        self.db.commit()
        self.assertEqual(taken[0], first[0])
        self.assertEqual(taken[5], "taken")
        self.assertIsNotNone(taken[7])
        self.db.rollback()

    def test_holding_a_taken_item_untakes_it_and_advances(self):
        first, second, third = self._stand_feed()
        taken = deskqueue.take_next(self.db, "Grok Build")
        self.db.commit()
        self.assertEqual(taken[0], first[0])
        self.assertIsNotNone(taken[7])
        held = deskqueue.hold_item(
            self.db, "Grok Build", first[0])
        self.db.commit()
        # The hold un-takes: the stamp was the
        # take's, and the take is what the hold
        # undoes — the row stands held at its
        # place, carrying no taken stamp, as the
        # table's lifecycle form requires.
        self.assertEqual(held[5], "held")
        self.assertEqual(held[2], first[2])
        self.assertIsNone(held[7])
        # The desk's current work no longer
        # re-reads as the held item: the take
        # advances to the next queued item.
        taken = deskqueue.take_next(self.db, "Grok Build")
        self.db.commit()
        self.assertEqual(taken[0], second[0])
        self.db.rollback()

    def test_the_hold_refuses_what_does_not_stand_queued_or_taken(self):
        first, second, third = self._stand_feed()
        # Another desk's row is not this act's.
        self.assertIsNone(
            deskqueue.hold_item(
                self.db, "Refactorer", first[0]))
        self.db.rollback()
        # An absent row refuses.
        self.assertIsNone(
            deskqueue.hold_item(
                self.db, "Grok Build", 999999))
        self.db.rollback()
        # A held row already stands held.
        deskqueue.hold_item(self.db, "Grok Build", first[0])
        self.db.commit()
        self.assertIsNone(
            deskqueue.hold_item(
                self.db, "Grok Build", first[0]))
        self.db.rollback()
        # A finished row stands closed on its
        # outcome; the hold does not reopen it.
        deskqueue.release_item(self.db, "Grok Build", first[0])
        deskqueue.take_next(self.db, "Grok Build")
        deskqueue.finish_taken(
            self.db, "Grok Build", "Landed whole.")
        self.db.commit()
        self.assertIsNone(
            deskqueue.hold_item(
                self.db, "Grok Build", first[0]))
        self.db.rollback()

    def test_a_hold_wakes_the_domain_channel(self):
        # The state change fires the queue's wake
        # (the table's trigger, the delivery form):
        # the feeding driver learns in the act that
        # the head it stood behind now stands held.
        import json

        first, second, third = self._stand_feed()
        self.db.execute("LISTEN gameright_domain")
        self.db.commit()
        deskqueue.hold_item(self.db, "Grok Build", first[0])
        self.db.commit()
        notes = list(self.db.notifies(timeout=5))
        payloads = [
            json.loads(note.payload) for note in notes
            if note.channel == "gameright_domain"]
        self.assertIn(
            {"id": first[0], "key": "Grok Build",
             "table": "desk_queue"}, payloads)
        self.db.rollback()
