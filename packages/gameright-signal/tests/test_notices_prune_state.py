from __future__ import annotations

import os
import unittest

DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"

_RECORD = (
    "(id BIGSERIAL PRIMARY KEY, channel TEXT NOT NULL, "
    "payload TEXT NOT NULL, fired_at TIMESTAMPTZ NOT NULL)"
)


class NoticesPruneStatePostgresTests(unittest.TestCase):
    """The notices records' retention prune (GR #3027;
    the state record in its set from GR #3072), proved
    against a scratch database: ``prune_notices`` deletes
    rows past the seven-day bound in each schema's own
    record — the layer's, the design schema's, and the
    state schema's — and returns the counts by record;
    rows inside the bound stand. A record that does not
    stand in the database is passed over, not failed:
    the state leg reads its standing first, as the
    design leg does. The class stands only where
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
            raise unittest.SkipTest(
                "psycopg is not installed — the postgres extra is the cure")
        try:
            maint = psycopg.connect(dsn, connect_timeout=5, autocommit=True)
        except Exception as exc:
            raise unittest.SkipTest(
                f"the named Postgres server does not answer: {exc}")
        import uuid

        cls._scratch = f"gr_3072_test_{uuid.uuid4().hex[:12]}"
        create = psycopg.sql.SQL("CREATE DATABASE {}")
        maint.execute(create.format(psycopg.sql.Identifier(cls._scratch)))
        maint.close()
        cls._maint_dsn = dsn
        cls.dsn = conninfo.make_conninfo(dsn, dbname=cls._scratch)

    @classmethod
    def tearDownClass(cls):
        import psycopg

        maint = psycopg.connect(
            cls._maint_dsn, connect_timeout=5, autocommit=True)
        maint.execute(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity"
            " WHERE datname = %s", (cls._scratch,))
        drop = psycopg.sql.SQL("DROP DATABASE IF EXISTS {}")
        maint.execute(drop.format(psycopg.sql.Identifier(cls._scratch)))
        maint.close()

    def setUp(self):
        import psycopg

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA IF EXISTS state CASCADE")
        self.db.execute("DROP SCHEMA IF EXISTS design CASCADE")
        self.db.execute("DROP TABLE IF EXISTS notices")
        self.db.execute(f"CREATE TABLE notices {_RECORD}")
        self.db.execute("CREATE SCHEMA design")
        self.db.execute(f"CREATE TABLE design.notices {_RECORD}")
        self.db.execute("CREATE SCHEMA state")
        self.db.execute(f"CREATE TABLE state.notices {_RECORD}")
        for table in ("notices", "design.notices", "state.notices"):
            self.db.execute(
                f"INSERT INTO {table} (channel, payload, fired_at)"
                " VALUES ('old', '{}',"
                " clock_timestamp() - interval '8 days')")
            self.db.execute(
                f"INSERT INTO {table} (channel, payload, fired_at)"
                " VALUES ('fresh', '{}', clock_timestamp())")
        self.db.commit()

    def tearDown(self):
        self.db.close()

    def _channels(self, table):
        rows = self.db.execute(
            f"SELECT channel FROM {table} ORDER BY id").fetchall()
        return [row[0] for row in rows]

    def test_the_prune_covers_each_schemas_record(self):
        from gameright.signal.domainread.notify import prune_notices

        counts = prune_notices(self.db)
        self.db.commit()
        self.assertEqual(
            counts, {"domain": 1, "design": 1, "state": 1})
        self.assertEqual(self._channels("notices"), ["fresh"])
        self.assertEqual(self._channels("design.notices"), ["fresh"])
        self.assertEqual(self._channels("state.notices"), ["fresh"])

    def test_a_record_not_standing_is_passed_over(self):
        from gameright.signal.domainread.notify import prune_notices

        self.db.execute("DROP SCHEMA state CASCADE")
        self.db.commit()
        counts = prune_notices(self.db)
        self.db.commit()
        self.assertEqual(counts, {"domain": 1, "design": 1})
        self.assertEqual(self._channels("notices"), ["fresh"])
        self.assertEqual(self._channels("design.notices"), ["fresh"])


if __name__ == "__main__":
    unittest.main()
