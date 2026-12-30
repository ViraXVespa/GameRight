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
from gameright.signal.domainschema.tables_surfaces import PERSONA_ROWS, SURFACE_ROWS
from gameright.signal.surfaceadapter import adapter_for
from gameright.signal.surfaceauth import SurfaceRegistry, oidc
from gameright.signal.surfaceauth import setup as surfacesetup
from gameright.signal.surfaceauth.registry import SurfaceRows, app_path, save_app

from domainservekit import DSN_ENV, _Http, _StubWriter, _bare_serve
from surfaceauthkit import TEST_D, TEST_N, FakeGitHub, MemoryRows, registry, signed_in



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
        # muse's row stands unenrolled in this registry: its
        # first verified presentation enrols its own verifier
        # (GR #2406), and another surface's verifier is then
        # refused against the enrolled row.
        self.assertEqual(reg.verify("muse", "ghu_owner", "v-muse")["desk"], "Muse")
        self.assertIsNone(reg.verify("muse", "ghu_owner", "v-grok-bot"))
        self.assertIsNone(reg.verify("unknown", "ghu_owner", "v-grok-bot"))

    def test_the_app_check_refuses_before_the_row_is_read(self):
        # The separated checks (GR #2766): the App check
        # attests the token's login before the row is
        # read — a foreign App's token is refused there,
        # whoever it attests — and the identity check
        # then reads the attested login against the
        # row's recorded login alone, so a stranger's
        # token, minted by the one App for another
        # GitHub user, is refused against the row.
        reg, _ = registry(self.root, "grok-bot")
        reg.github.tokens["ghu_foreign"] = ("Iv1.foreign", "owner")
        with mock.patch.object(reg.rows, "get", side_effect=AssertionError("row read")):
            self.assertIsNone(reg.verify("grok-bot", "ghu_foreign", "v-grok-bot"))
        reg.github.tokens["ghu_other"] = ("Iv1.signal", "stranger")
        self.assertIsNone(reg.verify("grok-bot", "ghu_other", "v-grok-bot"))
        self.assertIsNotNone(reg.verify("grok-bot", "ghu_owner", "v-grok-bot"))

    def test_the_retired_token_never_reaches_github(self):
        reg, _ = registry(self.root, "grok-bot")
        self.assertIsNone(reg.verify("grok-bot", "Kx9_retired_publish_token", "v-grok-bot"))
        self.assertEqual(reg.github.calls, 0)

    def test_revocation_clears_the_binding_at_once(self):
        # The ruled form (GR #2406): revocation clears the
        # binding the moment it lands — the row stands
        # unenrolled, its hash gone. The stamp's form
        # (GR #2795): the revoked row enrols nothing at
        # its own next presentation, however sound — the
        # stamp tells revocation apart from a row that
        # never enrolled — until a host re-declaration
        # clears it, when the next verified presentation
        # enrols the binding it presents, the revoked one
        # refused from then on.
        reg, _ = registry(self.root, "grok-bot", "muse")
        self.assertIsNotNone(reg.verify("grok-bot", "ghu_owner", "v-grok-bot"))
        reg.revoke("grok-bot")
        row = reg.rows.get("grok-bot")
        self.assertFalse(row["enrolled"])
        self.assertIsNone(row["verifier_hash"])
        self.assertIsNotNone(row["revoked_at"])
        self.assertIsNone(reg.verify("grok-bot", "ghu_owner", "v-grok-bot-rotated"))
        reg.enroll("grok-bot", type_name="grok-bot")
        self.assertIsNone(reg.rows.get("grok-bot")["revoked_at"])
        self.assertIsNotNone(reg.verify("grok-bot", "ghu_owner", "v-grok-bot-rotated"))
        self.assertIsNone(reg.verify("grok-bot", "ghu_owner", "v-grok-bot"))
        self.assertIsNotNone(reg.verify("muse", "ghu_owner", "v-muse"))

    def test_the_four_surfaces(self):
        self.assertEqual([(k, d) for k, _, d, _ in SURFACE_ROWS], [
            ("muse", "Muse"), ("grok-cli", "Grok CLI"), ("grok-build", "Grok Build"), ("grok-bot", "Grok Bot")])
        for key, *_ in SURFACE_ROWS:
            self.assertEqual(adapter_for(key).surface, key)


class FirstPresentationTests(_Tmp):
    """Enrolment at first verified presentation (GR #2406,
    slice 1): a credential row carrying no hash enrols the
    hash of the verifier its first verified request
    presents, and nothing else enrols it."""

    def setUp(self):
        super().setUp()
        self.github = FakeGitHub()
        save_app(self.root, "Iv1.signal", "secret-Iv1.signal", "Owner")
        self.rows = MemoryRows()
        self.reg = SurfaceRegistry(self.rows, app_path(self.root), opener=self.github)
        self.github.tokens["ghu_owner"] = ("Iv1.signal", "owner")
        self.github.tokens["ghu_other"] = ("Iv1.signal", "stranger")

    def test_the_first_verified_presentation_enrols(self):
        row = self.reg.verify("grok-cli", "ghu_owner", "v-grok-cli")
        self.assertEqual(row["desk"], "Grok CLI")
        standing = self.rows.get("grok-cli")
        self.assertTrue(standing["enrolled"])
        self.assertEqual(standing["verifier_hash"], cred.verifier_hash("v-grok-cli"))
        # From that presentation on, the row's hash governs.
        self.assertIsNotNone(self.reg.verify("grok-cli", "ghu_owner", "v-grok-cli"))
        self.assertIsNone(self.reg.verify("grok-cli", "ghu_owner", "v-other"))

    def test_an_unattested_token_enrols_nothing(self):
        self.assertIsNone(self.reg.verify("grok-cli", "ghu_other", "v-grok-cli"))
        self.assertFalse(self.rows.get("grok-cli")["enrolled"])

    def test_a_presentation_with_no_verifier_enrols_nothing(self):
        self.assertIsNone(self.reg.verify("grok-cli", "ghu_owner", ""))
        self.assertFalse(self.rows.get("grok-cli")["enrolled"])

    def test_an_undeclared_surface_enrols_nothing(self):
        self.assertIsNone(self.reg.verify("unknown", "ghu_owner", "v-unknown"))
        self.assertIsNone(self.rows.get("unknown"))

    def test_enrolment_needs_the_credential_leg(self):
        # grok-build's row is cloud-oidc: a device-leg
        # presentation against it enrols nothing (the OIDC
        # leg's recording is slice 2's, not this slice's).
        self.assertIsNone(self.reg.verify("grok-build", "ghu_owner", "v-grok-build"))
        self.assertFalse(self.rows.get("grok-build")["enrolled"])

    def test_a_first_signed_write_enrols_at_the_serve(self):
        writer = _StubWriter()
        serve = _bare_serve(writer)
        serve.route_event = lambda e: (["ok"], [])
        server = ThreadingHTTPServer(
            ("127.0.0.1", 0), make_domain_handler(serve, self.reg, "s"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        base = f"http://127.0.0.1:{server.server_address[1]}"
        event = {"type": "worker.started", "source_key": "k", "worker": "w"}
        refused = _Http(base, signed=cred.headers({"surface": "grok-bot"}, "ghu_other", "v-grok-bot"))
        self.assertEqual(refused.call("POST", "/events", event)[0], 401)
        self.assertFalse(self.rows.get("grok-bot")["enrolled"])
        client = _Http(base, signed=cred.headers({"surface": "grok-cli"}, "ghu_owner", "v-grok-cli"))
        self.assertEqual(client.call("POST", "/events", event)[0], 202)
        standing = self.rows.get("grok-cli")
        self.assertTrue(standing["enrolled"])
        self.assertEqual(standing["verifier_hash"], cred.verifier_hash("v-grok-cli"))

    def test_the_race_loser_is_checked_against_the_winners_hash(self):
        class RacingRows(MemoryRows):
            def enroll_first(self, key, *, verifier_hash):
                # A rival presentation lands first.
                super().enroll_first(key, verifier_hash=cred.verifier_hash("v-rival"))
                return super().enroll_first(key, verifier_hash=verifier_hash)

        reg = SurfaceRegistry(RacingRows(), app_path(self.root), opener=self.github)
        self.assertIsNone(reg.verify("grok-cli", "ghu_owner", "v-grok-cli"))
        self.assertIsNotNone(reg.verify("grok-cli", "ghu_owner", "v-rival"))


class FirstPresentationOidcTests(_Tmp):
    """Enrolment at first verified presentation (GR #2406,
    slice 2): a cloud-oidc row carrying no claims records
    the subject, audience and repositories of the first
    token that verifies, and every later token is checked
    against the recorded claims."""

    def setUp(self):
        super().setUp()
        jwks = {"keys": [{"kty": "RSA", "kid": "k1", "n": _num(TEST_N), "e": _num(65537)}]}
        self.rows = MemoryRows()
        self.opener = lambda r, timeout=None: io.BytesIO(json.dumps(jwks).encode())
        self.reg = SurfaceRegistry(self.rows, app_path(self.root), clock=lambda: 1000.0,
                                   opener=self.opener)
        self.claims = {"iss": oidc.ISSUER, "aud": "https://serve", "sub": "user:562959571",
                       "agent_runtime": "managed", "nbf": 990, "exp": 1300,
                       "repo_urls": ["github.com/o/r"]}

    def check(self, token):
        row = self.reg.verify("grok-build", token)
        return row and row["key"]

    def test_the_first_verified_token_records_its_claims(self):
        self.assertEqual(self.check(_jwt(self.claims)), "grok-build")
        standing = self.rows.get("grok-build")
        self.assertTrue(standing["enrolled"])
        self.assertEqual(standing["subject"], "user:562959571")
        self.assertEqual(standing["audience"], "https://serve")
        self.assertEqual(standing["repos"], ["github.com/o/r"])
        # From that presentation on, the recorded claims govern.
        self.assertEqual(self.check(_jwt(self.claims)), "grok-build")

    def test_a_later_token_with_different_claims_is_refused(self):
        self.assertEqual(self.check(_jwt(self.claims)), "grok-build")
        for change in ({"sub": "user:2"}, {"aud": "https://other"},
                       {"repo_urls": ["github.com/o/r", "github.com/o/x"]}, {"repo_urls": []}):
            self.assertIsNone(self.check(_jwt({**self.claims, **change})), change)
        # The recorded claims stand as the first token left them.
        standing = self.rows.get("grok-build")
        self.assertEqual(standing["subject"], "user:562959571")
        self.assertEqual(standing["repos"], ["github.com/o/r"])

    def test_a_token_that_does_not_verify_enrols_nothing(self):
        head, _, sig = _jwt(self.claims).split(".")
        body = _b64(json.dumps({**self.claims, "exp": 9999}).encode())
        for token in (f"{head}.{body}.{sig}", _jwt(self.claims, alg="none"), "not-a-jwt",
                      _jwt({**self.claims, "iss": "https://evil"}),
                      _jwt({**self.claims, "agent_runtime": "self_hosted"}),
                      _jwt({**self.claims, "exp": 999})):
            self.assertIsNone(self.check(token), token[:24])
        self.assertFalse(self.rows.get("grok-build")["enrolled"])

    def test_a_token_with_no_claims_to_record_enrols_nothing(self):
        for drop in ("sub", "aud", "repo_urls"):
            claims = {k: v for k, v in self.claims.items() if k != drop}
            self.assertIsNone(self.check(_jwt(claims)), drop)
        self.assertIsNone(self.check(_jwt({**self.claims, "repo_urls": []})))
        self.assertFalse(self.rows.get("grok-build")["enrolled"])

    def test_a_device_presentation_against_the_oidc_row_records_nothing(self):
        github = FakeGitHub()
        save_app(self.root, "Iv1.signal", "secret-Iv1.signal", "Owner")
        github.tokens["ghu_owner"] = ("Iv1.signal", "owner")
        reg = SurfaceRegistry(self.rows, app_path(self.root), opener=github)
        self.assertIsNone(reg.verify("grok-build", "ghu_owner", "v-grok-build"))
        self.assertFalse(self.rows.get("grok-build")["enrolled"])

    def test_the_race_loser_is_checked_against_the_winners_claims(self):
        class RacingRows(MemoryRows):
            def enroll_first_claims(self, key, *, subject, audience, repos):
                # A rival presentation lands first.
                super().enroll_first_claims(key, subject="user:rival", audience=audience, repos=repos)
                return super().enroll_first_claims(key, subject=subject, audience=audience, repos=repos)

        reg = SurfaceRegistry(RacingRows(), app_path(self.root), clock=lambda: 1000.0,
                              opener=self.opener)
        self.assertIsNone(reg.verify("grok-build", _jwt(self.claims)))
        rival = {**self.claims, "sub": "user:rival"}
        self.assertEqual(reg.verify("grok-build", _jwt(rival))["key"], "grok-build")


class HostEnrollReformTests(_Tmp):
    """The host enroll re-formed as revocation-and-confirmation
    (GR #2406, slice 3): the act writes no binding — on a row
    standing enrolled it records the operator's confirmation
    with the binding unaltered, on a row standing unenrolled
    it enrols nothing by itself, and a declaration stands the
    row configured and unenrolled until the surface's first
    verified presentation."""

    def setUp(self):
        super().setUp()
        self.github = FakeGitHub()
        save_app(self.root, "Iv1.signal", "secret-Iv1.signal", "Owner")
        self.rows = MemoryRows()
        self.reg = SurfaceRegistry(self.rows, app_path(self.root), opener=self.github)
        self.github.tokens["ghu_owner"] = ("Iv1.signal", "owner")

    def test_enroll_confirms_an_enrolled_row_without_altering_its_binding(self):
        self.assertIsNotNone(self.reg.verify("grok-bot", "ghu_owner", "v-grok-bot"))
        before = self.rows.get("grok-bot")
        self.assertIsNone(before["confirmed_at"])
        row = self.reg.enroll("grok-bot")
        self.assertIsNotNone(row["confirmed_at"])
        for field in ("verifier_hash", "subject", "audience", "repos", "enrolled"):
            self.assertEqual(row[field], before[field], field)
        # The confirmed row's credential still governs as it stood.
        self.assertIsNotNone(self.reg.verify("grok-bot", "ghu_owner", "v-grok-bot"))
        self.assertIsNone(self.reg.verify("grok-bot", "ghu_owner", "v-other"))

    def test_enroll_confirms_an_enrolled_oidc_row_without_altering_its_claims(self):
        self.rows.enroll_first_claims("grok-build", subject="user:1", audience="https://serve",
                                      repos=["github.com/o/r"])
        row = self.reg.enroll("grok-build")
        self.assertIsNotNone(row["confirmed_at"])
        self.assertEqual((row["subject"], row["audience"], row["repos"]),
                         ("user:1", "https://serve", ["github.com/o/r"]))

    def test_enroll_on_an_unenrolled_row_enrols_nothing(self):
        with self.assertRaises(ValueError):
            self.reg.enroll("grok-cli")
        row = self.rows.get("grok-cli")
        self.assertFalse(row["enrolled"])
        self.assertIsNone(row["verifier_hash"])
        self.assertIsNone(row["confirmed_at"])

    def test_enroll_on_an_undeclared_surface_enrols_nothing(self):
        with self.assertRaises(ValueError):
            self.reg.enroll("unknown")
        self.assertIsNone(self.rows.get("unknown"))

    def test_enroll_declares_a_row_without_enrolling_it(self):
        row = self.reg.enroll("new-surface", shape="local", desk="New Desk",
                              credential="github-device")
        self.assertEqual((row["shape"], row["desk"], row["credential"]),
                         ("local", "New Desk", "github-device"))
        self.assertFalse(row["enrolled"])
        self.assertIsNone(row["verifier_hash"])
        # Its enrolment completes at its first verified presentation.
        self.assertIsNotNone(self.reg.verify("new-surface", "ghu_owner", "v-new"))
        self.assertEqual(self.rows.get("new-surface")["verifier_hash"],
                         cred.verifier_hash("v-new"))

    def test_revocation_clears_the_confirmation_with_the_binding(self):
        self.assertIsNotNone(self.reg.verify("grok-bot", "ghu_owner", "v-grok-bot"))
        self.reg.enroll("grok-bot")
        self.assertIsNotNone(self.rows.get("grok-bot")["confirmed_at"])
        self.assertTrue(self.reg.revoke("grok-bot"))
        row = self.rows.get("grok-bot")
        self.assertFalse(row["enrolled"])
        self.assertIsNone(row["confirmed_at"])
        # Under the stamp (GR #2795) the surface's next
        # presentation enrols nothing; a host
        # re-declaration clears the stamp, and the
        # presentation after it re-enrols the row —
        # unconfirmed, as a fresh enrolment stands.
        self.assertIsNone(self.reg.verify("grok-bot", "ghu_owner", "v-grok-bot-rotated"))
        self.reg.enroll("grok-bot", type_name="grok-bot")
        self.assertIsNotNone(self.reg.verify("grok-bot", "ghu_owner", "v-grok-bot-rotated"))
        self.assertIsNone(self.rows.get("grok-bot")["confirmed_at"])


class PersonaDeclarationTests(_Tmp):
    """Personas in a persona shape (GR #2271, slice 2): a
    persona is declared on its host through the standing
    enroll act, holds no credential of its own, and its
    enrolment completes at its host surface's verified
    presentation — the host's revocation unenroling it
    with the host's own binding."""

    def setUp(self):
        super().setUp()
        self.github = FakeGitHub()
        save_app(self.root, "Iv1.signal", "secret-Iv1.signal", "Owner")
        self.rows = MemoryRows()
        self.reg = SurfaceRegistry(self.rows, app_path(self.root), opener=self.github)
        self.github.tokens["ghu_owner"] = ("Iv1.signal", "owner")

    def _declare(self, key="graphpaw"):
        return self.reg.enroll(
            key, shape="persona", desk="Refactorer", host="grok-bot")

    def test_a_persona_declares_on_its_host(self):
        row = self._declare()
        self.assertEqual(row["shape"], "persona")
        self.assertEqual(row["host"], "grok-bot")
        self.assertEqual(row["desk"], "Refactorer")
        # The credential defaults to the host's method —
        # the presentation form that will enrol it.
        self.assertEqual(row["credential"], "github-device")
        self.assertFalse(row["enrolled"])

    def test_the_hosts_presentation_enrols_its_personas(self):
        self._declare()
        self.assertIsNotNone(self.reg.verify("grok-bot", "ghu_owner", "v-grok-bot"))
        self.assertTrue(self.rows.get("graphpaw")["enrolled"])
        # And from that presentation on, the persona's
        # stamp stands under the registry's own read.
        self.assertTrue(self.rows.get("grok-bot")["enrolled"])

    def test_a_persona_declared_after_enrols_at_the_next_presentation(self):
        self.assertIsNotNone(self.reg.verify("grok-bot", "ghu_owner", "v-grok-bot"))
        self._declare()
        self.assertFalse(self.rows.get("graphpaw")["enrolled"])
        self.assertIsNotNone(self.reg.verify("grok-bot", "ghu_owner", "v-grok-bot"))
        self.assertTrue(self.rows.get("graphpaw")["enrolled"])

    def test_the_hosts_revocation_unenrols_its_personas(self):
        self._declare()
        self.assertIsNotNone(self.reg.verify("grok-bot", "ghu_owner", "v-grok-bot"))
        self.assertTrue(self.rows.get("graphpaw")["enrolled"])
        self.assertTrue(self.reg.revoke("grok-bot"))
        self.assertFalse(self.rows.get("graphpaw")["enrolled"])
        # The persona row itself stands, declared.
        self.assertEqual(self.rows.get("graphpaw")["shape"], "persona")

    def test_a_persona_whose_host_stands_nowhere_is_refused(self):
        with self.assertRaises(ValueError):
            self.reg.enroll("stray", shape="persona", desk="Refactorer",
                            host="no-such-surface")
        self.assertIsNone(self.rows.get("stray"))

    def test_a_personas_host_is_never_another_persona(self):
        self._declare("refactorer")
        with self.assertRaises(ValueError):
            self.reg.enroll("nested", shape="persona", desk="Refactorer",
                            host="refactorer")
        self.assertIsNone(self.rows.get("nested"))

    def test_a_host_named_on_a_surface_shape_is_refused(self):
        with self.assertRaises(ValueError):
            self.reg.enroll("fresh", shape="local", desk="Fresh",
                            host="grok-bot")
        self.assertIsNone(self.rows.get("fresh"))


class OidcTests(_Tmp):
    def setUp(self):
        super().setUp()
        jwks = {"keys": [{"kty": "RSA", "kid": "k1", "n": _num(TEST_N), "e": _num(65537)}]}
        self.reg = SurfaceRegistry(MemoryRows(), app_path(self.root), clock=lambda: 1000.0,
                                   opener=lambda r, timeout=None: io.BytesIO(json.dumps(jwks).encode()))
        self.reg.rows.enroll_first_claims("grok-build", subject="user:1", audience="https://serve",
                                          repos=["github.com/o/r"])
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
        self.assertIn(cred.verifier_hash(secret), text)
        self.assertNotIn("surface enroll", text)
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
        self.assertIn("subject user:1", "\n".join(ctx.out))
        self.assertNotIn("surface enroll", "\n".join(ctx.out))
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
            # The re-formed enroll act (GR #2406, slice 3): a
            # hash offered to it binds nothing, and the bare
            # act enrols no unenrolled row by itself.
            ctx = _ctx(action="enroll", deployment=str(self.root), surface="grok-bot",
                       verifier_hash=cred.verifier_hash("v"))
            self.assertEqual(surface_cmd(ctx)[0], "FAIL")
            self.assertFalse(reg.rows.get("grok-bot")["enrolled"])
            ctx = _ctx(action="enroll", deployment=str(self.root), surface="grok-bot")
            self.assertEqual(surface_cmd(ctx)[0], "FAIL")
            self.assertFalse(reg.rows.get("grok-bot")["enrolled"])
            # The binding stands by a verified presentation;
            # the enroll act then records the confirmation.
            reg.rows.enroll_first("grok-bot", verifier_hash=cred.verifier_hash("v"))
            ctx = _ctx(action="enroll", deployment=str(self.root), surface="grok-bot")
            self.assertEqual(surface_cmd(ctx)[0], "PASS")
            self.assertIn("confirmed grok-bot", "\n".join(ctx.out))
            self.assertIsNotNone(reg.rows.get("grok-bot")["confirmed_at"])
            listing = _ctx(action="list", deployment=str(self.root))
            surface_cmd(listing)
            self.assertIn("grok-bot: cloud, desk Grok Bot, github-device, enrolled, type grok-bot", listing.out)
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
                self.assertEqual({r["key"] for r in rows.all()},
                                 {k for k, *_ in SURFACE_ROWS} | {k for k, *_ in PERSONA_ROWS})
                self.assertTrue(rows.enroll_first("muse", verifier_hash=cred.verifier_hash("v")))
                self.assertTrue(rows.get("muse")["enrolled"])
                self.assertTrue(rows.confirm("muse"))
                self.assertIsNotNone(rows.get("muse")["confirmed_at"])
                self.assertFalse(rows.confirm("grok-cli"))
                digest = cred.verifier_hash("v-first")
                self.assertTrue(rows.enroll_first("grok-cli", verifier_hash=digest))
                standing = rows.get("grok-cli")
                self.assertTrue(standing["enrolled"])
                self.assertEqual(standing["verifier_hash"], digest)
                self.assertFalse(rows.enroll_first(
                    "grok-cli", verifier_hash=cred.verifier_hash("v-second")))
                self.assertEqual(rows.get("grok-cli")["verifier_hash"], digest)
                self.assertTrue(rows.enroll_first_claims(
                    "grok-build", subject="user:1", audience="https://s", repos=["github.com/o/r"]))
                self.assertEqual(rows.get("grok-build")["repos"], ["github.com/o/r"])
                rows.revoke("grok-build")
                self.assertTrue(rows.enroll_first_claims(
                    "grok-build", subject="user:9", audience="https://s9", repos=["github.com/o/z"]))
                standing = rows.get("grok-build")
                self.assertTrue(standing["enrolled"])
                self.assertEqual(standing["subject"], "user:9")
                self.assertEqual(standing["audience"], "https://s9")
                self.assertEqual(standing["repos"], ["github.com/o/z"])
                self.assertFalse(rows.enroll_first_claims(
                    "grok-build", subject="user:10", audience="https://s10", repos=["github.com/o/y"]))
                self.assertEqual(rows.get("grok-build")["subject"], "user:9")
                self.assertTrue(rows.revoke("muse"))
                self.assertFalse(rows.get("muse")["enrolled"])
                self.assertIsNone(rows.get("muse")["confirmed_at"])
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
