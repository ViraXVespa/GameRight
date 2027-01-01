"""GR #3040 leg 5's specimens: the serve's signed
``/host-samples`` route, end to end over a scratch
layer — an unsigned posting refused at the gate and
landing nothing, a signed sample landing one row
whose standing workers count the serve computed
beside the database at the landing, and the
landing form's duplicate and stale answers landing
nothing. Against the seat's own scratch database,
in the domain suites' form."""
from __future__ import annotations

import io
import json
import os
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory

from domainconditionskit import DSN
from domainscratchkit import create_scratch, drop_scratch, scratch_dsn


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class HostSamplesServeRoutePostgresTests(unittest.TestCase):

    _scratch = "gr_host_samples_test_serve_route"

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
        from gameright.signal import domainread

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

    def _seed(self):
        # The count's ground: three workers standing
        # open, one finished — the serve-computed
        # count at a landing reads 3, never 4.
        self.db.execute(
            "INSERT INTO workers (name, standing) VALUES"
            " ('sample-worker-a', 'open'),"
            " ('sample-worker-b', 'open'),"
            " ('sample-worker-c', 'open'),"
            " ('sample-worker-done', 'finished')")
        self.db.commit()

    def _enroll_muse(self):
        from gameright.core import surfacecredential as cred

        self.db.execute(
            "UPDATE surfaces SET enrolled_at = now(),"
            " verifier_hash = %s, login = 'owner' WHERE key = 'muse'",
            (cred.verifier_hash("v-muse"),))
        self.db.commit()

    def _rows(self):
        return self.db.execute(
            "SELECT host, boot, load1, load5, load15,"
            " workers_standing, extract(epoch from at)::float8"
            " FROM host_samples ORDER BY at").fetchall()

    def test_the_route_end_to_end(self):
        import psycopg

        from domainservekit import _free_port
        from surfaceauthkit import FakeGitHub
        from gameright.signal.publish.domain_serve import DomainServe
        from gameright.signal.publish.domain_serve_handler import (
            make_domain_handler)
        from gameright.signal.surfaceauth import SurfaceRegistry
        from gameright.signal.surfaceauth.registry import (
            SurfaceRows, app_path, save_app)

        self._seed()
        self._enroll_muse()
        rows = SurfaceRows(lambda: psycopg.connect(self.dsn))

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            save_app(root, "Iv1.signal", "secret-Iv1.signal", "Owner")
            github = FakeGitHub()
            github.tokens["ghu_owner"] = ("Iv1.signal", "owner")

            def opener(request, timeout=None):
                if "api.github.com" in request.full_url:
                    return github(request, timeout=timeout)
                return io.BytesIO(json.dumps({"keys": []}).encode())

            registry = SurfaceRegistry(rows, app_path(root), opener=opener)
            serve = DomainServe(self.dsn)
            self.addCleanup(serve._write_db.close)
            port = _free_port()
            handler = make_domain_handler(serve, registry, "whsec")
            httpd = ThreadingHTTPServer(("127.0.0.1", port), handler)
            thread = threading.Thread(target=httpd.serve_forever, daemon=True)
            thread.start()
            base = f"http://127.0.0.1:{port}"
            try:
                muse = {"Authorization": "Bearer ghu_owner",
                        "X-GameRight-Surface": "muse",
                        "X-GameRight-Verifier": "v-muse"}

                def call(headers=None, body=None):
                    request = urllib.request.Request(
                        base + "/host-samples", method="POST",
                        data=(json.dumps(body).encode()
                              if body is not None else None),
                        headers={**(headers or {}),
                                 "Content-Type": "application/json"})
                    try:
                        with urllib.request.urlopen(request) as response:
                            return response.status, json.loads(
                                response.read().decode())
                    except urllib.error.HTTPError as exc:
                        return exc.code, json.loads(exc.read().decode())

                moment = time.time() - 30
                sample = {"host": "specimen-vm", "boot": "boot-1",
                          "load1": 1.25, "load5": 2.5, "load15": 3.75,
                          "sampled_at": moment}

                # Unsigned: refused at the gate, and
                # nothing lands.
                status, answer = call(body=sample)
                self.assertEqual(status, 401, answer)
                self.assertEqual(self._rows(), [])

                # A verifier that does not verify:
                # the same refusal.
                forged = {"Authorization": "Bearer ghu_owner",
                          "X-GameRight-Surface": "muse",
                          "X-GameRight-Verifier": "v-forged"}
                status, answer = call(forged, sample)
                self.assertEqual(status, 401, answer)
                self.assertEqual(self._rows(), [])

                # Signed: one row lands, its count the
                # serve's own computation beside the
                # database — 3 standing open of the 4
                # seeded — and its moment the sample's
                # own, not the landing's.
                status, answer = call(muse, sample)
                self.assertEqual(status, 202, answer)
                self.assertTrue(answer["landed"])
                self.assertEqual(answer["workers_standing"], 3)
                landed = self._rows()
                self.assertEqual(len(landed), 1)
                (host, boot, load1, load5, load15,
                 workers, at) = landed[0]
                self.assertEqual((host, boot), ("specimen-vm", "boot-1"))
                self.assertEqual((load1, load5, load15), (1.25, 2.5, 3.75))
                self.assertEqual(workers, 3)
                self.assertAlmostEqual(at, moment, delta=1.0)

                # The same sample again — a retry
                # whose first answer was lost: the
                # duplicate answer, and nothing more
                # lands.
                status, answer = call(muse, sample)
                self.assertEqual(status, 200, answer)
                self.assertFalse(answer["landed"])
                self.assertTrue(answer["duplicate"])
                self.assertFalse(answer["stale"])
                self.assertEqual(len(self._rows()), 1)

                # A sample from before the standing
                # span: the stale answer, and nothing
                # lands.
                older = {**sample, "sampled_at": moment - 3600}
                status, answer = call(muse, older)
                self.assertEqual(status, 200, answer)
                self.assertFalse(answer["landed"])
                self.assertTrue(answer["stale"])
                self.assertFalse(answer["duplicate"])
                self.assertEqual(len(self._rows()), 1)

                # A field standing absent refuses the
                # publication whole.
                incomplete = {k: v for k, v in sample.items()
                              if k != "load15"}
                incomplete["sampled_at"] = moment + 60
                status, answer = call(muse, incomplete)
                self.assertEqual(status, 400, answer)
                self.assertIn("load15", answer["error"])
                self.assertEqual(len(self._rows()), 1)

                # A later sample lands, and the count
                # is computed at its own landing: a
                # fourth worker standing open by then
                # reads 4.
                self.db.execute(
                    "INSERT INTO workers (name, standing)"
                    " VALUES ('sample-worker-e', 'open')")
                self.db.commit()
                later = {**sample, "sampled_at": moment + 60,
                         "load1": 0.5, "load5": 0.75, "load15": 1.0}
                status, answer = call(muse, later)
                self.assertEqual(status, 202, answer)
                self.assertEqual(answer["workers_standing"], 4)
                self.assertEqual(len(self._rows()), 2)
            finally:
                httpd.shutdown()
                httpd.server_close()

    def test_the_write_side_refuses_an_unparseable_sample(self):
        from gameright.signal.publish.domain_serve import DomainServe

        self._seed()
        serve = DomainServe(self.dsn)
        self.addCleanup(serve._write_db.close)
        with self.assertRaises(ValueError):
            serve.write_host_sample(
                {"host": "specimen-vm", "boot": "boot-1",
                 "load1": 1.0, "load5": 1.0, "load15": 1.0,
                 "sampled_at": "not-a-moment"})
        with self.assertRaises(ValueError):
            serve.write_host_sample(
                {"host": "  ", "boot": "boot-1",
                 "load1": 1.0, "load5": 1.0, "load15": 1.0,
                 "sampled_at": time.time()})
        self.assertEqual(self._rows(), [])


if __name__ == "__main__":
    unittest.main()
