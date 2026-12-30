from __future__ import annotations
from domainreadkit import *  # noqa: F401,F403
import os
import unittest
from gameright.signal import domainread, domainschema, domainwrite  # noqa: E402
from gameright.signal.envelope import make_event  # noqa: E402
from domainreadkit import DSN_ENV
from test_domainread_3 import DomainReadPostgres_part2
from test_domainread_4 import DomainReadPostgres_part3
from test_domainread_5 import DomainReadPostgres_part4
from test_domainread_6 import DomainReadPostgres_part5
from test_domainread_7 import DomainReadPostgres_part6
from test_domainread_8 import DomainReadPostgres_part7
from test_domainread_9 import DomainReadPostgres_part8
from test_domainread_10 import DomainReadPostgres_part9
from test_domainread_11 import DomainReadPostgres_part10
from test_domainread_12 import DomainReadPostgres_part11
from test_domainread_next_publicdoc import DomainReadPostgres_part12
from test_domainread_next_historywindow import DomainReadPostgres_part13
from test_domainread_13 import DomainReadPostgres_part14
from test_domainread_next_doors import DomainReadPostgres_part15
from test_domainread_16 import DomainReadPostgres_part16
from test_domainread_17 import DomainReadPostgres_part17
from test_domainread_next_flowview import DomainReadPostgres_part18
from test_domainread_next_deskresolution import DomainReadPostgres_part19
from test_domainread_next_wakeset import DomainReadPostgres_part20
from domainreadfixtures import DomainReadFixtures


class DomainReadPostgresTests(unittest.TestCase, DomainReadPostgres_part2, DomainReadPostgres_part3, DomainReadPostgres_part4, DomainReadPostgres_part5, DomainReadPostgres_part6, DomainReadPostgres_part7, DomainReadPostgres_part8, DomainReadPostgres_part9, DomainReadPostgres_part10, DomainReadPostgres_part11, DomainReadPostgres_part12, DomainReadPostgres_part13, DomainReadPostgres_part14, DomainReadPostgres_part15, DomainReadPostgres_part16, DomainReadPostgres_part17, DomainReadPostgres_part18, DomainReadPostgres_part19, DomainReadPostgres_part20, DomainReadFixtures):
    """The read layer over a real Postgres server: the
    composition, the refresh, and the serve's reads,
    proved on a scratch database the run creates. The
    class stands only where ``GAMERIGHT_TEST_POSTGRES_DSN``
    names a reachable server; elsewhere it skips with
    the reason named, in the standing form."""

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

        cls._scratch = f"gr_read_test_{uuid.uuid4().hex[:12]}"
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
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        domainread.apply_read_layer(self.db)
        self._fixtures()

    def tearDown(self):
        self.db.close()

    # -- standing fixtures -------------------------------


    # -- the composition ---------------------------------

    def test_read_series_answers_the_samples_window(self):
        # The sibling series read (GR #1818, the truth
        # pass): the samples table's standing window,
        # answered in the journal series' shape — the
        # rows inside the window in their order, the
        # frame standing when the window stands empty.
        import time

        now = time.time()
        ins = ("INSERT INTO samples (at, viewers, desks, workers, users)"
               " VALUES (to_timestamp(%s), %s, %s, %s, %s)")
        self.db.execute(ins, (now - 900, 1, 5, 6, 1))
        self.db.execute(ins, (now - 300, 1, 1, 2, 1))
        self.db.execute(ins, (now - 60, 2, 2, 3, 2))
        self.db.commit()
        series = domainread.read_series(self.db, now)
        self.assertEqual([p["workers"] for p in series["pts"]], [2, 3])
        self.assertEqual([p["desks"] for p in series["pts"]], [1, 2])
        self.assertEqual(series["t0"], series["pts"][0]["t"])
        self.assertEqual(series["t1"], series["pts"][-1]["t"])
        empty = domainread.read_series(self.db, now - 100000)
        self.assertEqual(empty["pts"], [])
        self.assertLess(empty["t0"], empty["t1"])


    # -- the noticing (GR #1822) --------------------------


    # -- the prepared state and its refresh ---------------

    def _refresher(self):
        import psycopg

        conn = psycopg.connect(self.dsn)
        refresher = domainread.PresentationRefresher(conn)
        refresher.listen()
        self.addCleanup(conn.close)
        return refresher

    def _await_refresh(self, refresher):
        record = None
        for _ in range(50):
            refresher.poll(timeout=0.2)
            record = refresher.refresh_pending()
            if record is not None:
                return record
        self.fail("no notification refreshed the prepared state")


    # -- the work records panel ---------------------------

    def _worker_event(self, kind, at, **kw):
        return make_event(
            kind, occurred_at=at, observed_at=at, provenance="observed",
            source_key=f"test:{kind}:{at}", source_record={},
            ingress="surfacemonitor", **kw)


    # -- the census and the verdict ------------------------


    # -- the stamp's carriage and the quiet's ground (GR #1931) --

    def _seat_worker(self, name, current_item=""):
        worker = self.db.execute(
            "INSERT INTO workers (name, kind, parent_id, current_item)"
            " VALUES (%s, 'seat', %s, %s) RETURNING id",
            (name, self.desk, current_item),
        ).fetchone()[0]
        self.db.commit()
        return worker

    def _version(self, worker):
        return self.db.execute(
            "SELECT lower(sys_period) FROM workers WHERE id = %s",
            (worker,)).fetchone()[0]

    def _last_movement(self, worker):
        return self.db.execute(
            "SELECT last_movement FROM standing_worker_movements"
            " WHERE worker_id = %s", (worker,)).fetchone()[0]

    def _quiet(self, worker):
        return self.db.execute(
            "SELECT quiet_kind, quiet_object FROM standing_workers"
            " WHERE id = %s", (worker,)).fetchone()

    def _pull_request(self, number, worker=None, checks="{}",
                      state="open"):
        pr = self.db.execute(
            "INSERT INTO pull_requests (repository_id, number, title,"
            " state, worker_id, checks) VALUES (%s, %s, 'the work',"
            " %s, %s, %s::jsonb) RETURNING id",
            (self.repo, number, state, worker, checks),
        ).fetchone()[0]
        self.db.commit()
        return pr
