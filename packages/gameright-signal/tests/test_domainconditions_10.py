from __future__ import annotations
from domainconditionskit import *  # noqa: F401,F403
import unittest
from gameright.signal import domainconsume, domainread, domainschema
from gameright.signal.domainwrite import deskqueue
from domainconditionskit import DSN


def _scratch10_dsn() -> str:
    from urllib.parse import urlsplit, urlunsplit

    parts = urlsplit(DSN)
    return urlunsplit(parts._replace(path="/gr_conditions_test10"))


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class StrandedTakePostgresTests(unittest.TestCase):
    """GR #2326's specimens: a desk_queue take
    standing past the hour with no finish stands
    pictured as stranded-take in standing_conditions
    — the silence family's terms on the queue's own
    table (a take standing past its bound, never a
    session ended; no store the layer reads states
    one). Pictured only: the pass neither fires nor
    escalates it — its consumer is the desk by
    reading, its cure the desk's own acts, the
    finish or the hold. Against one scratch
    database, in the domain suites' form."""

    _scratch = "gr_conditions_test10"

    @classmethod
    def setUpClass(cls):
        import psycopg
        from psycopg import sql

        cls.dsn = _scratch10_dsn()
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
        domainread.apply_read_layer(self.db)
        self.db.commit()
        listener = psycopg.connect(self.dsn)
        self.reconciler = domainconsume.DomainReconciler(
            listener, self.db)
        self.addCleanup(listener.close)
        self.addCleanup(self.db.close)

    def _take(self, desk, item, aged=None):
        row = deskqueue.stand_item(self.db, desk, item, {})
        taken = deskqueue.take_next(self.db, desk)
        assert taken is not None and taken[0] == row[0]
        if aged is not None:
            self.db.execute(
                "UPDATE desk_queue SET taken_at ="
                " clock_timestamp() - %s::interval"
                " WHERE id = %s",
                (aged, row[0]),
            )
        self.db.commit()
        return row

    def _pictured(self, desk):
        return self.db.execute(
            "SELECT row_id, ground, since"
            " FROM standing_conditions"
            " WHERE condition = 'stranded-take'"
            " AND key = %s",
            (desk,),
        ).fetchall()

    def _pass(self):
        return self.reconciler._act([], [])

    def test_a_take_past_the_hour_stands_pictured(self):
        row = self._take(
            "Grok Build", "Work course 1.", aged="3 hours")
        pictured = self._pictured("Grok Build")
        self.assertEqual(len(pictured), 1)
        self.assertEqual(pictured[0][0], row[0])
        self.assertIn("Work course 1.", pictured[0][1])
        self.assertIn("stands taken", pictured[0][1])
        self.assertIn("not a session ended", pictured[0][1])
        self.assertIsNotNone(pictured[0][2])

    def test_a_take_inside_the_hour_is_silence(self):
        self._take(
            "Grok Build", "Work course 2.",
            aged="30 minutes")
        self.assertEqual(self._pictured("Grok Build"), [])

    def test_the_other_standings_are_silence(self):
        # A finished take stands closed on its
        # outcome, however long the take ran.
        self._take(
            "Grok Build", "Work GR #2301.", aged="3 hours")
        deskqueue.finish_taken(
            self.db, "Grok Build", "Landed whole.")
        self.db.commit()
        self.assertEqual(self._pictured("Grok Build"), [])
        # A queued item, however old its stand, is
        # work not yet taken — no take stands.
        deskqueue.stand_item(
            self.db, "Grok Build", "Work course 3.", {})
        # A held item stands held by an act, its
        # place preserved — a standing, not a take.
        deskqueue.stand_item(
            self.db, "Grok Build", "Work DD #1062.", {},
            held=True)
        self.db.commit()
        self.assertEqual(self._pictured("Grok Build"), [])

    def test_the_pass_neither_fires_nor_escalates_it(self):
        # The kind stands outside the firing and
        # escalation sets: a take is not a seat stop,
        # and no worker row stands on the take path
        # for a wake to name. Two passes — the
        # specimen's age stands past the escalation
        # tier's span as well — write no wake for it.
        self._take(
            "Grok Build", "Work course 1.", aged="3 hours")
        self.assertEqual(len(self._pictured("Grok Build")), 1)
        self._pass()
        self._pass()
        wakes = self.db.execute(
            "SELECT subject, refs FROM wake_entries"
            " WHERE refs ->> 'condition' = 'stranded-take'"
            " OR subject = 'Grok Build'"
        ).fetchall()
        self.assertEqual(wakes, [])

    def test_the_finish_clears_the_picture(self):
        self._take(
            "Grok Build", "Work course 1.", aged="3 hours")
        self.assertEqual(len(self._pictured("Grok Build")), 1)
        deskqueue.finish_taken(
            self.db, "Grok Build",
            "The session ended without its finish;"
            " the desk finishes it on the ground read.")
        self.db.commit()
        self.assertEqual(self._pictured("Grok Build"), [])

    def test_the_hold_clears_the_picture(self):
        row = self._take(
            "Grok Build", "Work course 1.", aged="3 hours")
        self.assertEqual(len(self._pictured("Grok Build")), 1)
        held = deskqueue.hold_item(
            self.db, "Grok Build", row[0])
        self.db.commit()
        self.assertEqual(held[5], "held")
        self.assertEqual(self._pictured("Grok Build"), [])
