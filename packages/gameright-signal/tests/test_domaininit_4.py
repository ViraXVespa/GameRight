from __future__ import annotations
from domaininitkit import *  # noqa: F401,F403
import os
import unittest
from gameright.signal import domaininit  # noqa: E402
from domaininitkit import CLAIMANT, DOCUMENTS, DSN_ENV, FixtureFetcher, REPO
from test_domaininit_5 import DomainInitPostgres_part2
from test_domaininit_6 import DomainInitPostgres_part3
from test_domaininit_11 import DomainInitPostgres_part4


@unittest.skipUnless(os.environ.get(DSN_ENV),
                     f"{DSN_ENV} is not set — no Postgres server "
                     "stands for this proof")
class DomainInitPostgresTests(unittest.TestCase, DomainInitPostgres_part2, DomainInitPostgres_part3, DomainInitPostgres_part4):
    """Initialization over a real Postgres server, in
    the domain write tests' standing form: the class
    stands only where the DSN names a reachable server
    the run may create a scratch database on."""

    @classmethod
    def setUpClass(cls):
        try:
            import psycopg
            from psycopg import conninfo
        except ImportError:
            raise unittest.SkipTest(
                "psycopg is not installed — the postgres extra "
                "is the cure")
        dsn = os.environ[DSN_ENV]
        try:
            maint = psycopg.connect(dsn, connect_timeout=5,
                                     autocommit=True)
        except Exception as exc:
            raise unittest.SkipTest(
                f"the named Postgres server does not answer: {exc}")
        import uuid

        cls._scratch = f"gr_init_test_{uuid.uuid4().hex[:12]}"
        create = psycopg.sql.SQL("CREATE DATABASE {}")
        maint.execute(create.format(psycopg.sql.Identifier(cls._scratch)))
        maint.close()
        cls._maint_dsn = dsn
        cls.dsn = conninfo.make_conninfo(dsn, dbname=cls._scratch)

    @classmethod
    def tearDownClass(cls):
        import psycopg

        maint = psycopg.connect(cls._maint_dsn, connect_timeout=5,
                                 autocommit=True)
        maint.execute(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity"
            " WHERE datname = %s", (cls._scratch,))
        drop = psycopg.sql.SQL("DROP DATABASE IF EXISTS {}")
        maint.execute(drop.format(psycopg.sql.Identifier(cls._scratch)))
        maint.close()

    def setUp(self):
        import psycopg

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()

    def tearDown(self):
        self.db.close()

    def _one(self, sql, params=()):
        return self.db.execute(sql, params).fetchone()

    def test_initialize_from_the_pull_alone(self):
        fetcher = FixtureFetcher(page_size=2)
        manifest = domaininit.initialize(self.db, REPO, fetcher)
        self.assertEqual(manifest["act"], "initialized")
        self.assertTrue(manifest["reconciliation"]["reconciled"])
        landed = manifest["landed"]
        # The corpus's own totals, reconciled by the
        # stated rule: 3 plain issues as issue rows, the
        # one pull request as a pull_requests row — and
        # standing in issues too, where its comments'
        # deliveries upserted it, as the live path
        # stands it.
        self.assertEqual(landed["issues_rows"], 4)
        self.assertEqual(landed["pull_requests_rows"], 1)
        self.assertEqual(landed["label_rows"], 6)
        self.assertEqual(landed["comments_without_issue"], 0)
        # The fixture's claim sequence, judged by the one
        # derivation: the first comment carries a §4.1
        # claim record, which on a comment board IS a
        # take — it stands, holder the record's claimant.
        # The marker-form takes that follow name other
        # claimants against the live hold and change
        # nothing; the releases name the author, not the
        # holder, and release nothing. The claim stands,
        # at the record's own moment.
        self.assertEqual(landed["claims_standing"], 1)
        row = self._one(
            "SELECT w.name, i.claimed_at FROM issues i"
            " JOIN workers w ON w.id = i.claimed_by"
            " WHERE i.number = 952")
        self.assertEqual(row[0], CLAIMANT)
        self.assertEqual(row[1].strftime("%Y-%m-%dT%H:%M:%SZ"),
                         "2026-12-17T11:47:58Z")
        # States and labels stand as the records state
        # them.
        self.assertEqual(
            self._one("SELECT state FROM issues WHERE number = 1765")[0],
            "open")
        self.assertEqual(
            self._one("SELECT state FROM pull_requests"
                      " WHERE number = 1718")[0], "closed")
        # The design documents landed with the corpus
        # (GR #1883): the set the status read names,
        # standing in the view it draws from, bodies
        # and shas as the pull read them.
        self.assertEqual(landed["documents_landed"], 3)
        self.assertEqual(landed["documents_rows"], 3)
        self.assertEqual(landed["documents_absent"], [])
        domaininit.apply_read_layer_or_refuse(self.db)
        rows = self.db.execute(
            "SELECT path, body, sha FROM standing_status_documents"
            " WHERE repo_owner = 'ViraXVespa'"
            " AND repo_name = 'GameRight' ORDER BY path").fetchall()
        self.assertEqual(
            [(r[0], r[1], r[2]) for r in rows],
            [(path, DOCUMENTS[path]["body"], DOCUMENTS[path]["sha"])
             for path in sorted(DOCUMENTS)])

    def test_the_documents_stand_in_the_status_view(self):
        """The population's documents, read back through
        the view the packet's db read draws from (GR
        #1883's acceptance form): the set whole, bodies
        and shas as the pull read them."""
        domaininit.initialize(self.db, REPO, FixtureFetcher())
        domaininit.apply_read_layer_or_refuse(self.db)
        rows = self.db.execute(
            "SELECT path, body, sha FROM standing_status_documents"
            " WHERE repo_owner = 'ViraXVespa'"
            " AND repo_name = 'GameRight' ORDER BY path").fetchall()
        self.assertEqual(
            [(r[0], r[1], r[2]) for r in rows],
            [(path, DOCUMENTS[path]["body"], DOCUMENTS[path]["sha"])
             for path in sorted(DOCUMENTS)])

    def test_an_absent_document_lands_no_row(self):
        """A repository the platform positively states
        carries no design/routes.yaml (GR #1883): the
        pull lands the documents it read, names the
        absent one in its counts, and the view carries
        no row for it — the read's omission form, not
        an empty document standing in its place."""
        documents = {path: form for path, form in DOCUMENTS.items()
                     if path != "design/routes.yaml"}
        manifest = domaininit.initialize(
            self.db, REPO, FixtureFetcher(documents=documents))
        landed = manifest["landed"]
        self.assertEqual(landed["documents_landed"], 2)
        self.assertEqual(landed["documents_rows"], 2)
        self.assertEqual(landed["documents_absent"],
                         ["design/routes.yaml"])
        domaininit.apply_read_layer_or_refuse(self.db)
        paths = [r[0] for r in self.db.execute(
            "SELECT path FROM standing_status_documents"
            " ORDER BY path").fetchall()]
        self.assertNotIn("design/routes.yaml", paths)

    def test_a_standing_server_is_not_repulled_at_a_start(self):
        domaininit.initialize(self.db, REPO, FixtureFetcher())
        fetcher = FixtureFetcher()
        manifest = domaininit.initialize(self.db, REPO, fetcher)
        self.assertEqual(manifest["act"], "already-populated")
        self.assertEqual(manifest["issues_rows"], 4)
        self.assertEqual(fetcher.requests, [])
