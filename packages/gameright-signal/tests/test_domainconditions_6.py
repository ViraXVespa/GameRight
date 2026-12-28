from __future__ import annotations
from domainconditionskit import *  # noqa: F401,F403
import unittest
from gameright.signal import domainconsume, domainread, domainschema
from domainconditionskit import DSN


def _scratch6_dsn() -> str:
    from urllib.parse import urlsplit, urlunsplit

    parts = urlsplit(DSN)
    return urlunsplit(parts._replace(path="/gr_conditions_test6"))


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class SeatHeldPostgresTests(unittest.TestCase):
    """GR #2245's specimens: the managed hold as a
    standing condition — an uncleared flag stop on an
    open worker pictures as seat-held and fires once
    to the owning desk; the clearance stands the
    picture down and carries its form on the row; an
    observed act after the clearance reads the hold
    released on standing_flag_stops. Against one
    scratch database, in the domain suites' form."""

    _scratch = "gr_conditions_test6"

    @classmethod
    def setUpClass(cls):
        import psycopg
        from psycopg import sql

        cls.dsn = _scratch6_dsn()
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
        self._fixtures()
        listener = psycopg.connect(self.dsn)
        self.reconciler = domainconsume.DomainReconciler(
            listener, self.db)
        self.addCleanup(listener.close)
        self.addCleanup(self.db.close)

    def _fixtures(self):
        db = self.db
        self.repo = db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'GameRight') RETURNING id"
        ).fetchone()[0]
        self.desk = db.execute(
            "INSERT INTO workers (name, kind)"
            " VALUES ('GameRight', 'desk') RETURNING id"
        ).fetchone()[0]
        db.execute(
            "INSERT INTO assignments (root_worker_id, name,"
            " repository_id, door, seat_cap) VALUES"
            " (%s, 'GameRight', %s, 'signal.conditions', 2)",
            (self.desk, self.repo),
        )
        self.seat = db.execute(
            "INSERT INTO workers (name, kind, parent_id)"
            " VALUES ('gr-held-seat', 'seat', %s) RETURNING id",
            (self.desk,),
        ).fetchone()[0]
        db.commit()

    def _stop(self, species="approval"):
        stop = self.db.execute(
            "INSERT INTO flag_stops (worker_id, species, act,"
            " tree, stopped_at) VALUES (%s, %s, 'the push',"
            " 'seat/held-tree', now() - interval '10 minutes')"
            " RETURNING id",
            (self.seat, species),
        ).fetchone()[0]
        self.db.commit()
        return stop

    def _pass(self):
        return self.reconciler._act([], [])

    def _pictured(self):
        return self.db.execute(
            "SELECT \"table\", row_id, key, ground, since"
            " FROM standing_conditions"
            " WHERE condition = 'seat-held'"
        ).fetchall()

    def _wakes(self):
        return self.db.execute(
            "SELECT id, subject, worker_id, refs"
            " FROM wake_entries"
            " WHERE kind = 'standing-condition'"
            " AND refs ->> 'condition' = 'seat-held'"
            " ORDER BY id"
        ).fetchall()

    def _consumer(self, wake_id):
        row = self.db.execute(
            "SELECT consumer FROM standing_wake_entries"
            " WHERE id = %s", (wake_id,)).fetchone()
        return row[0] if row else None

    def _hold(self):
        return self.db.execute(
            "SELECT hold_state, clearance, owner_word, resumed_at"
            " FROM standing_flag_stops ORDER BY id DESC LIMIT 1"
        ).fetchone()

    # -- the raise -------------------------------------

    def test_an_uncleared_stop_pictures_and_fires_once(self):
        self._stop()
        pictured = self._pictured()
        self.assertEqual(len(pictured), 1)
        table, row_id, key, ground, since = pictured[0]
        self.assertEqual(table, "workers")
        self.assertEqual(row_id, self.seat)
        self.assertEqual(key, "gr-held-seat")
        self.assertIn("approval", ground)
        self.assertIn("the push", ground)
        self.assertIn("seat/held-tree", ground)
        self.assertEqual(self._hold(), ("held", None, None, None))
        result = self._pass()
        self.assertIn("gr-held-seat", result.fired)
        wakes = self._wakes()
        self.assertEqual(len(wakes), 1)
        self.assertEqual(wakes[0][2], self.seat)
        self.assertEqual(self._consumer(wakes[0][0]), "GameRight")
        again = self._pass()
        self.assertEqual(len(self._wakes()), 1)
        self.assertNotIn("gr-held-seat", again.fired)

    def test_a_cleared_stop_stands_down_and_reads_under_the_new_form(self):
        # The row stands stamped in the retired value —
        # a standing row is evidence — and the standing
        # read presents it under the clearance's current
        # form (GR #2277): no form in the new vocabulary,
        # and the fact the value carried presented as
        # the given-word record.
        stop = self._stop()
        self.db.execute(
            "UPDATE flag_stops SET cleared_at = now(),"
            " clearance = 'author-word' WHERE id = %s", (stop,))
        self.db.commit()
        self.assertEqual(self._pictured(), [])
        self._pass()
        self.assertEqual(self._wakes(), [])
        self.assertEqual(
            self._hold(), ("cleared", None, "given", None))

    def test_an_act_after_the_clearance_reads_the_hold_released(self):
        stop = self._stop()
        self.db.execute(
            "UPDATE flag_stops SET"
            " cleared_at = now() - interval '5 minutes',"
            " clearance = 'author-word' WHERE id = %s", (stop,))
        self.db.execute(
            "INSERT INTO surface_observations (worker, kind,"
            " summary, occurred_at, source_key) VALUES"
            " ('gr-held-seat', 'started', '', now(), 'held:resume')")
        self.db.commit()
        state, clearance, owner_word, resumed_at = self._hold()
        self.assertEqual(state, "released")
        self.assertIsNone(clearance)
        self.assertEqual(owner_word, "given")
        self.assertIsNotNone(resumed_at)

    def test_a_finished_workers_stop_pictures_nothing(self):
        self.db.execute(
            "UPDATE workers SET standing = 'finished'"
            " WHERE id = %s", (self.seat,))
        self.db.commit()
        self._stop()
        self.assertEqual(self._pictured(), [])
