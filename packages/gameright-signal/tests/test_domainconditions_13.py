from __future__ import annotations
from domainconditionskit import *  # noqa: F401,F403
import unittest
from gameright.signal import domainconsume, domainread, domainschema
from domainconditionskit import DSN


def _scratch13_dsn() -> str:
    from urllib.parse import urlsplit, urlunsplit

    parts = urlsplit(DSN)
    return urlunsplit(parts._replace(path="/gr_conditions_test13"))


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class TriggerNeverSucceededPostgresTests(unittest.TestCase):
    """GR #2014's specimens: a trigger carrying
    failed firings and no success — last_success_at
    never stamped — stands pictured as
    trigger-never-succeeded in standing_conditions
    and fires once through the reconciler's pass:
    a producer that has never once completed its
    act, whether a live route failing every time
    or a retired-form producer that can only
    record failures (the emit-route specimen: 32
    failed fires, last success never). A trigger
    whose success stands, and a trigger that has
    never fired, stand outside it. Against one
    scratch database, in the domain suites' form.
    """

    _scratch = "gr_conditions_test13"

    @classmethod
    def setUpClass(cls):
        import psycopg
        from psycopg import sql

        cls.dsn = _scratch13_dsn()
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

    def _trigger(self, name="emit-route", *,
                 succeeded_ago=None, fires=()):
        row = self.db.execute(
            "INSERT INTO triggers (name, last_success_at)"
            " VALUES (%s, CASE WHEN %s::text IS NULL"
            " THEN NULL ELSE clock_timestamp()"
            " - %s::interval END) RETURNING id",
            (name, succeeded_ago, succeeded_ago),
        ).fetchone()[0]
        for ago in fires:
            self.db.execute(
                "INSERT INTO trigger_fires (trigger_id,"
                " fired_at, error) VALUES (%s,"
                " clock_timestamp() - %s::interval, %s)",
                (row, ago, "the route refused"),
            )
        self.db.commit()
        return row

    def _pictured(self):
        return self.db.execute(
            "SELECT row_id, key, ground, since"
            " FROM standing_conditions"
            " WHERE condition = 'trigger-never-succeeded'"
            " ORDER BY row_id"
        ).fetchall()

    def _pass(self):
        return self.reconciler._act([], [])

    def _wakes(self):
        return self.db.execute(
            "SELECT subject, refs FROM wake_entries"
            " WHERE kind = 'standing-condition'"
            " AND refs ->> 'condition'"
            " = 'trigger-never-succeeded'"
            " ORDER BY id"
        ).fetchall()

    def test_a_never_succeeded_trigger_stands_pictured(self):
        row = self._trigger(fires=("3 hours", "1 hour"))
        pictured = self._pictured()
        self.assertEqual(len(pictured), 1)
        self.assertEqual(pictured[0][0], row)
        self.assertEqual(pictured[0][1], "trigger emit-route")
        ground = pictured[0][2]
        self.assertIn("emit-route", ground)
        self.assertIn("has never succeeded", ground)
        self.assertIn("2 failed firings", ground)
        last_fire = self.db.execute(
            "SELECT max(fired_at) FROM trigger_fires"
            " WHERE trigger_id = %s", (row,),
        ).fetchone()[0]
        self.assertEqual(pictured[0][3], last_fire)

    def test_the_pass_fires_once_per_instance(self):
        row = self._trigger(fires=("1 hour",))
        result = self._pass()
        self.assertEqual(
            result.fired, [f"trigger emit-route"])
        wakes = self._wakes()
        self.assertEqual(len(wakes), 1)
        self.assertEqual(wakes[0][0], "trigger emit-route")
        self.assertEqual(
            wakes[0][1]["condition"],
            "trigger-never-succeeded")
        again = self._pass()
        self.assertEqual(again.fired, [])
        self.assertEqual(len(self._wakes()), 1)

    def test_a_succeeded_trigger_never_pictures(self):
        self._trigger(succeeded_ago="30 minutes",
                      fires=("3 hours", "2 hours"))
        self.assertEqual(self._pictured(), [])
        result = self._pass()
        self.assertEqual(result.fired, [])
        self.assertEqual(self._wakes(), [])

    def test_a_trigger_that_never_fired_never_pictures(self):
        self._trigger()
        self.assertEqual(self._pictured(), [])
        result = self._pass()
        self.assertEqual(result.fired, [])

    def test_a_success_landing_after_fires_clears_it(self):
        row = self._trigger(fires=("2 hours", "1 hour"))
        self.assertEqual(len(self._pictured()), 1)
        self.db.execute(
            "UPDATE triggers SET last_success_at"
            " = clock_timestamp() WHERE id = %s", (row,))
        self.db.commit()
        self.assertEqual(self._pictured(), [])
        result = self._pass()
        self.assertEqual(result.fired, [])

    def test_the_kind_does_not_escalate(self):
        # The branch declares no escalation lead: the
        # instance fires to main once and stands,
        # however long it stands — no second wake
        # carries it to the Author.
        self._trigger(fires=("5 hours",))
        self._pass()
        self._pass()
        wakes = self._wakes()
        self.assertEqual(len(wakes), 1)
        self.assertNotIn("escalated", wakes[0][1])


if __name__ == "__main__":
    unittest.main()
