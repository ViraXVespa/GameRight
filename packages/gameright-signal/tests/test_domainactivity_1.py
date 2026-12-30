from __future__ import annotations
from domainactivitykit import *  # noqa: F401,F403
import os
import unittest
from gameright.signal import domainactivity, domainread, domainschema  # noqa: E402
from domainactivitykit import DSN_ENV


class DomainActivityPostgresTests(unittest.TestCase):
    """The surface-activity read over a real Postgres
    server (GR #2753). The class stands only where
    ``GAMERIGHT_TEST_POSTGRES_DSN`` names a reachable
    server the run may create a scratch database on;
    elsewhere it skips with the reason named, in the
    standing form."""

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

        cls._scratch = f"gr_activity_test_{uuid.uuid4().hex[:12]}"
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
        self.db.execute("SET TIME ZONE 'America/New_York'")
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        domainread.apply_read_layer(self.db)
        self._plant()

    def tearDown(self):
        self.db.close()

    # -- the planted population --------------------

    def _obs(self, source_key, kind, observed_at):
        self.db.execute(
            "INSERT INTO surface_observations"
            " (worker, kind, occurred_at, source_key, observed_at)"
            " VALUES ('w', %s, %s::timestamptz, %s, %s::timestamptz)",
            (kind, observed_at, source_key, observed_at))

    def _delivery(self, *, desk="Refactorer", sender=None,
                  addressee=None, created_at, delivered_at=None):
        self.db.execute(
            "INSERT INTO deliveries"
            " (desk, sender, addressee, kind, created_at, delivered_at)"
            " VALUES (%s, %s, %s, 'desk.notice',"
            " %s::timestamptz, %s::timestamptz)",
            (desk, sender, addressee, created_at, delivered_at))

    def _plant(self):
        self.db.execute(
            "UPDATE surfaces SET enrolled_at ="
            " '2026-12-28T01:46:00-05:00'::timestamptz,"
            " verifier_hash = repeat('a', 64)"
            " WHERE key = 'grok-bot'")
        # Bot's observations: two personas' acts under
        # the host's prefix, and one act naming no
        # persona in its second segment.
        for n in (1, 2, 3):
            self._obs(f"grok-bot:Refactorer:worker-a:started:{n}",
                      "started", f"2026-12-29T10:0{n}:00-05:00")
        for n in (1, 2):
            self._obs(f"grok-bot:GraphPaw:worker-b:activity:{n}",
                      "activity", f"2026-12-29T11:0{n}:00-05:00")
        self._obs("grok-bot:worker-c:screen:1", "screen",
                  "2026-12-29T12:00:00-05:00")
        # Muse's observations, and one row no surface
        # can claim.
        for n in (1, 2):
            self._obs(f"muse:GameRight:seat-x:started:{n}",
                      "started", f"2026-12-29T09:0{n}:00-05:00")
        self._obs("stray:worker:started:1", "started",
                  "2026-12-29T08:00:00-05:00")
        # Deliveries: GraphPaw addressed twice (one
        # acked, one standing), grok-bot addressed
        # once and acked; muse writes two, GraphPaw
        # writes one; one machinery row names nobody.
        self._delivery(addressee="graphpaw",
                       created_at="2026-12-29T10:30:00-05:00",
                       delivered_at="2026-12-29T10:45:00-05:00")
        self._delivery(addressee="graphpaw",
                       created_at="2026-12-29T11:30:00-05:00")
        self._delivery(addressee="grok-bot",
                       created_at="2026-12-29T09:30:00-05:00",
                       delivered_at="2026-12-29T09:40:00-05:00")
        self._delivery(desk="GameRight", sender="muse",
                       created_at="2026-12-29T07:00:00-05:00")
        self._delivery(desk="GameRight", sender="muse",
                       created_at="2026-12-29T07:05:00-05:00")
        self._delivery(desk="GameRight", sender="graphpaw",
                       created_at="2026-12-29T11:35:00-05:00")
        self._delivery(desk="GameRight",
                       created_at="2026-12-29T06:00:00-05:00")
        # The desk form: rows at a persona desk with
        # no addressee attribute to the host at its
        # own instance; a row at a surface's own desk
        # attributes to that surface.
        self._delivery(created_at="2026-12-29T08:15:00-05:00",
                       delivered_at="2026-12-29T08:15:00-05:00")
        self._delivery(desk="Grok Build",
                       created_at="2026-12-29T08:20:00-05:00")
        self.db.commit()

    # -- the read, against hand reads ---------------

    def _view_row(self, surface, instance, route):
        return self.db.execute(
            "SELECT recorded, acts, last_act, pending"
            " FROM standing_surface_activity"
            " WHERE surface = %s AND instance = %s AND route = %s",
            (surface, instance, route)).fetchone()

    def test_observations_attribution(self):
        row = self._view_row("grok-bot", "refactorer", "observations")
        self.assertEqual(row[1], 3)
        self.assertEqual(str(row[2]), "2026-12-29 10:03:00-05:00")
        row = self._view_row("grok-bot", "graphpaw", "observations")
        self.assertEqual(row[1], 2)
        row = self._view_row("grok-bot", "grok-bot", "observations")
        self.assertEqual(row[1], 1)
        # The hand read, the census's own form:
        hand = self.db.execute(
            "SELECT count(*) FROM surface_observations"
            " WHERE source_key LIKE 'grok-bot%'").fetchone()[0]
        total = self.db.execute(
            "SELECT sum(acts) FROM standing_surface_activity"
            " WHERE surface = 'grok-bot'"
            " AND route = 'observations'").fetchone()[0]
        self.assertEqual(int(total), hand)
        row = self._view_row("muse", "muse", "observations")
        self.assertEqual(row[1], 2)

    def test_deliveries_ack_and_written(self):
        row = self._view_row("grok-bot", "graphpaw", "deliveries-ack")
        self.assertEqual((row[1], row[3]), (1, 1))
        self.assertEqual(str(row[2]), "2026-12-29 10:45:00-05:00")
        row = self._view_row("grok-bot", "grok-bot", "deliveries-ack")
        self.assertEqual((row[1], row[3]), (2, 0))
        self.assertEqual(str(row[2]), "2026-12-29 09:40:00-05:00")
        row = self._view_row("grok-build", "grok-build",
                             "deliveries-ack")
        self.assertEqual((row[1], row[3]), (0, 1))
        row = self._view_row("grok-bot", "graphpaw", "deliveries-written")
        self.assertEqual(row[1], 1)
        row = self._view_row("muse", "muse", "deliveries-written")
        self.assertEqual(row[1], 2)
        self.assertEqual(str(row[2]), "2026-12-29 07:05:00-05:00")
        # The hand read, both address forms: every
        # row at the family's addresses, and every
        # desk-form row at the family's desks,
        # delivered or standing.
        hand = self.db.execute(
            "SELECT count(*) FROM deliveries"
            " WHERE addressee IN ('grok-bot', 'graphpaw',"
            " 'refactorer', 'piper', 'toolio', 'bottie-boop')"
            " OR (addressee IS NULL AND desk = 'Refactorer')"
        ).fetchone()[0]
        view = self.db.execute(
            "SELECT sum(acts + pending)"
            " FROM standing_surface_activity"
            " WHERE surface = 'grok-bot'"
            " AND route = 'deliveries-ack'").fetchone()[0]
        self.assertEqual(int(view), hand)

    def test_access_routes_stand_recorded(self):
        # GR #2760 retired GR #2753's unrecorded
        # statement for these routes: the serve's
        # access record stands, and the view reads the
        # four routes recorded — on this planted
        # population no access rows stand, so the
        # counts stand at zero with no last act, the
        # recorded form of a silence (a zero the layer
        # can now prove, where the unrecorded form
        # stated a silence it could not).
        for route in ("publish", "deliveries-read",
                      "claims-read", "state-read"):
            row = self._view_row("grok-bot", "grok-bot", route)
            self.assertIsNotNone(row, route)
            self.assertTrue(row[0], route)
            self.assertEqual(row[1], 0, route)
            self.assertIsNone(row[2], route)

    def test_the_population_stands_whole(self):
        surfaces = self.db.execute(
            "SELECT count(*) FROM surfaces"
            " WHERE shape <> 'persona'").fetchone()[0]
        personas = self.db.execute(
            "SELECT count(*) FROM surfaces"
            " WHERE shape = 'persona'").fetchone()[0]
        rows = self.db.execute(
            "SELECT count(*) FROM standing_surface_activity"
        ).fetchone()[0]
        self.assertEqual(rows, (surfaces + personas) * 7)

    def test_read_activity_shapes_the_population(self):
        activity = domainactivity.read_activity(self.db)
        metas = {s["key"]: s for s in activity["surfaces"]}
        self.assertEqual(
            str(metas["grok-bot"]["enrolled_at"]),
            "2026-12-28 01:46:00-05:00")
        mine = [r for r in activity["rows"]
                if r["surface"] == "grok-bot"
                and r["instance"] == "graphpaw"
                and r["route"] == "observations"]
        self.assertEqual(len(mine), 1)
        self.assertEqual(mine[0]["acts"], 2)
        self.assertTrue(mine[0]["recorded"])
        self.assertIsNotNone(activity["now"])
