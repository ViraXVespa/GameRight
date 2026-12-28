from __future__ import annotations
from domainconditionskit import *  # noqa: F401,F403
import unittest
from gameright.signal import domainconsume, domainread, domainschema
from gameright.signal.domainconn import name_connection
from gameright.signal.domainread import conditions_sql
from gameright.signal.domainread.conditions_sql_connections import (
    _CONNECTION_BOUNDS, _CONNECTIONS_BRANCH, _connections_branch)
from domainconditionskit import DSN


def _scratch9_dsn() -> str:
    from urllib.parse import urlsplit, urlunsplit

    parts = urlsplit(DSN)
    return urlunsplit(parts._replace(path="/gr_conditions_test9"))


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class ConnectionBoundPostgresTests(unittest.TestCase):
    """GR #1692's specimens: the connection bound —
    the layer's standing connections name themselves
    (domainconn's form), and the standing_conditions
    view's connections branch pictures any holder
    over its stated bound, the unnamed pile past its
    standing age, and the database over its ceiling;
    a pictured instance fires once to main through
    the reconciler's pass. Against one scratch
    database, in the domain suites' form — the
    branch reads pg_stat_activity scoped to the
    current database, so the scratch database's
    backends are the only population in view."""

    _scratch = "gr_conditions_test9"

    @classmethod
    def setUpClass(cls):
        import psycopg
        from psycopg import sql

        cls.dsn = _scratch9_dsn()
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
        listener = psycopg.connect(self.dsn)
        self.reconciler = domainconsume.DomainReconciler(
            listener, self.db)
        self.addCleanup(listener.close)
        self.addCleanup(self.db.close)
        self._extra = []
        self.addCleanup(self._close_extra)

    def _close_extra(self):
        for conn in self._extra:
            try:
                conn.close()
            except Exception:
                pass
        self._extra = []

    def _named(self, name, count=1):
        import psycopg

        made = []
        for _ in range(count):
            conn = psycopg.connect(self.dsn)
            name_connection(conn, name)
            self._extra.append(conn)
            made.append(conn)
        return made

    def _pictured(self):
        return self.db.execute(
            "SELECT \"table\", row_id, key, ground, since"
            " FROM standing_conditions"
            " WHERE condition = 'consumer-connection-bound'"
            " ORDER BY key"
        ).fetchall()

    def _wakes(self):
        return self.db.execute(
            "SELECT id, subject, refs FROM wake_entries"
            " WHERE kind = 'standing-condition'"
            " AND refs ->> 'condition'"
            " = 'consumer-connection-bound' ORDER BY id"
        ).fetchall()

    def _pass(self):
        return self.reconciler._act([], [])

    def _reapply_view(self, **scaled):
        branch = _connections_branch(**scaled)
        view = conditions_sql._CONDITIONS_VIEW.replace(
            _CONNECTIONS_BRANCH, branch)
        assert view != conditions_sql._CONDITIONS_VIEW
        self.db.execute(view)
        self.db.commit()

    # -- the named bound -------------------------------

    def test_at_the_bound_nothing_pictures(self):
        self._named("consumer-router",
                    _CONNECTION_BOUNDS["consumer-router"])
        self.assertEqual(self._pictured(), [])
        self._pass()
        self.assertEqual(self._wakes(), [])

    def test_over_the_bound_pictures_and_fires_once(self):
        bound = _CONNECTION_BOUNDS["consumer-router"]
        self._named("consumer-router", bound + 1)
        pictured = self._pictured()
        self.assertEqual(len(pictured), 1)
        self.assertEqual(pictured[0][0], "pg_stat_activity")
        self.assertEqual(pictured[0][2], "consumer-router")
        self.assertIn(f"stands at {bound + 1} connections",
                      pictured[0][3])
        self.assertIn(f"bound of {bound}", pictured[0][3])
        self._pass()
        wakes = self._wakes()
        self.assertEqual(len(wakes), 1)
        self.assertEqual(wakes[0][1], "consumer-router")
        self._pass()
        self.assertEqual(len(self._wakes()), 1)

    def test_the_surface_scripts_stand_at_a_bound_of_one(self):
        # GR #2383: the local Grok surface's three
        # deployment scripts (its monitor, its
        # egress listener, its feeding driver) each
        # hold one connection for life, named at
        # their open — at one, nothing pictures; a
        # second standing connection under one
        # script's name is accumulation and pictures
        # as its own ground.
        for name in ("grok-cli-monitor", "grok-cli-egress",
                     "grok-cli-feed"):
            bound = _CONNECTION_BOUNDS[name]
            self.assertEqual(bound, 1)
            self._named(name, bound)
            self.assertEqual(self._pictured(), [])
            self.db.rollback()
            self._named(name, 1)
            pictured = self._pictured()
            self.assertEqual(len(pictured), 1)
            self.assertEqual(pictured[0][2], name)
            self.assertIn(f"bound of {bound}", pictured[0][3])
            for conn in self._extra:
                conn.close()
            self._extra = []
            self.db.rollback()

    def test_closing_the_excess_stands_the_picture_down(self):
        bound = _CONNECTION_BOUNDS["consumer-landing"]
        made = self._named("consumer-landing", bound + 1)
        self.assertEqual(len(self._pictured()), 1)
        made[-1].close()
        self._extra.remove(made[-1])
        # The picture is read the way the layer's
        # own reader reads it: a transaction's first
        # read of the server's activity pins the set
        # for that transaction (proved in this
        # build's specimens), and the reconciler's
        # pass stands in a fresh transaction each
        # cycle — so the specimen ends its read
        # transaction between polls, and waits,
        # bounded, for the closed backend's exit to
        # stand in the fresh read.
        import time

        deadline = time.time() + 10
        pictured = self._pictured()
        while pictured and time.time() < deadline:
            self.db.rollback()
            time.sleep(0.25)
            pictured = self._pictured()
        self.db.rollback()
        self.assertEqual(pictured, [])

    # -- the unnamed guard -----------------------------

    def test_young_unnamed_transients_picture_nothing(self):
        # The suite's own connections stand unnamed
        # on the scratch database throughout: young,
        # they are transients, and the production
        # branch's standing age leaves them unpictured.
        import psycopg

        for _ in range(3):
            self._extra.append(psycopg.connect(self.dsn))
        keys = [row[2] for row in self._pictured()]
        self.assertNotIn("unnamed", keys)

    def test_standing_unnamed_past_the_age_pictures(self):
        import psycopg

        for _ in range(3):
            self._extra.append(psycopg.connect(self.dsn))
        self._reapply_view(unnamed_seconds=0)
        pictured = {row[2]: row for row in self._pictured()}
        self.assertIn("unnamed", pictured)
        self.assertIn("stand unnamed", pictured["unnamed"][3])

    # -- the ceiling -----------------------------------

    def test_the_ceiling_pictures_the_whole_set(self):
        self._reapply_view(total_max=1)
        pictured = {row[2]: row for row in self._pictured()}
        self.assertIn("all connections", pictured)
        self.assertIn("ceiling of 1",
                      pictured["all connections"][3])
