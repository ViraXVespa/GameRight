from __future__ import annotations

import os
import unittest

DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"


class EnrollmentGrainPostgresTests(unittest.TestCase):
    """The enrolment record's per-instance grain
    (rebuild Step 6a, GR #2986): the record keys on
    the registry row, the standing derivation reads
    the registry's revocation stamp, and one
    instance's expiry idles no other. The class
    stands only where ``GAMERIGHT_TEST_POSTGRES_DSN``
    names a reachable server the run may create a
    scratch database on; elsewhere it skips with the
    reason named, in the standing form."""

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

        cls._scratch = f"gr_grain_test_{uuid.uuid4().hex[:12]}"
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

        from gameright.signal import domainread, domainschema

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        domainread.apply_read_layer(self.db)
        self._plant()

    def tearDown(self):
        self.db.close()

    # -- the planted population --------------------

    def _plant(self):
        cur = self.db.cursor()
        plant = (
            "INSERT INTO surfaces (key, shape, desk, credential,"
            " type_id, display_name, login, verifier_hash, host)"
            " VALUES (%s, %s, %s, 'github-device',"
            " (SELECT id FROM surface_types WHERE name = %s),"
            " %s, 'ViraXVespa', %s, %s)")
        cur.execute(plant, ("muse-one", "local", "Muse", "muse",
                            "Muse One", "a" * 64, None))
        cur.execute(plant, ("muse-two", "local", "Muse", "muse",
                            "Muse Two", "b" * 64, None))
        cur.execute(plant, ("host-one", "cloud", "Grok Bot", "grok-bot",
                            "Host One", "c" * 64, None))
        cur.execute(plant, ("persona-one", "persona", "Refactorer",
                            "persona", "Persona One", None, "host-one"))
        cur.execute(
            "INSERT INTO surfaces (key, shape, desk, credential,"
            " display_name) VALUES ('deployment-laptop', 'local',"
            " 'Signal Deployment', 'github-device',"
            " 'Deployment Laptop')")
        for surface, standing in (
                ("muse-one", "enrolled"), ("muse-one", "renewed"),
                ("muse-two", "enrolled"), ("muse-two", "expired"),
                ("host-one", "enrolled"), ("persona-one", "enrolled")):
            cur.execute(
                "INSERT INTO surface_enrolments"
                " (surface, standing, at, source, source_key)"
                " VALUES (%s, %s, now(), 'surface-store', %s)",
                (surface, standing, f"grain:{surface}:{standing}"))
        self.db.commit()

    def _standings(self):
        cur = self.db.execute(
            "SELECT surface, standing FROM standing_surface_enrolments")
        return dict(cur.fetchall())

    # -- the proof ---------------------------------

    def test_expiry_idles_no_other_instance(self):
        standings = self._standings()
        self.assertEqual(standings["muse-two"], "expired")
        self.assertEqual(standings["muse-one"], "renewed")

    def test_enrolment_refuses_a_surface_off_the_registry(self):
        import psycopg

        with self.assertRaises(psycopg.errors.ForeignKeyViolation):
            with self.db.transaction():
                self.db.execute(
                    "INSERT INTO surface_enrolments"
                    " (surface, standing, at, source, source_key)"
                    " VALUES ('no-such-surface', 'enrolled', now(),"
                    " 'registry', 'grain:bogus')")

    def test_revocation_stamps_through_the_host(self):
        self.db.execute(
            "UPDATE surfaces SET revoked_at = now()"
            " WHERE key = 'host-one'")
        self.db.commit()
        standings = self._standings()
        self.assertEqual(standings["host-one"], "revoked")
        self.assertEqual(standings["persona-one"], "revoked")
        self.assertEqual(standings["muse-one"], "renewed")
        self.db.execute(
            "UPDATE surfaces SET revoked_at = NULL"
            " WHERE key = 'host-one'")
        self.db.commit()
        standings = self._standings()
        self.assertEqual(standings["host-one"], "enrolled")
        self.assertEqual(standings["persona-one"], "enrolled")

    def test_deployment_kind_stands_and_types_its_instance(self):
        from gameright.signal.domainschema import (
            migrations_enrollment_grain as migration)

        for statement in migration.STATEMENTS:
            self.db.execute(statement)
        self.db.commit()
        row = self.db.execute(
            "SELECT t.name FROM surfaces s"
            " JOIN surface_types t ON t.id = s.type_id"
            " WHERE s.key = 'deployment-laptop'").fetchone()
        self.assertEqual(row[0], "deployment")


if __name__ == "__main__":
    unittest.main()
