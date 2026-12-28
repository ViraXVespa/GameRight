"""Surface authentication (GR #2322): a credential verifies the
surface a request declares, and nothing else is accepted."""
from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import tempfile
import threading
import unittest
import urllib.parse
from http.server import ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from gameright.core import surfacecredential as cred
from gameright.signal.commands import publish_cmd, surface_cmd, surface_setup_cmd
from gameright.signal.grokbotdriver import normalize_observation
from gameright.signal.publish import make_domain_handler
from gameright.signal.surfaceadapter import driver_setup
from gameright.signal.surfaceauth import SurfaceRegistry, oidc
from gameright.signal.surfaceauth import setup as surfacesetup

from domainservekit import _Http, _StubWriter, _bare_serve
from surfaceauthkit import TEST_D, TEST_N, registry, signed_in

# Command coverage: "signal surface", "signal surface-setup".


def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def _num(n: int) -> str:
    return _b64(n.to_bytes((n.bit_length() + 7) // 8, "big"))


def _jwt(claims: dict, alg: str = "RS256") -> str:
    head = _b64(json.dumps({"alg": alg, "kid": "k1"}).encode())
    body = _b64(json.dumps(claims).encode())
    signing = f"{head}.{body}".encode()
    digest = oidc._SHA256_INFO + hashlib.sha256(signing).digest()
    padded = b"\x00\x01" + b"\xff" * (256 - len(digest) - 3) + b"\x00" + digest
    sig = pow(int.from_bytes(padded, "big"), TEST_D, TEST_N).to_bytes(256, "big")
    return f"{head}.{body}.{_b64(sig)}"


def _ctx(**args):
    return SimpleNamespace(args=SimpleNamespace(**args), out=[])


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


class RegistryTests(_Tmp):
    def test_a_credential_verifies_only_its_own_surface(self):
        reg, _ = registry(self.root, "grok-bot", "grok-build")
        self.assertEqual(reg.verify("grok-bot", "ghu_grok-bot"), "grok-bot")
        self.assertIsNone(reg.verify("grok-build", "ghu_grok-bot"))
        self.assertIsNone(reg.verify("unknown", "ghu_grok-bot"))
        self.assertIsNone(reg.verify("", "ghu_grok-bot"))

    def test_another_github_user_is_refused(self):
        reg, _ = registry(self.root, "grok-bot")
        reg.github.tokens["ghu_other"] = ("Iv1.grok-bot", "stranger")
        self.assertIsNone(reg.verify("grok-bot", "ghu_other"))

    def test_the_retired_token_never_reaches_github(self):
        reg, _ = registry(self.root, "grok-bot")
        self.assertIsNone(reg.verify("grok-bot", "Kx9_retired_publish_token"))
        self.assertEqual(reg.github.calls, 0)

    def test_revocation_takes_effect_on_the_running_registry(self):
        reg, _ = registry(self.root, "grok-bot", "muse")
        self.assertEqual(reg.verify("grok-bot", "ghu_grok-bot"), "grok-bot")
        SurfaceRegistry(self.root / "surfaces.json").revoke("grok-bot")
        self.assertIsNone(reg.verify("grok-bot", "ghu_grok-bot"))
        self.assertEqual(reg.verify("muse", "ghu_muse"), "muse")

    def test_one_app_cannot_serve_two_surfaces(self):
        reg, _ = registry(self.root, "grok-bot")
        entry = dict(reg.entries()["grok-bot"])
        with self.assertRaises(ValueError):
            reg.enroll("muse", entry)


class OidcTests(_Tmp):
    def setUp(self):
        super().setUp()
        jwks = {"keys": [{"kty": "RSA", "kid": "k1", "n": _num(TEST_N), "e": _num(65537)}]}
        self.reg = SurfaceRegistry(self.root / "surfaces.json", clock=lambda: 1000.0,
                                   opener=lambda r, timeout=None: io.BytesIO(json.dumps(jwks).encode()))
        self.reg.enroll("grok-build-cloud", {
            "shape": "cloud", "desk": "Grok Build Cloud", "credential": cred.CLOUD_OIDC,
            "subject": "user:1", "audience": "https://serve", "repos": ["github.com/o/r"]})
        self.claims = {"iss": oidc.ISSUER, "aud": "https://serve", "sub": "user:1",
                       "agent_runtime": "managed", "nbf": 990, "exp": 1300,
                       "repo_urls": ["github.com/o/r"]}

    def check(self, token):
        return self.reg.verify("grok-build-cloud", token)

    def test_a_valid_identity_token_verifies(self):
        self.assertEqual(self.check(_jwt(self.claims)), "grok-build-cloud")

    def test_wrong_claims_are_refused(self):
        for change in ({"aud": "https://other"}, {"sub": "user:2"}, {"iss": "https://evil"},
                       {"exp": 999}, {"agent_runtime": "self_hosted"},
                       {"repo_urls": ["github.com/o/r", "github.com/o/x"]}, {"repo_urls": []}):
            self.assertIsNone(self.check(_jwt({**self.claims, **change})), change)

    def test_a_forged_token_is_refused(self):
        head, _, sig = _jwt(self.claims).split(".")
        body = _b64(json.dumps({**self.claims, "exp": 9999}).encode())
        self.assertIsNone(self.check(f"{head}.{body}.{sig}"))
        self.assertIsNone(self.check(_jwt(self.claims, alg="none")))
        self.assertIsNone(self.check("not-a-jwt"))


class ClientTests(_Tmp):
    def test_device_sign_in_and_refresh(self):
        answers = [{"device_code": "d", "user_code": "ABCD-1234", "interval": 1, "expires_in": 900},
                   {"error": "authorization_pending"},
                   {"access_token": "ghu_1", "expires_in": 100, "refresh_token": "ghr_1"},
                   {"access_token": "ghu_2", "expires_in": 100, "refresh_token": "ghr_2"}]
        sent = []

        def opener(request, timeout=None):
            sent.append(urllib.parse.parse_qs(request.data.decode()))
            return io.BytesIO(json.dumps(answers.pop(0)).encode())
        path, config = surfacesetup.declare("grok-build", "http://serve/", client_id="Iv1.x")
        said = []
        cred.device_sign_in(path, config, say=said.append, opener=opener,
                            sleep=lambda s: None, clock=lambda: 0.0)
        self.assertIn("ABCD-1234", said[0])
        self.assertEqual(cred._github_token(path, config, opener, clock=lambda: 10.0), "ghu_1")
        self.assertEqual(cred._github_token(path, config, opener, clock=lambda: 90.0), "ghu_2")
        self.assertEqual(sent[-1]["refresh_token"], ["ghr_1"])
        self.assertNotIn("ghu_2", path.read_text())

    def test_the_driver_declares_the_credential(self):
        self.assertEqual(driver_setup("grok-bot")["credential"], cred.GITHUB_DEVICE)
        self.assertEqual(driver_setup("grok-build-cloud")["credential"], cred.CLOUD_OIDC)
        with self.assertRaises(ValueError):
            driver_setup("nobody")

    def test_surface_setup_for_the_cloud_driver(self):
        token = _jwt({"sub": "user:1", "repo_urls": ["github.com/o/r"]})
        ctx = _ctx(surface="grok-build-cloud", serve_url="https://serve")
        with mock.patch.object(cred, "_cloud_token", lambda config: token):
            status, fields = surface_setup_cmd(ctx)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["desk"], "Grok Build Cloud")
        self.assertIn("--subject user:1", "\n".join(ctx.out))
        self.assertNotIn(token, "\n".join(ctx.out))

    def test_enrolment_commands(self):
        (self.root / "deployment.json").write_text("{}")
        secret = self.root / "secret"
        secret.write_text("s3cret\n")
        ctx = _ctx(action="enroll", deployment=str(self.root), surface="grok-bot",
                   client_id="Iv1.b", client_secret_file=str(secret), owner="Owner")
        self.assertEqual(surface_cmd(ctx)[0], "PASS")
        self.assertNotIn("s3cret", "\n".join(ctx.out))
        listing = _ctx(action="list", deployment=str(self.root))
        self.assertEqual(surface_cmd(listing)[1]["surfaces"], "grok-bot")
        self.assertEqual(surface_cmd(_ctx(action="revoke", deployment=str(self.root),
                                          surface="grok-bot"))[0], "PASS")
        app = _ctx(action="app", surface="grok-bot")
        surface_cmd(app)
        self.assertIn("Enable Device Flow: on", "\n".join(app.out))


class ServeTests(_Tmp):
    def setUp(self):
        super().setUp()
        self.reg, self.signed = registry(self.root, "grok-bot", desk="Grok")
        self.events = []
        writer = _StubWriter()
        serve = _bare_serve(writer)
        serve.route_event = lambda e: (self.events.append(e) or ["ok"], [])
        serve.deliveries = lambda desk=None: []
        serve.claims = lambda: []
        serve.ack_deliveries = lambda ids, desk=None: 0
        serve.write_observations = lambda items, **kw: {"accepted": len(items), **kw}
        server = ThreadingHTTPServer(("127.0.0.1", 0), make_domain_handler(serve, self.reg, "s"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.base = f"http://127.0.0.1:{server.server_address[1]}"

    def test_every_gated_route_refuses_the_retired_token(self):
        for headers in ({"Authorization": "Bearer retired"},
                        {"Authorization": "Bearer retired", cred.SURFACE_HEADER: "grok-bot"}):
            client = _Http(self.base, signed=headers)
            for method, path in (("POST", "/events"), ("POST", "/observations"),
                                 ("POST", "/deliveries/ack"), ("GET", "/deliveries"),
                                 ("GET", "/claims"), ("GET", "/tail")):
                self.assertEqual(client.call(method, path, {} if method == "POST" else None)[0], 401, path)

    def test_writes_carry_the_verified_surface(self):
        client = _Http(self.base, signed=self.signed["grok-bot"])
        status, _ = client.call("POST", "/events", {"type": "worker.started", "source_key": "k",
                                                    "worker": "w", "ingress": "someone-else"})
        self.assertEqual(status, 202)
        self.assertEqual(self.events[0]["ingress"], "grok-bot")
        self.assertEqual(self.events[0]["sub_contact"], "Grok")
        _, answer = client.call("POST", "/observations", {"kind": "started", "worker": "w"})
        self.assertEqual((answer["surface"], answer["default_desk"]), ("grok-bot", "Grok"))

    def test_publish_uses_the_configured_surface(self):
        config = signed_in(self.root, "grok-bot", self.base, desk="Grok")
        status, _ = publish_cmd(_ctx(type="worker.started", surface=config, worker="w",
                                     source_key="k2"))
        self.assertEqual(status, "PASS")
        self.assertEqual(self.events[0]["sub_contact"], "Grok")

    def test_an_observation_is_attributed_to_its_surface(self):
        event = normalize_observation({"kind": "started", "worker": "w", "refs": {"surface": "x"}},
                                      default_desk="D", surface="grok-build-cloud")
        self.assertEqual(event.ingress, "grok-build-cloud")
        self.assertEqual(event.refs["surface"], "grok-build-cloud")
        self.assertTrue(event.source_key.startswith("grok-build-cloud:"))


if __name__ == "__main__":
    unittest.main()
