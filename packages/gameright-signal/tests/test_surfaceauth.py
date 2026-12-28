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
from gameright.signal.domainschema.tables_surfaces import SURFACE_ROWS
from gameright.signal.surfaceadapter import adapter_for
from gameright.signal.surfaceauth import SurfaceRegistry, oidc
from gameright.signal.surfaceauth import setup as surfacesetup
from gameright.signal.surfaceauth.registry import SurfaceRows, app_path

from domainservekit import DSN_ENV, _Http, _StubWriter, _bare_serve
from surfaceauthkit import TEST_D, TEST_N, MemoryRows, registry, signed_in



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
    def test_a_verifier_proves_only_its_own_surface(self):
        reg, _ = registry(self.root, "grok-bot", "grok-cli")
        self.assertEqual(reg.verify("grok-bot", "ghu_owner", "v-grok-bot")["desk"], "Grok Bot")
        self.assertIsNone(reg.verify("grok-cli", "ghu_owner", "v-grok-bot"))
        self.assertIsNone(reg.verify("grok-bot", "ghu_owner", ""))
        self.assertIsNone(reg.verify("muse", "ghu_owner", "v-muse"))
        self.assertIsNone(reg.verify("unknown", "ghu_owner", "v-grok-bot"))

    def test_github_attests_the_owner_before_the_row_is_read(self):
        reg, _ = registry(self.root, "grok-bot")
        reg.github.tokens["ghu_other"] = ("Iv1.signal", "stranger")
        reg.github.tokens["ghu_foreign"] = ("Iv1.foreign", "owner")
        with mock.patch.object(reg.rows, "get", side_effect=AssertionError("row read")):
            self.assertIsNone(reg.verify("grok-bot", "ghu_other", "v-grok-bot"))
            self.assertIsNone(reg.verify("grok-bot", "ghu_foreign", "v-grok-bot"))

    def test_the_retired_token_never_reaches_github(self):
        reg, _ = registry(self.root, "grok-bot")
        self.assertIsNone(reg.verify("grok-bot", "Kx9_retired_publish_token", "v-grok-bot"))
        self.assertEqual(reg.github.calls, 0)

    def test_revocation_takes_effect_at_once(self):
        reg, _ = registry(self.root, "grok-bot", "muse")
        self.assertIsNotNone(reg.verify("grok-bot", "ghu_owner", "v-grok-bot"))
        reg.revoke("grok-bot")
        self.assertIsNone(reg.verify("grok-bot", "ghu_owner", "v-grok-bot"))
        self.assertIsNotNone(reg.verify("muse", "ghu_owner", "v-muse"))

    def test_the_four_surfaces(self):
        self.assertEqual([(k, d) for k, _, d, _ in SURFACE_ROWS], [
            ("muse", "Muse"), ("grok-cli", "Grok CLI"), ("grok-build", "Grok Build"), ("grok-bot", "Grok Bot")])
        for key, *_ in SURFACE_ROWS:
            self.assertEqual(adapter_for(key).surface, key)


class OidcTests(_Tmp):
    def setUp(self):
        super().setUp()
        jwks = {"keys": [{"kty": "RSA", "kid": "k1", "n": _num(TEST_N), "e": _num(65537)}]}
        self.reg = SurfaceRegistry(MemoryRows(), app_path(self.root), clock=lambda: 1000.0,
                                   opener=lambda r, timeout=None: io.BytesIO(json.dumps(jwks).encode()))
        self.reg.enroll("grok-build", subject="user:1", audience="https://serve", repos=["github.com/o/r"])
        self.claims = {"iss": oidc.ISSUER, "aud": "https://serve", "sub": "user:1",
                       "agent_runtime": "managed", "nbf": 990, "exp": 1300,
                       "repo_urls": ["github.com/o/r"]}

    def check(self, token):
        row = self.reg.verify("grok-build", token)
        return row and row["key"]

    def test_a_valid_identity_token_verifies(self):
        self.assertEqual(self.check(_jwt(self.claims)), "grok-build")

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
        path, config = surfacesetup.declare("grok-cli", "http://serve/", client_id="Iv1.x")
        said = []
        cred.device_sign_in(path, config, say=said.append, opener=opener,
                            sleep=lambda s: None, clock=lambda: 0.0)
        self.assertIn("ABCD-1234", said[0])
        self.assertEqual(cred._github_token(path, config, opener, clock=lambda: 10.0), "ghu_1")
        self.assertEqual(cred._github_token(path, config, opener, clock=lambda: 90.0), "ghu_2")
        self.assertEqual(sent[-1]["refresh_token"], ["ghr_1"])
        self.assertNotIn("ghu_2", path.read_text())

    def test_setup_keeps_the_verifier_and_prints_its_hash(self):
        path = Path(signed_in(self.root, "grok-cli"))
        cred.verifier_path(path).unlink()
        config = cred.load(str(path))[1]
        text = "\n".join(surfacesetup.sign_in(path, config))
        secret = cred.verifier(path)
        self.assertIn(f"--verifier-hash {cred.verifier_hash(secret)}", text)
        self.assertNotIn(secret, text)
        self.assertEqual(cred.verifier_path(path).stat().st_mode & 0o777, 0o600)
        self.assertEqual(cred.signed_headers(str(path))[1][cred.VERIFIER_HEADER], secret)

    def test_surface_setup_for_grok_build(self):
        token = _jwt({"sub": "user:1", "repo_urls": ["github.com/o/r"]})
        ctx = _ctx(surface="grok-build", serve_url="https://serve")
        with mock.patch.object(cred, "_cloud_token", lambda config: token):
            status, fields = surface_setup_cmd(ctx)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["credential"], cred.CLOUD_OIDC)
        self.assertIn("--subject user:1", "\n".join(ctx.out))
        self.assertNotIn(token, "\n".join(ctx.out))

    def test_enrolment_commands(self):
        (self.root / "deployment.json").write_text("{}")
        (self.root / "gameright-signal.secret").write_text("s3cret\n")
        app = _ctx(action="app")
        surface_cmd(app)
        self.assertIn("GitHub App name: gameright-signal", "\n".join(app.out))
        ctx = _ctx(action="app", deployment=str(self.root), client_id="Iv1.b", owner="Owner")
        self.assertEqual(surface_cmd(ctx)[0], "PASS")
        self.assertNotIn("s3cret", "\n".join(ctx.out))
        reg = SurfaceRegistry(MemoryRows(), app_path(self.root))
        with mock.patch("gameright.signal.commands.surface._registry", lambda d, c: reg):
            ctx = _ctx(action="enroll", deployment=str(self.root), surface="grok-bot",
                       verifier_hash=cred.verifier_hash("v"))
            self.assertEqual(surface_cmd(ctx)[0], "PASS")
            listing = _ctx(action="list", deployment=str(self.root))
            surface_cmd(listing)
            self.assertIn("grok-bot: cloud, desk Grok Bot, github-device, enrolled", listing.out)
            self.assertEqual(surface_cmd(_ctx(action="revoke", deployment=str(self.root),
                                              surface="grok-bot"))[0], "PASS")


@unittest.skipUnless(os.environ.get(DSN_ENV), f"{DSN_ENV} is not set")
class LayerRowsTests(unittest.TestCase):
    def test_the_layer_holds_the_surface_rows(self):
        import uuid

        import psycopg
        from psycopg import conninfo, sql

        from gameright.signal import domainschema

        dsn = os.environ[DSN_ENV]
        name = f"gr_surfaces_{uuid.uuid4().hex[:8]}"
        with psycopg.connect(dsn, autocommit=True) as maint:
            maint.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
            try:
                scratch = conninfo.make_conninfo(dsn, dbname=name)
                with psycopg.connect(scratch) as db:
                    domainschema.apply_schema(db)
                rows = SurfaceRows(lambda: psycopg.connect(scratch))
                self.assertEqual({r["key"] for r in rows.all()}, {k for k, *_ in SURFACE_ROWS})
                rows.enroll("muse", verifier_hash=cred.verifier_hash("v"))
                self.assertTrue(rows.get("muse")["enrolled"])
                rows.enroll("grok-build", subject="user:1", audience="https://s", repos=["github.com/o/r"])
                self.assertEqual(rows.get("grok-build")["repos"], ["github.com/o/r"])
                self.assertTrue(rows.revoke("muse"))
                self.assertFalse(rows.get("muse")["enrolled"])
            finally:
                maint.execute(sql.SQL("DROP DATABASE {} WITH (FORCE)").format(sql.Identifier(name)))


class ServeTests(_Tmp):
    def setUp(self):
        super().setUp()
        self.reg, self.signed = registry(self.root, "grok-bot")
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
        self.assertEqual(self.events[0]["sub_contact"], "Grok Bot")
        _, answer = client.call("POST", "/observations", {"kind": "started", "worker": "w"})
        self.assertEqual((answer["surface"], answer["default_desk"]), ("grok-bot", "Grok Bot"))

    def test_publish_uses_the_configured_surface(self):
        config = signed_in(self.root, "grok-bot", self.base)
        status, _ = publish_cmd(_ctx(type="worker.started", surface=config, worker="w",
                                     source_key="k2"))
        self.assertEqual(status, "PASS")
        self.assertEqual(self.events[0]["sub_contact"], "Grok Bot")

    def test_an_observation_is_attributed_to_its_surface(self):
        event = normalize_observation({"kind": "started", "worker": "w", "refs": {"surface": "x"}},
                                      default_desk="D", surface="grok-build")
        self.assertEqual(event.ingress, "grok-build")
        self.assertEqual(event.refs["surface"], "grok-build")
        self.assertTrue(event.source_key.startswith("grok-build:"))


if __name__ == "__main__":
    unittest.main()
