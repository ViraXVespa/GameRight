from __future__ import annotations
from domaininitkit import *  # noqa: F401,F403
import io
import json
import os
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock
from gameright.signal import domaininit  # noqa: E402
from domaininitkit import DSN_ENV, FixtureFetcher, REPO
from test_domaininit_8 import SetupActPostgres_part2


class SetupActPostgresTests(unittest.TestCase, SetupActPostgres_part2):
    """The setup act's initialization (GR #1834): the
    serve's startup reduced to the Author's sentence —
    the serve polls the state, its steps are done, the
    page is ready — with the schema and the corpus
    carried by the setup act, where they belong. The
    specimens: setup names the initialization as the
    stand-up's remaining setup step where the
    deployment declares the domain layer, and stands
    none of it itself; setup refuses the declaration
    where the deployment's database is not Postgres,
    before anything is laid down; setup without the
    declaration initializes nothing; the operator's
    populate performs the act whole on the domain
    layer's own database, and meets a journal-opened
    database with the read layer's plain refusal; and
    a serve start over an uninitialized database
    stands nothing — no schema, no read layer, no
    pull — the uninitialized state being the setup
    act's unfinished business, never the serve's to
    finish."""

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

        cls._scratch = f"gr_setup_test_{uuid.uuid4().hex[:12]}"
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
        import tempfile

        self._root = tempfile.mkdtemp(prefix="gr-1834-setup-")

    def tearDown(self):
        self.db.close()

    def _one(self, sql, params=()):
        return self.db.execute(sql, params).fetchone()

    def _domain_tables_standing(self) -> int:
        return self._one(
            "SELECT count(*) FROM information_schema.tables"
            " WHERE table_schema = 'public'"
            " AND table_name IN ('issues', 'pull_requests',"
            " 'presentation_refreshes')")[0]

    def test_setup_names_the_initialization_and_stands_none_of_it(self):
        from gameright.signal import setup as setup_mod

        found = setup_mod.run_setup(
            self._root, [REPO], ["muse"],
            journal_backend="postgres", journal_dsn=self.dsn,
            domain_init=True)
        self.assertEqual(found.status, "PASS")
        self.assertTrue(found.fields["domain_init"])
        text = "\n".join(found.lines)
        # The stand-up names the act as its remaining
        # setup step, the operator's populate command
        # its performer — and setup itself stands no
        # schema, no corpus, no read layer: the whole
        # initialization stands on the setup act's side
        # of the line, none of it in setup's own writes
        # and none in any serve start.
        self.assertIn("signal populate --deployment", text)
        self.assertEqual(self._domain_tables_standing(), 0)
        config = json.loads(
            (Path(self._root) / "deployment.json")
            .read_text(encoding="utf-8"))
        self.assertTrue(config["domain_init"])
        # The declaration's key form (GR #1837, census
        # A1/A2): the deployment's database stands under
        # "domain", no journal is declared beside it, and
        # the report names the database as the domain's.
        self.assertEqual(config["domain"], self.dsn)
        self.assertNotIn("journal", config)
        self.assertIn("  domain:", text)
        self.assertNotIn("  journal:", text)

    def test_populate_refuses_the_read_layer_on_a_journal_opened_database(self):
        from gameright.core import cli
        from gameright.signal.journal import open_journal

        # A journal has opened this database: its
        # projection stands as tables under the read
        # layer's view names (GR #1769's one-schema
        # collision). The population lands; the read
        # layer's standing is refused in plain words,
        # never as the driver's raw error.
        journal = open_journal(self.dsn)
        journal.close()
        fetcher = FixtureFetcher()
        with mock.patch.object(
            domaininit, "GhCorpusFetcher", lambda: fetcher
        ):
            out = io.StringIO()
            with redirect_stdout(out):
                code = cli.main(["signal", "populate", "--repo", REPO,
                                 "--dsn", self.dsn])
        self.assertEqual(code, 1)
        text = out.getvalue()
        self.assertIn("the read layer cannot stand on this database",
                      text)
        self.assertIn("RESULT FAIL", text)
        # The refusal's precision: the corpus stands
        # landed, as the refusal states.
        self.assertEqual(
            self._one("SELECT count(*) FROM issues")[0], 4)

    def test_setup_refuses_the_declaration_on_a_non_postgres_database(self):
        from gameright.signal import setup as setup_mod

        found = setup_mod.run_setup(
            self._root, [REPO], ["muse"],
            journal_backend="sqlite", domain_init=True)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["reason"],
                         "domain_init on a non-Postgres deployment")
        # The refusal stands before anything is laid
        # down: no deployment stands at the root.
        self.assertFalse(
            (Path(self._root) / "deployment.json").exists())

    def test_setup_without_the_declaration_initializes_nothing(self):
        from gameright.signal import setup as setup_mod

        found = setup_mod.run_setup(
            self._root, [REPO], ["muse"],
            journal_backend="postgres", journal_dsn=self.dsn)
        self.assertEqual(found.status, "PASS")
        self.assertFalse(found.fields["domain_init"])
        self.assertEqual(self._domain_tables_standing(), 0)
        # A journal deployment's key form stands as it
        # stood (GR #1837): its journal reference under
        # "journal", and no domain database declared.
        config = json.loads(
            (Path(self._root) / "deployment.json")
            .read_text(encoding="utf-8"))
        self.assertEqual(config["journal"], self.dsn)
        self.assertNotIn("domain", config)
