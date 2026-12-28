from __future__ import annotations
from domainconditionskit import *  # noqa: F401,F403
import unittest
from gameright.signal import domainconsume, domainread, domainschema
from domainconditionskit import DSN


def _scratch12_dsn() -> str:
    from urllib.parse import urlsplit, urlunsplit

    parts = urlsplit(DSN)
    return urlunsplit(parts._replace(path="/gr_conditions_test12"))


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class DeliveryUnactuatedPostgresTests(unittest.TestCase):
    """GR #2448's specimens (leg 5): a delivery
    carrying an ask, acked, with no started
    observation naming it, standing past the
    standing hour from its ack stands pictured as
    delivery-unactuated in standing_conditions and
    fires once through the reconciler's pass — the
    actuator's failure form standing as a named
    state, not a silence. The notice form (no ask)
    and the unacked ask stand outside it: the one
    asks for nothing and is filed quietly by
    design; the other's silence is the delivery
    chain's, not the surface's firing. Against one
    scratch database, in the domain suites' form."""

    _scratch = "gr_conditions_test12"

    @classmethod
    def setUpClass(cls):
        import psycopg
        from psycopg import sql

        cls.dsn = _scratch12_dsn()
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

    def _delivery(self, *, ask="Take up the specimen work.",
                  acked_ago="2 hours", addressee=None):
        row = self.db.execute(
            "INSERT INTO deliveries (desk, kind, summary,"
            " ask, addressee, delivered_at) VALUES"
            " ('Refactorer', 'charge', 'A specimen delivery.',"
            " %s, %s, CASE WHEN %s::text IS NULL THEN NULL"
            " ELSE clock_timestamp() - %s::interval END)"
            " RETURNING id",
            (ask, addressee, acked_ago, acked_ago),
        ).fetchone()[0]
        self.db.commit()
        return row

    def _started(self, delivery_id, name="Refactorer"):
        self.db.execute(
            "INSERT INTO surface_observations (worker, kind,"
            " summary, source_key, occurred_at) VALUES"
            " (%s, 'started', 'Began the work.',"
            " %s, clock_timestamp())",
            (name,
             f"grok-bot:{name}:delivery:{delivery_id}:started"),
        )
        self.db.commit()

    def _pictured(self):
        return self.db.execute(
            "SELECT row_id, key, ground, since"
            " FROM standing_conditions"
            " WHERE condition = 'delivery-unactuated'"
            " ORDER BY row_id"
        ).fetchall()

    def _pass(self):
        return self.reconciler._act([], [])

    def _wakes(self):
        return self.db.execute(
            "SELECT subject, refs FROM wake_entries"
            " WHERE kind = 'standing-condition'"
            " AND refs ->> 'condition' = 'delivery-unactuated'"
            " ORDER BY id"
        ).fetchall()

    def test_an_acked_ask_past_the_hour_stands_pictured(self):
        # The addressee stands as a surfaces key (the
        # write's deferred reference): the schema's
        # own seed declares the persona row, keyed
        # 'refactorer' at the Refactorer desk.
        row = self._delivery(addressee="refactorer")
        pictured = self._pictured()
        self.assertEqual(len(pictured), 1)
        self.assertEqual(pictured[0][0], row)
        self.assertEqual(pictured[0][1], f"delivery #{row}")
        ground = pictured[0][2]
        self.assertIn("Refactorer", ground)
        self.assertIn("addressed to refactorer", ground)
        self.assertIn("Take up the specimen work.", ground)
        self.assertIn("no started observation names", ground)
        self.assertIsNotNone(pictured[0][3])
        ack = self.db.execute(
            "SELECT delivered_at FROM deliveries WHERE id = %s",
            (row,),
        ).fetchone()[0]
        self.assertEqual(pictured[0][3], ack)

    def test_the_pass_fires_once_per_instance(self):
        row = self._delivery()
        result = self._pass()
        self.assertEqual(result.fired, [f"delivery #{row}"])
        wakes = self._wakes()
        self.assertEqual(len(wakes), 1)
        self.assertEqual(wakes[0][0], f"delivery #{row}")
        self.assertEqual(
            wakes[0][1]["condition"], "delivery-unactuated")
        again = self._pass()
        self.assertEqual(again.fired, [])
        self.assertEqual(len(self._wakes()), 1)

    def test_an_acked_ask_inside_the_hour_is_silence(self):
        self._delivery(acked_ago="30 minutes")
        self.assertEqual(self._pictured(), [])
        result = self._pass()
        self.assertEqual(result.fired, [])
        self.assertEqual(self._wakes(), [])

    def test_a_started_observation_naming_it_clears_it(self):
        row = self._delivery()
        self.assertEqual(len(self._pictured()), 1)
        self._started(row)
        self.assertEqual(self._pictured(), [])
        result = self._pass()
        self.assertEqual(result.fired, [])

    def test_a_started_observation_for_another_delivery_does_not(self):
        first = self._delivery()
        second = self._delivery()
        self._started(second)
        pictured = self._pictured()
        self.assertEqual([p[0] for p in pictured], [first])

    def test_the_notice_form_never_pictures(self):
        self._delivery(ask=None, acked_ago="5 hours")
        self.assertEqual(self._pictured(), [])

    def test_an_unacked_ask_never_pictures(self):
        self._delivery(acked_ago=None)
        self.assertEqual(self._pictured(), [])

    def test_the_kind_does_not_escalate(self):
        # The branch declares no escalation lead: the
        # instance fires to main once and stands,
        # however long it stands — no second wake
        # carries it to the Author.
        self._delivery(acked_ago="5 hours")
        self._pass()
        self._pass()
        wakes = self._wakes()
        self.assertEqual(len(wakes), 1)
        self.assertNotIn("escalated", wakes[0][1])


if __name__ == "__main__":
    unittest.main()
