"""GR #2759's machinery proof: the signed delivery
write exercised end to end — a real domain serve and
handler over a scratch layer, a delivery written
through the signed route by a presented credential,
a reply written through --reply-to over the
serve-URL form deriving its address from the
original's sender, the rows read back whole — and
the direct DSN form standing beside it, untouched.
Against the seat's own scratch database, in the
domain suites' form."""
from __future__ import annotations

import os
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory

from domainconditionskit import DSN
from domainscratchkit import create_scratch, drop_scratch, scratch_dsn


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class ServeRouteDeliveryPostgresTests(unittest.TestCase):

    _scratch = "gr_delivery_test_serve_route"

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
                         "GAMERIGHT_SURFACE_CONFIG")}
        os.environ.pop("GAMERIGHT_DOMAIN_DSN", None)
        os.environ.pop("GAMERIGHT_SURFACE_CONFIG", None)
        self.addCleanup(self._restore_env)

    def _restore_env(self):
        for name, value in self._saved_env.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value

    def _enroll(self, key, verifier):
        from gameright.core import surfacecredential as cred

        # The enrolment stands in the layer's current
        # form (GR #2766): beside the verifier hash,
        # the recorded login the identity check reads —
        # the fake GitHub below attests the login
        # "owner", so the row records it, as the live
        # rows record their surfaces' own login.
        self.db.execute(
            "UPDATE surfaces SET enrolled_at = now(),"
            " verifier_hash = %s, login = 'owner'"
            " WHERE key = %s",
            (cred.verifier_hash(verifier), key))
        self.db.commit()

    def _rows(self):
        return self.db.execute(
            "SELECT id, desk, sender, addressee, kind,"
            " summary, ask, refs FROM deliveries ORDER BY id"
        ).fetchall()

    def test_the_serve_route_end_to_end(self):
        import psycopg

        from clidispatchkit import _run
        from domainservekit import _free_port
        from surfaceauthkit import (
            FakeGitHub, app_path, save_app, signed_in)
        from gameright.signal.domainwrite.deliveries import (
            write_delivery)
        from gameright.signal.publish.domain_serve import (
            DomainServe)
        from gameright.signal.publish.domain_serve_handler import (
            make_domain_handler)
        from gameright.signal.surfaceauth import SurfaceRegistry
        from gameright.signal.surfaceauth.registry import (
            SurfaceRows)

        self._enroll("muse", "v-muse")
        self._enroll("grok-bot", "v-grok-bot")
        rows = SurfaceRows(lambda: psycopg.connect(self.dsn))
        rows.enroll_personas("grok-bot")

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            save_app(root, "Iv1.signal", "secret-Iv1.signal",
                     "Owner")
            github = FakeGitHub()
            github.tokens["ghu_owner"] = ("Iv1.signal", "owner")
            registry = SurfaceRegistry(
                rows, app_path(root), opener=github)
            serve = DomainServe(self.dsn)
            port = _free_port()
            handler = make_domain_handler(serve, registry, "whsec")
            httpd = ThreadingHTTPServer(
                ("127.0.0.1", port), handler)
            thread = threading.Thread(
                target=httpd.serve_forever, daemon=True)
            thread.start()
            base = f"http://127.0.0.1:{port}"
            logs = root / "logs"
            try:
                bot_config = signed_in(root, "grok-bot", base)
                muse_config = signed_in(root, "muse", base)

                # The original: muse addresses GraphPaw
                # directly, in the direct form — the row
                # the reply answers.
                original = write_delivery(
                    self.db, "desk.notice",
                    "GraphPaw: the direct talk, re-run",
                    {"delivery": 2195},
                    sender="muse",
                    ask="Answer back through the reply form.",
                    addressee="graphpaw")
                self.db.commit()
                original_id = original[0]

                # The reply, through --reply-to over the
                # serve-URL form: no DSN stands, the
                # named surface configuration names the
                # serve, and the write derives its
                # address from the original's sender.
                code, out = _run(
                    ["signal", "deliver",
                     "--reply-to", str(original_id),
                     "--summary", "GraphPaw answers: the "
                                  "reply stands.",
                     "--surface", bot_config], logs)
                self.assertEqual(code, 0, out)
                self.assertIn("written through the serve", out)

                # The addressed write through the same
                # route.
                code, out = _run(
                    ["signal", "deliver",
                     "--to", "graphpaw",
                     "--summary", "a second notice, by the "
                                  "signed route",
                     "--surface", bot_config], logs)
                self.assertEqual(code, 0, out)

                # The rows read back whole.
                muse_desk = self.db.execute(
                    "SELECT desk FROM surfaces"
                    " WHERE key = 'muse'").fetchone()[0]
                graphpaw_desk = self.db.execute(
                    "SELECT desk FROM surfaces"
                    " WHERE key = 'graphpaw'").fetchone()[0]
                rows_read = self._rows()
                self.assertEqual(len(rows_read), 3)
                reply = rows_read[1]
                self.assertEqual(reply[2], "grok-bot")
                self.assertEqual(reply[3], "muse")
                self.assertEqual(reply[1], muse_desk)
                self.assertEqual(
                    reply[7]["reply_to"], original_id)
                second = rows_read[2]
                self.assertEqual(second[2], "grok-bot")
                self.assertEqual(second[3], "graphpaw")
                self.assertEqual(second[1], graphpaw_desk)

                # The persona sender (GR #2759, defect
                # 2): the host's presentation names the
                # persona it hosts, and the row's sender
                # stands as the persona.
                code, out = _run(
                    ["signal", "deliver",
                     "--persona", "graphpaw",
                     "--to", "muse",
                     "--summary", "GraphPaw speaks in "
                                  "its own name, by the "
                                  "signed route",
                     "--surface", bot_config], logs)
                self.assertEqual(code, 0, out)
                persona_row = self._rows()[3]
                self.assertEqual(persona_row[2], "graphpaw")
                self.assertEqual(persona_row[3], "muse")

                # A persona the presenter does not host
                # refuses whole, and stands no row: muse
                # names graphpaw, which grok-bot hosts.
                code, out = _run(
                    ["signal", "deliver",
                     "--persona", "graphpaw",
                     "--to", "grok-bot",
                     "--summary", "a persona muse does "
                                  "not host",
                     "--surface", muse_config], logs)
                self.assertEqual(code, 1, out)
                self.assertEqual(len(self._rows()), 4)

                # The direct DSN form, standing beside
                # the new route, untouched.
                os.environ["GAMERIGHT_DOMAIN_DSN"] = self.dsn
                try:
                    code, out = _run(
                        ["signal", "deliver",
                         "--to", "grok-bot",
                         "--summary", "the direct form, "
                                      "as it stood",
                         "--surface", muse_config], logs)
                finally:
                    os.environ.pop("GAMERIGHT_DOMAIN_DSN", None)
                self.assertEqual(code, 0, out)
                self.assertNotIn("written through the serve",
                                 out)
                direct = self._rows()[4]
                self.assertEqual(direct[2], "muse")
                self.assertEqual(direct[3], "grok-bot")

                # Neither form named: the standing DSN
                # refusal, unchanged.
                code, out = _run(
                    ["signal", "deliver",
                     "--to", "grok-bot",
                     "--summary", "no route named"], logs)
                self.assertEqual(code, 1, out)
                self.assertIn("PostgreSQL: name its DSN", out)
                self.assertEqual(len(self._rows()), 5)
            finally:
                httpd.shutdown()
                httpd.server_close()


if __name__ == "__main__":
    unittest.main()
