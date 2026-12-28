from __future__ import annotations
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import (  # noqa: E402
    domainconsume, domainmonitor, domainpool, domainschema)
from gameright.signal.domainconn import (  # noqa: E402
    connection_name, name_connection)
from gameright.signal.domainread.conditions_sql_connections import (  # noqa: E402
    _CONNECTION_BOUNDS)
from gameright.signal.domainread.refresh import (  # noqa: E402
    PresentationRefresher)
from gameright.signal.publish.domain_serve import DomainServe  # noqa: E402
from gameright.signal.worktreepool import (  # noqa: E402
    PoolConfig, RepoPool)

DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"
DSN = os.environ.get(DSN_ENV, "")
REPO = "ViraXVespa/GameRight"

GIT_ENV = {
    **os.environ,
    "GIT_AUTHOR_NAME": "Connection Specimen",
    "GIT_AUTHOR_EMAIL": "connections@example.invalid",
    "GIT_COMMITTER_NAME": "Connection Specimen",
    "GIT_COMMITTER_EMAIL": "connections@example.invalid",
}


def _scratch_dsn() -> str:
    from urllib.parse import urlsplit, urlunsplit

    parts = urlsplit(DSN)
    return urlunsplit(parts._replace(path="/gr_connections_test1"))


def _git(*args, cwd):
    result = subprocess.run(
        ["git", *args], cwd=cwd, env=GIT_ENV,
        capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    return result


def _declared_consumer_names():
    """The declared population, read from the code's
    own declarations (GR #2486): every class defined
    in a domainconsume module that stands as a
    WakeReread consumer carrying a name. No hand-kept
    list stands here — a hand-kept census of this
    population drifted twice (the owner-notes and
    verification-assignment consumers landed and the
    list did not move), so the specimen discovers the
    declarations instead: a consumer landing enters
    this set in the act it lands, and a name declared
    without a bound, or a bound without a declaration,
    fails the specimen in the open."""
    import importlib
    import pkgutil

    from gameright.signal.domainconsume.notices import WakeReread

    names = set()
    for module_info in pkgutil.iter_modules(domainconsume.__path__):
        module = importlib.import_module(
            f"{domainconsume.__name__}.{module_info.name}")
        for value in vars(module).values():
            if (isinstance(value, type)
                    and value is not WakeReread
                    and issubclass(value, WakeReread)
                    and value.__module__ == module.__name__
                    and value.CONNECTION_NAME):
                names.add(value.CONNECTION_NAME)
    return names


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class ConnectionNamingPostgresTests(unittest.TestCase):
    """GR #1692's naming specimens: every standing
    connection the layer holds names itself through
    its application_name — the WakeReread consumers
    at their listen (both connections, under the
    name each class declares, and the declared names
    — discovered from the package's own declarations,
    never a hand-kept list (GR #2486) — are exactly
    the bound branch's consumer names),
    the pool at its cycle and never at a state read,
    the Monitor's sink at its assignment (and never
    over a name already standing), the serve at its
    connects, the refresher at its stand. The name
    is read back from the server's own activity, by
    an observing connection. Against one scratch
    database, in the domain suites' form."""

    _scratch = "gr_connections_test1"

    @classmethod
    def setUpClass(cls):
        import psycopg
        from psycopg import sql

        cls.dsn = _scratch_dsn()
        maint = psycopg.connect(DSN, autocommit=True)
        drop = sql.SQL("DROP DATABASE IF EXISTS {}")
        create = sql.SQL("CREATE DATABASE {}")
        maint.execute(drop.format(sql.Identifier(cls._scratch)))
        maint.execute(create.format(sql.Identifier(cls._scratch)))
        maint.close()

    @classmethod
    def tearDownClass(cls):
        import psycopg
        from psycopg import sql

        maint = psycopg.connect(DSN, autocommit=True)
        maint.execute(
            "SELECT pg_terminate_backend(pid) FROM"
            " pg_stat_activity WHERE datname = %s",
            (cls._scratch,))
        drop = sql.SQL("DROP DATABASE IF EXISTS {}")
        maint.execute(drop.format(sql.Identifier(cls._scratch)))
        maint.close()

    def setUp(self):
        import psycopg

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        self.observer = psycopg.connect(self.dsn, autocommit=True)
        self.addCleanup(self.observer.close)
        self.addCleanup(self.db.close)
        self._conns = []
        self.addCleanup(self._close_conns)

    def _close_conns(self):
        for conn in self._conns:
            try:
                conn.close()
            except Exception:
                pass
        self._conns = []

    def _connect(self, **kwargs):
        import psycopg

        conn = psycopg.connect(self.dsn, **kwargs)
        self._conns.append(conn)
        return conn

    def _server_name(self, conn):
        # The backend pid stands on the connection's
        # info, read without a statement of its own —
        # a statement would open a transaction the
        # refresher's autocommit stand refuses.
        pid = conn.info.backend_pid
        row = self.observer.execute(
            "SELECT application_name FROM pg_stat_activity"
            " WHERE pid = %s", (pid,)).fetchone()
        return row[0] if row else None

    # -- the naming act itself -------------------------

    def test_the_name_stands_visible_and_survives_rollback(self):
        conn = self._connect()
        name_connection(conn, "consumer-router")
        self.assertEqual(self._server_name(conn), "consumer-router")
        conn.rollback()
        self.assertEqual(self._server_name(conn), "consumer-router")
        self.assertEqual(connection_name(conn), "consumer-router")

    # -- the consumers ---------------------------------

    def test_a_consumer_names_both_connections_at_its_listen(self):
        listener = self._connect()
        acting = self._connect()
        consumer = domainconsume.BoardRouter(listener, acting)
        consumer.listen()
        self.assertEqual(self._server_name(listener), "consumer-router")
        self.assertEqual(self._server_name(acting), "consumer-router")

    def test_the_declared_names_are_the_bounds_consumer_names(self):
        declared = _declared_consumer_names()
        bounded = {name for name in _CONNECTION_BOUNDS
                   if name.startswith("consumer-")}
        self.assertEqual(declared, bounded)
        for name in ("monitor", "pool", "serve-write",
                     "serve-refresh", "serve-read"):
            self.assertIn(name, _CONNECTION_BOUNDS)

    # -- the pool --------------------------------------

    def test_the_pool_names_at_its_cycle_and_not_at_a_read(self):
        root = Path(tempfile.mkdtemp())
        self.addCleanup(
            lambda: __import__("shutil").rmtree(root, True))
        origin = root / "origin.git"
        clone = root / "GameRight"
        seed = root / "seed"
        _git("init", "--bare", str(origin), cwd=root)
        _git("init", "-b", "main", str(seed), cwd=root)
        (seed / "README.md").write_text("specimen\n")
        _git("add", "README.md", cwd=seed)
        _git("commit", "-m", "seed", cwd=seed)
        _git("push", str(origin), "main", cwd=seed)
        _git("clone", str(origin), str(clone), cwd=root)
        config = PoolConfig(repos={
            REPO: RepoPool(repo=REPO, clone=str(clone),
                           pool_root=str(root / "worktrees"),
                           size=0)})
        conn = self._connect()
        pool = domainpool.DomainPool(config, conn)
        pool.state(REPO)
        self.assertEqual(self._server_name(conn), "")
        pool.cycle(REPO, time.time())
        self.assertEqual(self._server_name(conn), "pool")

    # -- the Monitor's sink ----------------------------

    def test_the_sink_names_an_unnamed_connection_only(self):
        conn = self._connect()
        domainmonitor.DomainSurfaceSink(conn)
        self.assertEqual(self._server_name(conn), "monitor")
        named = self._connect(application_name="serve-write")
        domainmonitor.DomainSurfaceSink(named)
        self.assertEqual(self._server_name(named), "serve-write")

    # -- the serve and its refresher -------------------

    def test_the_serve_names_its_connections_at_their_birth(self):
        serve = DomainServe(self.dsn)
        self._conns.append(serve._write_db)
        self.assertEqual(self._server_name(serve._write_db),
                         "serve-write")
        read = serve._connect()
        self._conns.append(read)
        self.assertEqual(self._server_name(read), "serve-read")
        # The refresher's ear is the unbounded caller
        # (GR #1642): a bounded read connection
        # carries its bound statement in an open
        # transaction, and the refresher's autocommit
        # stand refuses it — the specimen takes the
        # ear in its production form.
        ear = serve._connect(bound=False)
        self._conns.append(ear)
        self.assertEqual(self._server_name(ear), "serve-read")
        PresentationRefresher(ear)
        self.assertEqual(self._server_name(ear), "serve-refresh")
