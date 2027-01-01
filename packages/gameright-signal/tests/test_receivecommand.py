from __future__ import annotations
from clidispatchkit import *  # noqa: F401,F403
import os
import tempfile
import unittest
from pathlib import Path
from clidispatchkit import _run
from domainingresskit import DSN_ENV, SECRET


class ReceiveRefusalTests(unittest.TestCase):
    """GR #2422 slice A's caller, named in the suites
    by its standing refusals, proved without a server:
    the receive refuses without its source ref and
    text, and without a DSN named by flag, deployment,
    or environment, or discovered in the deployment's
    standing places, it answers in plain words naming
    the DSN routes and lands nothing. (The write
    itself is proved against a scratch database in
    the class below, and stands proved live on the
    served layer by the slice's specimen receive.)"""

    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmpdir.name)

    def tearDown(self):
        self._tmpdir.cleanup()

    def test_receive_refuses_an_empty_text_via_cli(self):
        logs = self.tmp_path / "logs"
        code, out = _run(
            ["signal", "receive", "--source-ref", "GameRight#2422",
             "--text", " "], logs)
        self.assertEqual(code, 1, out)
        self.assertIn("the receive names its source ref", out)

    def test_receive_refuses_without_a_dsn_via_cli(self):
        from unittest import mock
        logs = self.tmp_path / "logs"
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("GAMERIGHT_DOMAIN_DSN", None)
            os.environ.pop("GAMERIGHT_SIGNAL_DEPLOYMENT", None)
            os.environ["HOME"] = tempfile.mkdtemp()
            code, out = _run(
                ["signal", "receive", "--source-ref", "GameRight#2422",
                 "--text", "a message for the route"], logs)
        self.assertEqual(code, 1, out)
        self.assertIn("PostgreSQL: name its DSN", out)


@unittest.skipUnless(
    os.environ.get(DSN_ENV),
    f"{DSN_ENV} is not set — no Postgres server stands for this proof")
class ReceivePostgresTests(unittest.TestCase):
    """The caller over a real Postgres server, in the
    domain suites' standing form: the command run
    through the CLI surface against a scratch
    database — the row read back from sanitized_texts,
    both wakes observed on their channels (the
    route's domain notice, fired inside the receive's
    transaction, and the read layer's presentation
    wake on the row), and a redelivery writing
    nothing."""

    @classmethod
    def setUpClass(cls):
        try:
            import psycopg
            from psycopg import conninfo
        except ImportError:
            raise unittest.SkipTest(
                "psycopg is not installed — the postgres extra is the cure")
        dsn = os.environ[DSN_ENV]
        try:
            maint = psycopg.connect(dsn, connect_timeout=5, autocommit=True)
        except Exception as exc:
            raise unittest.SkipTest(
                f"the named Postgres server does not answer: {exc}")
        import uuid

        cls._scratch = f"gr_receive_test_{uuid.uuid4().hex[:12]}"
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

        self._tmpdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmpdir.name)
        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        domainread.apply_read_layer(self.db)
        self.db.commit()
        self._saved_dsn = os.environ.get("GAMERIGHT_DOMAIN_DSN")
        os.environ["GAMERIGHT_DOMAIN_DSN"] = self.dsn

    def tearDown(self):
        if self._saved_dsn is None:
            os.environ.pop("GAMERIGHT_DOMAIN_DSN", None)
        else:
            os.environ["GAMERIGHT_DOMAIN_DSN"] = self._saved_dsn
        self.db.close()
        self._tmpdir.cleanup()

    def _rows(self):
        return self.db.execute(
            "SELECT id, source_ref, body, flags FROM sanitized_texts"
            " ORDER BY id").fetchall()

    def _receive(self, source_ref, text):
        return _run(
            ["signal", "receive", "--source-ref", source_ref,
             "--text", text], self.tmp_path / "logs")

    def test_receive_lands_the_row_and_both_wakes_fire(self):
        import psycopg
        from gameright.signal.domainread import notify
        from gameright.signal.domainwrite import DOMAIN_CHANNEL

        listener = psycopg.connect(self.dsn, autocommit=True)
        try:
            listener.execute(f"LISTEN {DOMAIN_CHANNEL}")
            listener.execute(f"LISTEN {notify.CHANNEL}")
            list(listener.notifies(timeout=0.2))  # drain the setup's own
            code, out = self._receive(
                "chat:specimen-1", "the route has a caller now 🤦")
            self.assertEqual(code, 0, out)
            self.assertIn("the text stands received: row 1", out)
            rows = self._rows()
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0][1], "chat:specimen-1")
            self.assertEqual(rows[0][2], "the route has a caller now 🤦")
            self.assertEqual(rows[0][3], ["facepalm"])
            notices = list(listener.notifies(timeout=5))
            by_channel = {}
            for notice in notices:
                by_channel.setdefault(notice.channel, []).append(
                    notice.payload)
            self.assertEqual(
                by_channel.get(DOMAIN_CHANNEL),
                ['{"id":1,"key":"chat:specimen-1",'
                 '"table":"sanitized_texts"}'])
            self.assertIn("sanitized_texts",
                          by_channel.get(notify.CHANNEL, []))
        finally:
            listener.close()

    def test_redelivery_writes_no_second_row(self):
        code, out = self._receive("chat:specimen-2", "one entry 🤦")
        self.assertEqual(code, 0, out)
        code, out = self._receive("chat:specimen-2", "one entry 🤦")
        self.assertEqual(code, 0, out)
        self.assertIn("already stands received", out)
        self.assertEqual(len(self._rows()), 1)

    def test_a_named_model_that_cannot_load_fails_loudly(self):
        # Slice B's engagement form: --gist-model names
        # the model condenser, and a model that cannot
        # load fails the receive in plain words and
        # lands nothing — no silent fallback to the
        # extractive form stands in the route.
        code, out = _run(
            ["signal", "receive", "--source-ref", "chat:specimen-4",
             "--text", "a message for the model",
             "--gist-model", "/nonexistent/gist-model"],
            self.tmp_path / "logs")
        self.assertEqual(code, 1, out)
        self.assertIn("the receive failed", out)
        self.assertIn("/nonexistent/gist-model", out)
        self.assertEqual(len(self._rows()), 0)

    def test_a_credential_never_reaches_the_stored_body(self):
        code, out = self._receive(
            "chat:specimen-3", f"watch the log, it printed {SECRET} again")
        self.assertEqual(code, 0, out)
        self.assertIn("token-shape", out)
        rows = self._rows()
        self.assertEqual(len(rows), 1)
        self.assertNotIn(SECRET, rows[0][2])
        self.assertNotIn(SECRET, str(rows))


if __name__ == "__main__":
    unittest.main()
