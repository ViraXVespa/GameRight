"""GR #2760's machinery proof: the serve's access
record exercised end to end — a real domain serve and
handler over a scratch layer, each of the four
recorded routes acted through its signed route, its
row read back in ``serve_access`` with its surface and
moment standing, the activity view reading the four
routes recorded with their counts, and the acts that
stand outside the record (the public state leg, an
unverified presentation) landing nothing. Against the
seat's own scratch database, in the domain suites'
form."""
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
class ServeAccessPostgresTests(unittest.TestCase):

    _scratch = "gr_2760_test_serve_access"

    @classmethod
    def setUpClass(cls):
        cls.dsn = scratch_dsn(DSN, cls._scratch)
        create_scratch(DSN, cls._scratch)

    @classmethod
    def tearDownClass(cls):
        drop_scratch(DSN, cls._scratch)

    def setUp(self):
        import psycopg

        from gameright.signal import domainread, domainschema

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        domainread.apply_read_layer(self.db)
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

        self.db.execute(
            "UPDATE surfaces SET enrolled_at = now(),"
            " verifier_hash = %s, login = 'owner'"
            " WHERE key = %s",
            (cred.verifier_hash(verifier), key))
        self.db.commit()

    def _access_rows(self):
        return self.db.execute(
            "SELECT surface, route, detail FROM serve_access"
            " ORDER BY id"
        ).fetchall()

    def test_the_four_routes_land_their_records(self):
        import psycopg

        from domainservekit import _Http, _free_port
        from surfaceauthkit import FakeGitHub, app_path, save_app
        from gameright.core import surfacecredential as cred
        from gameright.signal.publish.domain_serve import (
            DomainServe)
        from gameright.signal.publish.domain_serve_handler import (
            make_domain_handler)
        from gameright.signal.surfaceauth import SurfaceRegistry
        from gameright.signal.surfaceauth.registry import (
            SurfaceRows)

        self._enroll("muse", "v-muse")
        # The marks record the public leg reads under.
        # The state read's validator — the layer's
        # movement moment (Step 6e) — is read back
        # below, once the publication has landed
        # movement for it to name.
        self.db.execute(
            "INSERT INTO presentation_privacy_marks"
            " (repo, private) VALUES ('ViraXVespa/GameRight', false)")
        self.db.commit()

        rows = SurfaceRows(lambda: psycopg.connect(self.dsn))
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
            signed = cred.headers(
                {"surface": "muse"}, "ghu_owner", "v-muse")
            http = _Http(base, signed)
            plain = _Http(base)
            try:
                # A publication through the signed route:
                # its stamp lands on the publication's own
                # record — the verified ingress and the
                # event type.
                status, answer = http.call("POST", "/events", {
                    "type": "worker.started",
                    "source_key": "muse:specimen:1",
                    "worker": "specimen-worker",
                })
                self.assertEqual(status, 202, answer)
                self.assertEqual(
                    self._access_rows(),
                    [("muse", "publish", "worker.started")])

                # A deliveries read and a claims read,
                # each landing its row with its surface.
                status, answer = http.call("GET", "/deliveries")
                self.assertEqual(status, 200, answer)
                status, answer = http.call("GET", "/claims")
                self.assertEqual(status, 200, answer)
                self.assertEqual(
                    self._access_rows()[1:],
                    [("muse", "deliveries-read", ""),
                     ("muse", "claims-read", "")])

                # A signed state read, on both its answer
                # forms: the standing document, and the
                # not-modified answer to a reader holding
                # the generation's validator. The
                # validator is read back from the layer
                # now the publication above has landed
                # movement: the generation is the
                # movement moment the publication made.
                from gameright.signal import domainread

                generation = domainread.read_generation(self.db)
                self.assertIsNotNone(generation)
                status, answer = http.call("GET", "/state")
                self.assertEqual(status, 200, answer)
                import urllib.error
                import urllib.request

                request = urllib.request.Request(
                    base + "/state", method="GET")
                for name, value in signed.items():
                    request.add_header(name, value)
                request.add_header(
                    "If-None-Match", f'W/"{generation}"')
                try:
                    with urllib.request.urlopen(
                            request, timeout=10) as response:
                        status = response.status
                except urllib.error.HTTPError as err:
                    status = err.code
                self.assertEqual(status, 304)
                state_rows = [
                    row for row in self._access_rows()
                    if row[1] == "state-read"]
                self.assertEqual(len(state_rows), 2)

                # The acts outside the record land
                # nothing: the public state leg (no
                # credential presented) and an
                # unverified deliveries read.
                status, answer = plain.call("GET", "/state")
                self.assertEqual(status, 200, answer)
                status, answer = plain.call("GET", "/deliveries")
                self.assertEqual(status, 401, answer)
                self.assertEqual(len(self._access_rows()), 5)

                # The activity view reads the four routes
                # recorded, their counts standing.
                view = {
                    row[2]: (row[3], row[4])
                    for row in self.db.execute(
                        "SELECT surface, instance, route,"
                        " recorded, acts, last_act"
                        " FROM standing_surface_activity"
                        " WHERE surface = 'muse'"
                        " AND instance = 'muse'").fetchall()
                }
                for route, acts in (
                        ("publish", 1), ("deliveries-read", 1),
                        ("claims-read", 1), ("state-read", 2)):
                    recorded, count = view[route][0], view[route][1]
                    self.assertTrue(recorded, route)
                    self.assertEqual(count, acts, route)
            finally:
                httpd.shutdown()
                httpd.server_close()


if __name__ == "__main__":
    unittest.main()
