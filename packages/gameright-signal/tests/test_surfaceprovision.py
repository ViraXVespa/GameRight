"""The credential bundle's receipt (GR #2464): surface
setup draws the bundle from the serve and stands the
App's client secret in its own configuration — the
supply the Author ruled part of any surface install.
The whole flow stands at the end: a specimen serve on
a real port, a specimen store, enrolment provisioning
in the setup's own act, and the refresh then sending
the provisioned secret in its grant. Every secret value
here is a dummy in the secret's shape, named as such."""
from __future__ import annotations

import io
import json
import os
import tempfile
import threading
import unittest
import urllib.error
import urllib.parse
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest import mock

from gameright.core import surfacecredential as cred
from gameright.signal.publish import make_domain_handler
from gameright.signal.surfaceauth import setup as surfacesetup

from domainservekit import _StubWriter, _bare_serve
from surfaceauthkit import registry

DUMMY = "dummy-provisioned-secret"


class _Tmp(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        env = mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": str(self.root / "cfg")})
        env.start()
        self.addCleanup(env.stop)
        for key in (cred.CONFIG_ENV, cred.SURFACE_ENV):
            os.environ.pop(key, None)

    def _store(self):
        path, config = surfacesetup.declare(
            "grok-cli", "http://serve", client_id="Iv1.signal")
        cred.write_private(cred.credential_path(path),
                           {"access_token": "ghu_owner",
                            "expires_at": 9999999999.0})
        cred.verifier(path)
        return path, config


class ReceiptTests(_Tmp):
    def test_provision_writes_the_secret_into_the_store(self):
        path, config = self._store()
        seen = []

        def opener(request, timeout=None):
            seen.append(request)
            return io.BytesIO(json.dumps(
                {"client_id": "Iv1.signal", "client_secret": DUMMY}).encode())

        lines = surfacesetup.provision(path, config, opener=opener)
        standing = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(standing["client_secret"], DUMMY)
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        self.assertNotIn(DUMMY, "\n".join(lines))
        self.assertTrue(seen[0].full_url.endswith("/surfaces/credential-bundle"))
        self.assertEqual(seen[0].get_header("X-gameright-surface"), "grok-cli")
        self.assertEqual(seen[0].get_header("X-gameright-verifier"),
                         cred.verifier(path))

    def test_a_standing_bundle_is_neither_refetched_nor_overwritten(self):
        path, config = self._store()
        config["client_secret"] = "standing-dummy"
        cred.write_private(path, config)

        def opener(request, timeout=None):
            raise AssertionError("a standing bundle draws no fetch")

        lines = surfacesetup.provision(path, config, opener=opener)
        self.assertIn("already stands", "\n".join(lines))
        standing = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(standing["client_secret"], "standing-dummy")

    def test_a_bundle_for_another_app_refuses_and_writes_nothing(self):
        path, config = self._store()

        def opener(request, timeout=None):
            return io.BytesIO(json.dumps(
                {"client_id": "Iv1.other", "client_secret": DUMMY}).encode())

        with self.assertRaises(RuntimeError) as caught:
            surfacesetup.provision(path, config, opener=opener)
        self.assertIn("not the App", str(caught.exception))
        standing = json.loads(path.read_text(encoding="utf-8"))
        self.assertNotIn("client_secret", standing)

    def test_the_serves_refusal_words_are_carried_and_nothing_written(self):
        path, config = self._store()
        body = json.dumps(
            {"error": "a credential verifying the declared surface"
                      " is required"}).encode()

        def opener(request, timeout=None):
            raise urllib.error.HTTPError(
                request.full_url, 401, "unauthorized", {}, io.BytesIO(body))

        with self.assertRaises(RuntimeError) as caught:
            surfacesetup.provision(path, config, opener=opener)
        self.assertIn("verifying the declared surface", str(caught.exception))
        standing = json.loads(path.read_text(encoding="utf-8"))
        self.assertNotIn("client_secret", standing)


class WholeFlowTests(_Tmp):
    def test_setup_provisions_and_the_refresh_sends_the_secret(self):
        reg, _ = registry(self.root, "muse")
        server = ThreadingHTTPServer(
            ("127.0.0.1", 0),
            make_domain_handler(_bare_serve(_StubWriter()), reg, "s"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        base = f"http://127.0.0.1:{server.server_address[1]}"

        path, config = surfacesetup.declare(
            "grok-cli", base, client_id="Iv1.signal")
        cred.write_private(cred.credential_path(path),
                           {"access_token": "ghu_owner"})
        cred.verifier(path)
        self.assertFalse(reg.rows.get("grok-cli")["enrolled"])

        lines = surfacesetup.provision(path, config)
        # The receipt's presentation was the instance's
        # first verified presentation: the row stands
        # enrolled, and the store carries the bundle.
        self.assertTrue(reg.rows.get("grok-cli")["enrolled"])
        _, standing = cred.load(str(path))
        self.assertEqual(standing["client_secret"], "secret-Iv1.signal")
        self.assertNotIn("secret-Iv1.signal", "\n".join(lines))

        cred.write_private(cred.credential_path(path),
                           {"access_token": "ghu_owner", "expires_at": 1.0,
                            "refresh_token": "ghr_old"})
        sent = []

        def opener(request, timeout=None):
            sent.append(urllib.parse.parse_qs(request.data.decode()))
            return io.BytesIO(json.dumps(
                {"access_token": "ghu_new", "expires_in": 100,
                 "refresh_token": "ghr_new"}).encode())

        token = cred._github_token(path, standing, opener, clock=lambda: 50.0)
        self.assertEqual(token, "ghu_new")
        self.assertEqual(sent[0]["client_secret"], ["secret-Iv1.signal"])


if __name__ == "__main__":
    unittest.main()
