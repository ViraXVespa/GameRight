from __future__ import annotations
from domainschemakit import *  # noqa: F401,F403
import os
import unittest
from gameright.signal import domainschema  # noqa: E402
from domainschemakit import DSN_ENV
from test_domainschema_3 import DomainSchemaPostgres_part2
from test_domainschema_4 import DomainSchemaPostgres_part3
from test_domainschema_5 import DomainSchemaPostgres_part4
from test_domainschema_6 import DomainSchemaPostgres_part5


class DomainSchemaPostgresTests(unittest.TestCase, DomainSchemaPostgres_part2, DomainSchemaPostgres_part3, DomainSchemaPostgres_part4, DomainSchemaPostgres_part5):
    """The domain schema over a real Postgres server:
    the constraint and trigger behaviour only that
    backend can prove. The class stands only where
    ``GAMERIGHT_TEST_POSTGRES_DSN`` names a reachable
    server the run may create a scratch database on;
    elsewhere it skips with the reason named, in the
    journal tests' standing form."""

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

        cls._scratch = f"gr_domain_test_{uuid.uuid4().hex[:12]}"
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

        from gameright.doc.designdb import schema as design_schema
        from gameright.doc.designdb import stateschema

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.execute("DROP SCHEMA IF EXISTS design CASCADE")
        self.db.execute("DROP SCHEMA IF EXISTS state CASCADE")
        self.db.commit()
        domainschema.apply_schema(self.db)
        # The read layer's composed views read the
        # state schema's divergence tables (GR #3146):
        # the divergence families' own setUp form,
        # standing here since GR #3187's course found
        # this family's setUp short of it on the
        # pristine base.
        design_schema.apply(self.db)
        self.db.commit()
        stateschema.apply(self.db)
        self.db.commit()

    def tearDown(self):
        self.db.close()

    # -- small standing fixtures -------------------------

    def _worker(self, name="seat-a", parent=None):
        return self.db.execute(
            "INSERT INTO workers (name, parent_id) VALUES (%s, %s) RETURNING id",
            (name, parent),
        ).fetchone()[0]

    def _repo(self):
        return self.db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'GameRight') RETURNING id"
        ).fetchone()[0]

    def _issue(self, repo, number=1764):
        return self.db.execute(
            "INSERT INTO issues (repository_id, number, title)"
            " VALUES (%s, %s, 'the schema') RETURNING id",
            (repo, number),
        ).fetchone()[0]

    # -- the proofs ---------------------------------------

    def test_schema_stands_whole_and_restands(self):
        tables = {
            row[0]
            for row in self.db.execute(
                "SELECT tablename FROM pg_tables WHERE schemaname = 'public'"
            ).fetchall()
        }
        self.assertTrue(set(domainschema.TABLE_NAMES) <= tables)
        self.assertTrue(set(domainschema.HISTORY_TABLES) <= tables)
        views = {
            row[0]
            for row in self.db.execute(
                "SELECT viewname FROM pg_views WHERE schemaname = 'public'"
            ).fetchall()
        }
        self.assertIn("issue_claim", views)
        # An ensure against the standing schema re-states
        # the form and changes nothing that stands.
        domainschema.apply_schema(self.db)

    def test_a_died_worker_carries_its_exit_state_exactly(self):
        # The launcher's standing (GR #1822): a died row
        # carries its exit state, and the pair stands or
        # falls together — a death with no exit state,
        # and an exit state on a row that stands
        # otherwise, are both refused by the schema.
        died = self.db.execute(
            "INSERT INTO workers (name, standing, exit_state)"
            " VALUES ('seat-died', 'died', 'exit code 3') RETURNING id"
        ).fetchone()[0]
        self.db.commit()
        self.assertEqual(
            self.db.execute(
                "SELECT standing, exit_state FROM workers WHERE id = %s",
                (died,),
            ).fetchone(),
            ("died", "exit code 3"),
        )
        import psycopg

        with self.assertRaises(psycopg.errors.CheckViolation):
            self.db.execute(
                "INSERT INTO workers (name, standing)"
                " VALUES ('seat-died-bare', 'died')"
            )
        self.db.rollback()
        with self.assertRaises(psycopg.errors.CheckViolation):
            self.db.execute(
                "INSERT INTO workers (name, standing, exit_state)"
                " VALUES ('seat-open-stated', 'open', 'exit code 0')"
            )
        self.db.rollback()
        # The twin carries the column the live row does.
        self.db.execute(
            "UPDATE workers SET current_item = 'x' WHERE id = %s", (died,)
        )
        self.db.commit()
        self.assertEqual(
            self.db.execute(
                "SELECT exit_state FROM workers_history WHERE id = %s",
                (died,),
            ).fetchone(),
            ("exit code 3",),
        )

    def test_a_standing_schema_gains_the_died_form(self):
        # The carried-forward standing: a workers table
        # stood by the earlier build's form (the two-value
        # standing check, no exit-state column) gains the
        # died form from the ensure alone, and a second
        # ensure changes nothing that stands.
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.execute(
            "CREATE TABLE workers ("
            " id BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,"
            " name TEXT NOT NULL,"
            " kind TEXT NOT NULL DEFAULT '',"
            " standing TEXT NOT NULL DEFAULT 'open',"
            " current_item TEXT,"
            " parent_id BIGINT REFERENCES workers(id),"
            " level INTEGER NOT NULL DEFAULT 0,"
            " sys_period tstzrange NOT NULL"
            " DEFAULT tstzrange(clock_timestamp(), NULL, '[)'),"
            " CHECK (standing IN ('open', 'finished')),"
            " CHECK (parent_id IS NULL OR parent_id <> id))"
        )
        self.db.execute(
            "INSERT INTO workers (name) VALUES ('seat-standing')")
        self.db.commit()
        domainschema.apply_schema(self.db)
        self.db.execute(
            "INSERT INTO workers (name, standing, exit_state)"
            " VALUES ('seat-died', 'died', 'signal 9 (SIGKILL)')")
        self.assertEqual(
            self.db.execute(
                "SELECT count(*) FROM workers WHERE standing = 'died'"
            ).fetchone()[0],
            1,
        )
        domainschema.apply_schema(self.db)
        self.assertEqual(
            self.db.execute(
                "SELECT count(*) FROM workers WHERE standing = 'died'"
            ).fetchone()[0],
            1,
        )
