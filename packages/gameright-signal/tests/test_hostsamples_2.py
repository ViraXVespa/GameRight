"""The host-load series over a real Postgres server
(GR #2788): the table stands by the schema's own
apply, the sampler writes its rows against the
standing workers the layer carries, and the per-day
read returns its figures over real rows — including
the boot stamp changing across a replacement inside
the series. The class stands only where
``GAMERIGHT_TEST_POSTGRES_DSN`` names a reachable
server the run may create a scratch database on;
elsewhere it skips with the reason named, in the
schema tests' standing form.
"""
from __future__ import annotations
from domainschemakit import *  # noqa: F401,F403
import os
import tempfile
import unittest
from pathlib import Path
from gameright.signal import domainschema, hostsamples  # noqa: E402
from domainschemakit import DSN_ENV


class HostSamplesPostgresTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        dsn = os.environ.get(DSN_ENV)
        if not dsn:
            raise unittest.SkipTest(
                f"{DSN_ENV} is not set — no Postgres server"
                " stands for this proof")
        try:
            import psycopg
            from psycopg import conninfo
        except ImportError:
            raise unittest.SkipTest(
                "psycopg is not installed — the postgres"
                " extra is the cure")
        try:
            maint = psycopg.connect(
                dsn, connect_timeout=5, autocommit=True)
        except Exception as exc:
            raise unittest.SkipTest(
                f"the named Postgres server does not"
                f" answer: {exc}")
        import uuid

        cls._scratch = f"gr_host_test_{uuid.uuid4().hex[:12]}"
        create = psycopg.sql.SQL("CREATE DATABASE {}")
        maint.execute(create.format(
            psycopg.sql.Identifier(cls._scratch)))
        maint.close()
        cls._maint_dsn = dsn
        cls.dsn = conninfo.make_conninfo(
            dsn, dbname=cls._scratch)

    @classmethod
    def tearDownClass(cls):
        import psycopg

        maint = psycopg.connect(
            cls._maint_dsn, connect_timeout=5,
            autocommit=True)
        maint.execute(
            "SELECT pg_terminate_backend(pid)"
            " FROM pg_stat_activity WHERE datname = %s",
            (cls._scratch,))
        drop = psycopg.sql.SQL("DROP DATABASE IF EXISTS {}")
        maint.execute(drop.format(
            psycopg.sql.Identifier(cls._scratch)))
        maint.close()

    def setUp(self):
        import psycopg

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)

    def tearDown(self):
        self.db.close()

    def _worker(self, name):
        self.db.execute(
            "INSERT INTO workers (name) VALUES (%s)",
            (name,))
        self.db.commit()

    def _sample_files(self, folder, loads, boot):
        load = Path(folder) / "loadavg"
        boot_file = Path(folder) / "boot_id"
        load.write_text(
            f"{loads[0]} {loads[1]} {loads[2]} 1/100 999\n")
        boot_file.write_text(f"{boot}\n")
        return load, boot_file

    def test_the_sampler_writes_against_the_standing_workers(self):
        self._worker("seat-a")
        self._worker("seat-b")
        with tempfile.TemporaryDirectory() as folder:
            load, boot = self._sample_files(
                folder, (4.0, 3.0, 2.0), "boot-a")
            sample = hostsamples.sample_once(
                self.db, host="vm", loadavg_path=load,
                boot_id_path=boot)
        self.assertEqual(sample["workers_standing"], 2)
        rows = hostsamples.read_series(self.db, host="vm")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["boot"], "boot-a")
        self.assertEqual(rows[0]["load15"], 2.0)
        (read,) = hostsamples.day_reads(rows)
        self.assertEqual(read["samples"], 1)
        self.assertEqual(read["workers_median"], 2)

    def test_the_boot_stamp_change_stands_in_the_series(self):
        with tempfile.TemporaryDirectory() as folder:
            for boot in ("boot-a", "boot-b"):
                load, boot_file = self._sample_files(
                    folder, (1.0, 1.0, 1.0), boot)
                hostsamples.sample_once(
                    self.db, host="vm", loadavg_path=load,
                    boot_id_path=boot_file)
        rows = hostsamples.read_series(self.db, host="vm")
        self.assertEqual(
            [row["boot"] for row in rows],
            ["boot-a", "boot-b"])
        (read,) = hostsamples.day_reads(rows)
        self.assertEqual(read["boots"], 2)


if __name__ == "__main__":
    unittest.main()
