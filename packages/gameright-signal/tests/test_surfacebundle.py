"""The credential-bundle route (GR #2464): a verified
github-device presentation draws the one App's bundle —
its client ID and the client secret the refresh grant
needs — over the signed channel, to the presenting
instance alone. The serve's App entry here stands with
the kit's dummy secret, "secret-Iv1.signal": a dummy in
the secret's shape, named as such; no live value stands
in any specimen."""
from __future__ import annotations

import base64
import hashlib
import io
import json
import tempfile
import threading
import time
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path

from gameright.core import surfacecredential as cred
from gameright.signal.publish import make_domain_handler
from gameright.signal.surfaceauth import SurfaceRegistry
from gameright.signal.surfaceauth.registry import app_path, save_app

from domainservekit import _Http, _StubWriter, _bare_serve
from surfaceauthkit import TEST_D, TEST_N, FakeGitHub, MemoryRows, registry

DUMMY_SECRET = "secret-Iv1.signal"


def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def _num(value: int) -> str:
    return _b64(value.to_bytes((value.bit_length() + 7) // 8, "big"))


def _jwt(claims: dict) -> str:
    head = _b64(json.dumps({"alg": "RS256", "kid": "k1", "typ": "JWT"}).encode())
    body = _b64(json.dumps(claims).encode())
    signed = f"{head}.{body}".encode("ascii")
    digest = hashlib.sha256(signed).digest()
    prefix = bytes.fromhex("3031300d060960864801650304020105000420")
    key_bytes = (TEST_N.bit_length() + 7) // 8
    block = (b"\x00\x01" + b"\xff" * (key_bytes - len(prefix) - len(digest) - 3)
             + b"\x00" + prefix + digest)
    sig = pow(int.from_bytes(block, "big"), TEST_D, TEST_N).to_bytes(key_bytes, "big")
    return f"{head}.{body}.{_b64(sig)}"


class BundleRouteTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def _serve(self, reg):
        server = ThreadingHTTPServer(
            ("127.0.0.1", 0),
            make_domain_handler(_bare_serve(_StubWriter()), reg, "s"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return f"http://127.0.0.1:{server.server_address[1]}"

    def _unenrolled_registry(self):
        github = FakeGitHub()
        save_app(self.root, "Iv1.signal", DUMMY_SECRET, "Owner")
        reg = SurfaceRegistry(MemoryRows(), app_path(self.root), opener=github)
        github.tokens["ghu_owner"] = ("Iv1.signal", "owner")
        return reg

    def test_a_verified_device_presentation_draws_the_bundle(self):
        reg, signed = registry(self.root, "muse")
        base = self._serve(reg)
        status, answer = _Http(base, signed["muse"]).call(
            "POST", "/surfaces/credential-bundle", {})
        self.assertEqual(status, 200)
        self.assertEqual(answer, {"client_id": "Iv1.signal",
                                  "client_secret": DUMMY_SECRET})

    def test_a_first_verified_presentation_enrols_and_draws_in_the_same_act(self):
        reg = self._unenrolled_registry()
        self.assertFalse(reg.rows.get("grok-cli")["enrolled"])
        base = self._serve(reg)
        headers = cred.headers({"surface": "grok-cli"}, "ghu_owner", "v-grok-cli")
        status, answer = _Http(base, headers).call(
            "POST", "/surfaces/credential-bundle", {})
        self.assertEqual(status, 200)
        self.assertEqual(answer["client_secret"], DUMMY_SECRET)
        row = reg.rows.get("grok-cli")
        self.assertTrue(row["enrolled"])
        self.assertEqual(row["verifier_hash"], cred.verifier_hash("v-grok-cli"))

    def test_an_unverified_presentation_receives_nothing(self):
        reg, _ = registry(self.root, "muse")
        base = self._serve(reg)
        wrong = cred.headers({"surface": "muse"}, "ghu_owner", "v-wrong")
        status, answer = _Http(base, wrong).call(
            "POST", "/surfaces/credential-bundle", {})
        self.assertEqual(status, 401)
        self.assertNotIn("client_secret", answer)
        status, answer = _Http(base).call(
            "POST", "/surfaces/credential-bundle", {})
        self.assertEqual(status, 401)
        self.assertNotIn("client_secret", answer)

    def test_a_presentation_naming_another_key_receives_nothing(self):
        reg, _ = registry(self.root, "muse", "grok-cli")
        base = self._serve(reg)
        # Muse's own verifier, presented under
        # grok-cli's key: the binding it proves is
        # muse's, and grok-cli's row refuses it.
        foreign = cred.headers({"surface": "grok-cli"}, "ghu_owner", "v-muse")
        status, answer = _Http(base, foreign).call(
            "POST", "/surfaces/credential-bundle", {})
        self.assertEqual(status, 401)
        self.assertNotIn("client_secret", answer)

    def test_a_revoked_row_receives_nothing(self):
        # The landed form (GR #2795): the stamp stands
        # until a host re-declaration clears it, and a
        # stamped row's presentation verifies nothing —
        # so it provisions nothing.
        reg, signed = registry(self.root, "muse")
        reg.rows.revoke("muse")
        base = self._serve(reg)
        status, answer = _Http(base, signed["muse"]).call(
            "POST", "/surfaces/credential-bundle", {})
        self.assertEqual(status, 401)
        self.assertNotIn("client_secret", answer)

    def test_a_verified_cloud_presentation_is_refused_in_plain_words(self):
        github = FakeGitHub()
        save_app(self.root, "Iv1.signal", DUMMY_SECRET, "Owner")
        jwks = {"keys": [{"kty": "RSA", "kid": "k1",
                          "n": _num(TEST_N), "e": _num(65537)}]}

        def opener(request, timeout=None):
            if "api.github.com" in request.full_url:
                return github(request, timeout=timeout)
            return io.BytesIO(json.dumps(jwks).encode())

        reg = SurfaceRegistry(MemoryRows(), app_path(self.root), opener=opener)
        now = int(time.time())
        claims = {"iss": "https://api.cursor.com", "aud": "https://serve",
                  "sub": "specimen-cloud", "agent_runtime": "managed",
                  "nbf": now - 60, "exp": now + 240,
                  "repo_urls": ["github.com/o/r"]}
        reg.rows.enroll_first_claims(
            "grok-build", subject="specimen-cloud", audience="https://serve",
            repos=["github.com/o/r"])
        base = self._serve(reg)
        headers = {"Authorization": f"Bearer {_jwt(claims)}",
                   "X-GameRight-Surface": "grok-build"}
        status, answer = _Http(base, headers).call(
            "POST", "/surfaces/credential-bundle", {})
        self.assertEqual(status, 403)
        self.assertIn("cloud-oidc", answer["error"])
        self.assertNotIn("client_secret", answer)


if __name__ == "__main__":
    unittest.main()
