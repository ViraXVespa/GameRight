"""GR #2820: the emit wrapper's carriage — the record
derives in the act and publishes through the serve's
signed /events route; no file and no poller stands in
the path. The stub half stands a specimen serve and a
specimen surface store and reads the published events
off the wire; the Postgres half stands a real domain
serve over a scratch layer and reads the worker's
standing back from the layer itself.
"""
from __future__ import annotations
from emitcommandkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from emitcommandkit import CarriageFixture, _run


class EmitCarriageTests(CarriageFixture, unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmpdir.name)
        self.logs = self.tmp_path / "logs"
        self.stand_carriage(self.tmp_path)

    def tearDown(self):
        self.drop_carriage()
        self._tmpdir.cleanup()

    def emit(self, *args: str) -> tuple[int, str]:
        return _run(["signal", "emit", *args], self.logs)

    def test_a_started_and_finished_pair_publish_in_the_act(self):
        code, out = self.emit(
            "started", "--worker", "w-1", "--issue", "GameRight#2820",
            "--desk", "GameRight", "--line", "The carriage specimen starts",
            "--started-at", "110")
        self.assertEqual(code, 0, out)
        self.assertIn("published:", out)
        code, out = self.emit(
            "finished", "--worker", "w-1", "--issue", "GameRight#2820",
            "--desk", "GameRight", "--line", "The carriage specimen lands",
            "--started-at", "110", "--finished-at", "210",
            "--proof", "specimen proof")
        self.assertEqual(code, 0, out)
        self.assertEqual(
            [event["type"] for event in self.captured],
            ["worker.started", "worker.finished"])
        self.assertEqual(self.captured[0]["worker"], "w-1")
        self.assertEqual(self.captured[0]["sub_contact"], "GameRight")
        self.assertEqual(
            self.captured[1]["refs"]["proof_ref"], "specimen proof")

    def test_a_refired_act_derives_the_same_dedupe_key(self):
        # The layer dedupes on type|source_key: an act
        # re-fired with its stated moments derives the
        # same key, so an uncertain outcome is cured by
        # firing again, never by a queue.
        for _ in range(2):
            code, out = self.emit(
                "finished", "--worker", "w-1",
                "--issue", "GameRight#2820", "--desk", "GameRight",
                "--line", "The carriage specimen lands",
                "--started-at", "110", "--finished-at", "210")
            self.assertEqual(code, 0, out)
        self.assertEqual(len(self.captured), 2)
        self.assertEqual(
            self.captured[0]["source_key"],
            self.captured[1]["source_key"])

    def test_the_file_route_refuses_and_publishes_nothing(self):
        target = self.tmp_path / "emissions.jsonl"
        code, out = self.emit(
            "started", "--worker", "w-1", "--line", "A line stands here",
            "--file", str(target))
        self.assertNotEqual(code, 0)
        self.assertIn("retired", out)
        self.assertEqual(self.captured, [])
        self.assertFalse(target.exists())

    def test_a_credential_that_cannot_sign_fails_the_act(self):
        import os

        empty = self.tmp_path / "empty-xdg"
        empty.mkdir()
        before = os.environ.get("XDG_CONFIG_HOME")
        os.environ["XDG_CONFIG_HOME"] = str(empty)
        try:
            code, out = self.emit(
                "started", "--worker", "w-1",
                "--line", "A line stands here")
        finally:
            os.environ["XDG_CONFIG_HOME"] = before
        self.assertNotEqual(code, 0)
        self.assertIn("cannot sign", out)
        self.assertEqual(self.captured, [])

    def test_a_dead_serve_fails_the_act_and_writes_nothing(self):
        code, out = self.emit(
            "started", "--worker", "w-1", "--line", "A line stands here",
            "--serve-url", "http://127.0.0.1:1")
        self.assertNotEqual(code, 0)
        # GR #3095's restated refusal: the carriage is
        # named and the write's standing left honestly
        # uncertain — the retired form asserted the
        # emission "did not land" and wrote nothing,
        # which the census disproved for the eaten
        # answer (the write lands; the answer is lost).
        self.assertIn("did not stand", out)
        self.assertIn("answer never arrived", out)
        self.assertIn("may stand", out)
        self.assertNotIn("nothing was written", out)
        self.assertEqual(self.captured, [])


import os  # noqa: E402

from domainconditionskit import DSN  # noqa: E402
from domainscratchkit import create_scratch, drop_scratch, scratch_dsn  # noqa: E402


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class EmitCarriageServePostgresTests(unittest.TestCase):
    """The whole flow over a real domain serve (GR #2820):
    a specimen surface enrolled in a scratch layer, the
    serve standing on a real port, the wrapper's started
    and finished published through the signed route by
    the CLI act itself, and the worker's standing read
    back from the layer — no file, no poller, no hand
    between the act and the layer."""

    _scratch = "gr_emit_test_carriage"

    @classmethod
    def setUpClass(cls):
        cls.dsn = scratch_dsn(DSN, cls._scratch)
        create_scratch(DSN, cls._scratch)

    @classmethod
    def tearDownClass(cls):
        drop_scratch(DSN, cls._scratch)

    def setUp(self):
        import psycopg

        from gameright.signal import domainschema

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        self.addCleanup(self.db.close)
        self._saved_env = {
            name: os.environ.get(name)
            for name in ("GAMERIGHT_DOMAIN_DSN",
                         "GAMERIGHT_SURFACE_CONFIG",
                         "XDG_CONFIG_HOME")}
        os.environ.pop("GAMERIGHT_DOMAIN_DSN", None)
        os.environ.pop("XDG_CONFIG_HOME", None)
        self.addCleanup(self._restore_env)

    def _restore_env(self):
        for name, value in self._saved_env.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value

    def _standing(self, worker):
        row = self.db.execute(
            "SELECT standing FROM workers WHERE name = %s",
            (worker,)).fetchone()
        return row[0] if row else None

    def test_the_pair_lands_in_the_layer_through_the_serve(self):
        import threading
        from http.server import ThreadingHTTPServer
        from tempfile import TemporaryDirectory

        import psycopg

        from clidispatchkit import _run
        from domainservekit import _free_port
        from surfaceauthkit import FakeGitHub, app_path, save_app, signed_in
        from gameright.core import surfacecredential as cred
        from gameright.signal.publish.domain_serve import DomainServe
        from gameright.signal.publish.domain_serve_handler import (
            make_domain_handler)
        from gameright.signal.surfaceauth import SurfaceRegistry
        from gameright.signal.surfaceauth.registry import SurfaceRows

        self.db.execute(
            "UPDATE surfaces SET enrolled_at = now(),"
            " verifier_hash = %s, login = 'owner' WHERE key = 'muse'",
            (cred.verifier_hash("v-muse"),))
        self.db.commit()
        rows = SurfaceRows(lambda: psycopg.connect(self.dsn))

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            save_app(root, "Iv1.signal", "secret-Iv1.signal", "Owner")
            github = FakeGitHub()
            github.tokens["ghu_owner"] = ("Iv1.signal", "owner")
            registry = SurfaceRegistry(rows, app_path(root), opener=github)
            serve = DomainServe(self.dsn)
            port = _free_port()
            handler = make_domain_handler(serve, registry, "whsec")
            httpd = ThreadingHTTPServer(("127.0.0.1", port), handler)
            thread = threading.Thread(
                target=httpd.serve_forever, daemon=True)
            thread.start()
            base = f"http://127.0.0.1:{port}"
            logs = root / "logs"
            try:
                config = signed_in(root, "muse", base)
                os.environ["GAMERIGHT_SURFACE_CONFIG"] = config
                code, out = _run(
                    ["signal", "emit", "started",
                     "--worker", "specimen-carriage-worker",
                     "--issue", "GameRight#2820", "--desk", "GameRight",
                     "--line", "The carriage specimen stands in the layer"],
                    logs)
                self.assertEqual(code, 0, out)
                self.assertEqual(
                    self._standing("specimen-carriage-worker"),
                    "open")
                code, out = _run(
                    ["signal", "emit", "finished",
                     "--worker", "specimen-carriage-worker",
                     "--issue", "GameRight#2820", "--desk", "GameRight",
                     "--line", "The carriage specimen landed whole",
                     "--proof", "the layer's own read"],
                    logs)
                self.assertEqual(code, 0, out)
                self.assertEqual(
                    self._standing("specimen-carriage-worker"),
                    "finished")
            finally:
                httpd.shutdown()
                httpd.server_close()
                serve.close()


if __name__ == "__main__":
    unittest.main()
