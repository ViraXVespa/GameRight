from __future__ import annotations
from serverconfigkit import *  # noqa: F401,F403
import json
import os
import subprocess
import unittest
from serverconfigkit import DSN_ENV, RESTART_ENV
from test_serverconfig_1 import ServerConfigPostgres_part1


class ServerConfigPostgresTests(unittest.TestCase, ServerConfigPostgres_part1):
    """The server-administration leg over a real
    PostgreSQL server: the declared lines applied to a
    scratch database on the named server, the grant to
    a scratch role the class stands and drops. The
    class stands only where ``GAMERIGHT_TEST_POSTGRES_DSN``
    names a reachable server the run may spend; the
    restart specimens stand only where
    ``GAMERIGHT_TEST_POSTGRES_RESTART_ARGV`` names the
    route that restarts that server. Elsewhere the
    class skips with the reason named, in the standing
    form."""

    READER = "gr_serverconfig_reader"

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

        cls._scratch = f"gr_serverconfig_test_{uuid.uuid4().hex[:12]}"
        create = psycopg.sql.SQL("CREATE DATABASE {}")
        maint.execute(create.format(psycopg.sql.Identifier(cls._scratch)))
        maint.execute(
            "DROP ROLE IF EXISTS gr_serverconfig_reader")
        maint.execute("CREATE ROLE gr_serverconfig_reader LOGIN")
        maint.close()
        cls._maint_dsn = dsn
        cls._params = conninfo.conninfo_to_dict(dsn)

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
        maint.execute("DROP ROLE IF EXISTS gr_serverconfig_reader")
        maint.close()

    def _connect(self):
        import psycopg
        from psycopg import conninfo

        return psycopg.connect(
            conninfo.make_conninfo(**{**self._params, "dbname": self._scratch}),
            autocommit=True)

    def _restart_callable(self):
        argv = os.environ.get(RESTART_ENV, "")
        if not argv:
            return None

        def restart() -> None:
            completed = subprocess.run(
                json.loads(argv), capture_output=True, text=True, timeout=300)
            if completed.returncode != 0:
                raise RuntimeError(
                    f"the named restart route failed: {completed.stderr[:200]}")

        return restart
