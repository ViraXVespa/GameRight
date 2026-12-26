from __future__ import annotations
from setuppublishkit import *  # noqa: F401,F403
import os
import tempfile
import unittest
from pathlib import Path
from gameright.signal.setup import load_deployment, run_setup  # noqa: E402
from setuppublishkit import R

DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"


class SetupDeclarationsPostgresTests(unittest.TestCase):
    """The deployment record's own declarations, over the
    domain stand-up (GR #2037): display_tz and
    flag_receiver stand in deployment.json under role
    defaults until the deployment declares its own, and
    the default first agent is the role. The class stands
    only where the suite's DSN gate names a reachable
    Postgres server; elsewhere it skips with the reason
    named, in the suite's standing gated form. (The
    journal stand-up this family stood beside archived
    with its stores.)"""

    @classmethod
    def setUpClass(cls):
        dsn = os.environ.get(DSN_ENV)
        if not dsn:
            raise unittest.SkipTest(
                f"{DSN_ENV} is not set — no Postgres server "
                "stands for this proof")
        try:
            import psycopg
            from psycopg import conninfo
        except ImportError:
            raise unittest.SkipTest(
                "psycopg is not installed — the postgres "
                "extra is the cure")
        try:
            maint = psycopg.connect(dsn, connect_timeout=5,
                                    autocommit=True)
        except Exception as exc:
            raise unittest.SkipTest(
                f"the named Postgres server does not answer: {exc}")
        import uuid

        cls._scratch = f"gr_setup_decl_{uuid.uuid4().hex[:12]}"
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
        self._tmpdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmpdir.name)

    def tearDown(self):
        self._tmpdir.cleanup()

    def test_setup_writes_the_deployment_declarations(self):
        # The deployment's own declarations (the house-ism sweep's
        # cure, #951): display_tz and flag_receiver stand in
        # deployment.json under role defaults until the deployment
        # declares its own, and the default first agent is the role.
        root = self.tmp_path / "deployment"
        found = run_setup(str(root), [R], [],
                          journal_dsn=self.dsn, domain_init=True)
        assert found.fields["agents"] == ["orchestrator"]
        config = load_deployment(str(root))
        assert config["display_tz"] == "UTC" and config["flag_receiver"] == "flag-desk"
        root2 = self.tmp_path / "deployment2"
        run_setup(str(root2), [R], ["ops"], display_tz="America/Chicago", flag_receiver="review-desk",
                  journal_dsn=self.dsn, domain_init=True)
        config2 = load_deployment(str(root2))
        assert config2["display_tz"] == "America/Chicago"
        assert config2["flag_receiver"] == "review-desk"
