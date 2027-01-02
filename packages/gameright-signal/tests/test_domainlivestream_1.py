from __future__ import annotations
from domainscratchkit import *  # noqa: F401,F403
import os
import unittest
from pathlib import Path
from gameright.signal import domainread, domainschema, domainingress  # noqa: E402
from gameright.signal.domainwrite import DomainWriter  # noqa: E402
from gameright.signal.domainwrite.livestream import (  # noqa: E402
    ACTIVATION_ROUTE, LivestreamRefused)
from domainscratchkit import DSN_ENV, create_scratch, drop_scratch, scratch_dsn


class LivestreamPeriodsPostgresTests(unittest.TestCase):
    """The livestream periods record (GR #3212, design
    statement 118) over a real Postgres server, in the
    domain suites' standing form: the class stands only
    where ``GAMERIGHT_TEST_POSTGRES_DSN`` names a
    reachable server the run may create a scratch
    database on; elsewhere it skips with the reason
    named. The scratch stands through the scratch kit,
    whose cross-schema stubs the read layer's
    application binds."""

    @classmethod
    def setUpClass(cls):
        base = os.environ.get(DSN_ENV)
        if not base:
            raise unittest.SkipTest(
                f"{DSN_ENV} is not set — no Postgres server"
                " stands for this proof")
        try:
            import psycopg  # noqa: F401
        except ImportError:
            raise unittest.SkipTest(
                "psycopg is not installed — the postgres"
                " extra is the cure")
        cls._base = base
        cls._scratch = "gr_livestream_test"
        try:
            create_scratch(base, cls._scratch)
        except Exception as exc:
            raise unittest.SkipTest(
                f"the named Postgres server does not answer: {exc}")
        cls.dsn = scratch_dsn(base, cls._scratch)

    @classmethod
    def tearDownClass(cls):
        drop_scratch(cls._base, cls._scratch)

    def setUp(self):
        import psycopg

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        domainread.apply_read_layer(self.db)
        self.db.commit()
        self.writer = DomainWriter(self.db)

    def tearDown(self):
        self.db.close()

    def _rows(self):
        return self.db.execute(
            "SELECT id, started_at, ended_at, route"
            " FROM livestream_periods ORDER BY id").fetchall()

    # -- the schema's standing --

    def test_the_schema_carries_the_table_and_the_one_open_index(self):
        self.assertIn("livestream_periods", domainschema.TABLE_NAMES)
        columns = {
            row[0] for row in self.db.execute(
                "SELECT column_name FROM information_schema.columns"
                " WHERE table_name = 'livestream_periods'").fetchall()}
        self.assertEqual(
            columns, {"id", "started_at", "ended_at", "route"})
        index = self.db.execute(
            "SELECT indexdef FROM pg_indexes"
            " WHERE indexname = 'livestream_periods_one_open'"
        ).fetchone()
        self.assertIsNotNone(index)
        self.assertIn("UNIQUE", index[0])
        self.assertIn("ended_at IS NULL", index[0])

    # -- the activation's acts --

    def test_an_opening_stands_the_row_open_with_the_route(self):
        period_id, started_at = self.writer.livestream_open(
            ACTIVATION_ROUTE)
        rows = self._rows()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][0], period_id)
        self.assertEqual(rows[0][1], started_at)
        self.assertIsNone(rows[0][2])
        self.assertEqual(rows[0][3], ACTIVATION_ROUTE)
        period = domainread.read_open_livestream_period(self.db)
        self.assertEqual(period["id"], period_id)
        self.assertEqual(period["route"], ACTIVATION_ROUTE)
        self.assertEqual(period["started_at"], started_at)

    def test_a_second_opening_refuses_at_the_index(self):
        self.writer.livestream_open(ACTIVATION_ROUTE)
        with self.assertRaises(LivestreamRefused):
            self.writer.livestream_open(ACTIVATION_ROUTE)
        rows = self._rows()
        self.assertEqual(len(rows), 1)
        self.assertIsNone(rows[0][2])

    def test_the_close_stamps_the_open_row_and_the_row_stands(self):
        period_id, started_at = self.writer.livestream_open(
            ACTIVATION_ROUTE)
        closed_id, closed_start, ended_at = self.writer.livestream_close(
            ACTIVATION_ROUTE)
        self.assertEqual(closed_id, period_id)
        self.assertEqual(closed_start, started_at)
        self.assertIsNotNone(ended_at)
        rows = self._rows()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][2], ended_at)
        self.assertIsNone(
            domainread.read_open_livestream_period(self.db))

    def test_a_close_with_none_open_refuses(self):
        with self.assertRaises(LivestreamRefused):
            self.writer.livestream_close(ACTIVATION_ROUTE)
        self.assertEqual(self._rows(), [])

    def test_the_opening_fires_its_notice_at_commit(self):
        import psycopg

        from gameright.signal.domainwrite import DOMAIN_CHANNEL

        listener = psycopg.connect(self.dsn, autocommit=True)
        try:
            listener.execute(f"LISTEN {DOMAIN_CHANNEL}")
            period_id, _started = self.writer.livestream_open(
                ACTIVATION_ROUTE)
            notices = list(listener.notifies(timeout=5))
            self.assertEqual(len(notices), 1)
            self.assertEqual(
                notices[0].payload,
                '{"id":%d,"key":"%s","table":"livestream_periods"}'
                % (period_id, ACTIVATION_ROUTE))
        finally:
            listener.close()

    # -- the live read's derivation --

    def test_the_live_read_carries_only_the_open_periods_texts(self):
        from gameright.signal import publish

        route = domainingress.AuthorIngress(self.db)
        route.receive("specimen:before", "before the period")
        self.db.commit()
        serve = publish.DomainServe(self.dsn)
        try:
            # No period standing open: no carrying, at
            # either face — the serve's read carries
            # None, so the answer carries no member.
            self.assertIsNone(serve.livestream_open_since())
            self.assertIsNone(serve.read_texts())
            self.writer.livestream_open(ACTIVATION_ROUTE)
            route.receive("specimen:inside", "inside the period")
            self.db.commit()
            self.assertIsNotNone(serve.livestream_open_since())
            texts = serve.read_texts()
            self.assertEqual(
                [text["source_ref"] for text in texts],
                ["specimen:inside"])
            # The close retires the carrying whole: the
            # read derives no mode from a closed record.
            self.writer.livestream_close(ACTIVATION_ROUTE)
            self.assertIsNone(serve.livestream_open_since())
            self.assertIsNone(serve.read_texts())
        finally:
            serve.close()

    # -- the write face's census --

    def test_the_activation_route_is_the_records_only_write_face(self):
        # Read from the write side's own census: the
        # statements that write the table stand in the
        # activation's own module and nowhere else in
        # the package — no other writer, no page
        # control, no serve-side setter.
        package = Path(domainingress.__file__).parent.parent
        writers = []
        for path in sorted(package.rglob("*.py")):
            text = path.read_text(encoding="utf-8")
            if ("INTO livestream_periods" in text
                    or "UPDATE livestream_periods" in text):
                writers.append(path.relative_to(package).as_posix())
        self.assertEqual(writers, ["domainwrite/livestream.py"])


if __name__ == "__main__":
    unittest.main()
