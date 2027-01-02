from __future__ import annotations
from domainingresskit import *  # noqa: F401,F403
import os
import unittest
from gameright.signal import domainingress, domainschema  # noqa: E402
from domainingresskit import DSN_ENV, SECRET


class IngressPostgresTests(unittest.TestCase):
    """The route over a real Postgres server, in the
    domain tests' standing form: the class stands only
    where ``GAMERIGHT_TEST_POSTGRES_DSN`` names a
    reachable server the run may create a scratch
    database on; elsewhere it skips with the reason
    named."""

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

        cls._scratch = f"gr_ingress_test_{uuid.uuid4().hex[:12]}"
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
        self.route = domainingress.AuthorIngress(self.db)

    def tearDown(self):
        self.db.close()

    def _rows(self):
        return self.db.execute(
            "SELECT id, source_ref, body, flags FROM sanitized_texts"
            " ORDER BY id"
        ).fetchall()

    # -- the write --

    def test_receive_stores_the_processed_row(self):
        receipt = self.route.receive("journal:101", "the run crashed 🤦")
        self.assertEqual(receipt.writes, ("sanitized_text.insert",))
        rows = self._rows()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][0], receipt.row_id)
        self.assertEqual(rows[0][1], "journal:101")
        self.assertEqual(rows[0][2], "the run crashed 🤦")
        self.assertEqual(rows[0][3], ["facepalm"])

    def test_receive_fires_a_key_notice_at_commit(self):
        import psycopg

        listener = psycopg.connect(self.dsn, autocommit=True)
        try:
            listener.execute(
                f"LISTEN {domainingress.DOMAIN_CHANNEL}")
            self.route.receive("journal:102", "a plain note")
            notices = list(listener.notifies(timeout=5))
            self.assertEqual(len(notices), 1)
            self.assertEqual(
                notices[0].payload,
                '{"id":1,"key":"journal:102","table":"sanitized_texts"}')
        finally:
            listener.close()

    def test_receive_lands_the_flag_the_gist_drops(self):
        # The ruling at the route level (GR #2422): the
        # flag check reads the input, so a 🤦 standing
        # in a sentence the gist drops lands facepalm
        # on the row while the stored body — the gist's
        # line — carries no 🤦.
        raw = " ".join(
            f"Filler sentence {n} stands here." for n in range(20))
        raw += " The crash was something else entirely 🤦"
        receipt = self.route.receive("journal:103b", raw)
        self.assertEqual(receipt.flags, ("facepalm",))
        rows = self._rows()
        self.assertEqual(len(rows), 1)
        self.assertNotIn("🤦", rows[0][2])
        self.assertEqual(rows[0][3], ["facepalm"])
        self.assertLessEqual(
            len(rows[0][2].split()), domainingress.GIST_WORD_CAP)

    def test_credential_never_reaches_the_stored_body(self):
        receipt = self.route.receive(
            "journal:103", f"watch the log, it printed {SECRET} again")
        self.assertEqual(receipt.screened, ("token-shape",))
        rows = self._rows()
        self.assertNotIn(SECRET, rows[0][2])
        self.assertNotIn(SECRET, str(rows))

    def test_redelivery_writes_no_second_row(self):
        first = self.route.receive("journal:104", "same entry 🤦")
        second = self.route.receive("journal:104", "same entry 🤦")
        self.assertEqual(second.writes, ())
        self.assertEqual(second.row_id, first.row_id)
        self.assertEqual(second.flags, ("facepalm",))
        self.assertEqual(len(self._rows()), 1)

    # -- the display read --

    def test_display_is_absent_while_no_period_stands_open(self):
        # No open period states no start (GR #3212):
        # the read returns nothing — off means absent.
        self.route.receive("journal:105", "for the viewers 🤦")
        self.assertEqual(domainingress.display_texts(self.db), [])

    def test_display_reads_the_rows_at_or_after_the_periods_start(self):
        self.route.receive("journal:106", "first note")
        self.route.receive("journal:107", "second note 🤦")
        starts = {
            row[0]: row[1] for row in self.db.execute(
                "SELECT source_ref, created_at FROM sanitized_texts"
            ).fetchall()}
        shown = domainingress.display_texts(
            self.db, livestream_since=starts["journal:106"])
        self.assertEqual(
            [row["source_ref"] for row in shown],
            ["journal:107", "journal:106"])
        self.assertEqual(shown[0]["flags"], ["facepalm"])
        self.assertEqual(shown[1]["flags"], [])
        # The bound is the period's start itself: a
        # text standing before it does not stand in
        # the carrying.
        shown = domainingress.display_texts(
            self.db, livestream_since=starts["journal:107"])
        self.assertEqual(
            [row["source_ref"] for row in shown], ["journal:107"])

    def test_figures_accounting_counts_the_landed_flag(self):
        # The read layer's standing form over the same
        # table: the figures accounting is a count over
        # the rows carrying the value — this route's rows
        # are what it counts.
        from gameright.signal import domainread

        domainread.apply_read_layer(self.db)
        self.route.receive("journal:108", "one 🤦")
        self.route.receive("journal:109", "two 🤦 and plain")
        self.route.receive("journal:110", "no figure here")
        row = self.db.execute(
            "SELECT hits FROM standing_figures WHERE flag = 'facepalm'"
        ).fetchone()
        self.assertEqual(row[0], 2)


if __name__ == "__main__":
    unittest.main()
