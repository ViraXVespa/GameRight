"""GR #2795's specimens at the registry grain: a fresh
instance's self-declaration over the in-memory rows —
the declaration writing the row and its desk-for
relation, enrolment completing over the just-written
row by the standing verify, the refusals standing in
plain words before anything is written, and the
revocation stamp holding against the revoked
surface's own next presentation until a host
re-declaration clears it. No server; the serve-route
specimen stands in test_domaindeclare_serve_route."""
from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from gameright.core import surfacecredential as cred
from gameright.signal.surfaceauth import SurfaceRegistry, oidc
from gameright.signal.surfaceauth.registry import app_path, save_app
from surfaceauthkit import TEST_D, TEST_N, FakeGitHub, MemoryRows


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


def _claims(subject: str) -> dict:
    return {"iss": oidc.ISSUER, "aud": "https://serve", "sub": subject,
            "agent_runtime": "managed", "nbf": 990, "exp": 1300,
            "repo_urls": ["github.com/o/r"]}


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


class CloudDeclarationTests(_Tmp):
    """A fresh cloud instance declares itself desking
    for a standing surface's desk, and enrols in the
    same act."""

    def setUp(self):
        super().setUp()
        jwks = {"keys": [{"kty": "RSA", "kid": "k1", "n": _num(TEST_N), "e": _num(65537)}]}
        self.rows = MemoryRows()
        self.reg = SurfaceRegistry(
            self.rows, app_path(self.root), clock=lambda: 1000.0,
            opener=lambda r, timeout=None: io.BytesIO(json.dumps(jwks).encode()))

    def test_declare_writes_the_row_the_relation_and_the_enrolment(self):
        row = self.reg.declare(
            "grok-build-7", type_name="grok-build", mode="pseudo-desk",
            primary="grok-build", token=_jwt(_claims("helper-subject")))
        self.assertTrue(row["enrolled"])
        self.assertEqual(row["subject"], "helper-subject")
        self.assertEqual(row["desk"], "Grok Build")
        relation = self.reg.relation("grok-build-7")
        self.assertEqual(relation["mode"], "pseudo-desk")
        self.assertEqual(relation["primary"], "grok-build")
        # The primary stands as a surface key: the
        # relation resolves to that surface's desk.
        self.assertEqual(self.reg.relation_desk("grok-build-7"), "Grok Build")
        # The declared instance verifies as itself
        # from here on, by the standing route.
        again = self.reg.verify("grok-build-7", _jwt(_claims("helper-subject")))
        self.assertIsNotNone(again)

    def test_declare_by_desk_name_resolves_to_the_desk_itself(self):
        self.reg.declare(
            "grok-build-8", type_name="grok-build", mode="co-orchestrator",
            primary="Grok Build", token=_jwt(_claims("second-subject")))
        self.assertEqual(self.reg.relation_desk("grok-build-8"), "Grok Build")

    def test_a_declared_key_refuses_a_second_declaration(self):
        self.reg.declare(
            "grok-build-7", type_name="grok-build", mode="pseudo-desk",
            primary="grok-build", token=_jwt(_claims("helper-subject")))
        with self.assertRaises(ValueError) as caught:
            self.reg.declare(
                "grok-build-7", type_name="grok-build", mode="pseudo-desk",
                primary="grok-build", token=_jwt(_claims("other-subject")))
        self.assertIn("already stands declared", str(caught.exception))

    def test_a_desk_that_does_not_stand_refuses(self):
        with self.assertRaises(ValueError) as caught:
            self.reg.declare(
                "grok-build-7", type_name="grok-build", mode="pseudo-desk",
                primary="No Such Desk", token=_jwt(_claims("helper-subject")))
        self.assertIn("no such desk", str(caught.exception))
        self.assertIsNone(self.rows.get("grok-build-7"))

    def test_an_unproved_presentation_declares_nothing(self):
        with self.assertRaises(ValueError) as caught:
            self.reg.declare(
                "grok-build-7", type_name="grok-build", mode="pseudo-desk",
                primary="grok-build", token="not-a-token")
        self.assertIn("does not prove standalone", str(caught.exception))
        self.assertIsNone(self.rows.get("grok-build-7"))

    def test_a_mode_outside_the_two_refuses(self):
        with self.assertRaises(ValueError) as caught:
            self.reg.declare(
                "grok-build-7", type_name="grok-build", mode="principal",
                primary="grok-build", token=_jwt(_claims("helper-subject")))
        self.assertIn("pseudo-desk or", str(caught.exception))


class DeviceDeclarationTests(_Tmp):
    """A fresh device instance declares itself: the App
    check attests its person's login, the verifier it
    generated binds at enrolment, and the recorded
    login is the attested one."""

    def setUp(self):
        super().setUp()
        save_app(self.root, "Iv1.signal", "secret-Iv1.signal", "Owner")
        self.github = FakeGitHub()
        self.github.tokens["ghu_helper"] = ("Iv1.signal", "helper-person")
        self.github.tokens["ghu_other"] = ("Iv1.signal", "other-person")
        self.rows = MemoryRows()
        self.reg = SurfaceRegistry(
            self.rows, app_path(self.root), clock=lambda: 1000.0,
            opener=self.github)

    def test_declare_records_the_attested_login_and_enrols(self):
        row = self.reg.declare(
            "grok-bot-3", type_name="grok-bot", mode="pseudo-desk",
            primary="grok-build", token="ghu_helper", verifier="v-helper")
        self.assertTrue(row["enrolled"])
        self.assertEqual(row["login"], "helper-person")
        self.assertEqual(self.reg.relation_desk("grok-bot-3"), "Grok Build")
        again = self.reg.verify("grok-bot-3", "ghu_helper", "v-helper")
        self.assertIsNotNone(again)

    def test_the_same_verifier_on_a_second_row_refuses_across_rows(self):
        self.reg.declare(
            "grok-bot-3", type_name="grok-bot", mode="pseudo-desk",
            primary="grok-build", token="ghu_helper", verifier="v-helper")
        with self.assertRaises(ValueError) as caught:
            self.reg.declare(
                "grok-bot-4", type_name="grok-bot", mode="pseudo-desk",
                primary="grok-build", token="ghu_other", verifier="v-helper")
        self.assertIn("already stands on grok-bot-3", str(caught.exception))
        self.assertIsNone(self.rows.get("grok-bot-4"))

    def test_a_token_the_app_check_refuses_declares_nothing(self):
        with self.assertRaises(ValueError) as caught:
            self.reg.declare(
                "grok-bot-3", type_name="grok-bot", mode="pseudo-desk",
                primary="grok-build", token="ghu_unknown", verifier="v-x")
        self.assertIn("does not prove standalone", str(caught.exception))
        self.assertIsNone(self.rows.get("grok-bot-3"))


class RevocationStampTests(_Tmp):
    """The stamp: a revoked row enrols nothing at its
    own next presentation; a host re-declaration
    clears it, and the presentation enrols again."""

    def setUp(self):
        super().setUp()
        save_app(self.root, "Iv1.signal", "secret-Iv1.signal", "Owner")
        self.github = FakeGitHub()
        self.github.tokens["ghu_owner"] = ("Iv1.signal", "owner")
        self.rows = MemoryRows()
        self.reg = SurfaceRegistry(
            self.rows, app_path(self.root), clock=lambda: 1000.0,
            opener=self.github)
        self.rows.enroll_first(
            "muse", verifier_hash=cred.verifier_hash("v-muse"))

    def test_revocation_holds_until_a_host_redeclaration(self):
        self.assertIsNotNone(self.reg.verify("muse", "ghu_owner", "v-muse"))
        self.assertTrue(self.reg.revoke("muse"))
        # The same presentation, sound in itself,
        # enrols nothing while the stamp stands.
        self.assertIsNone(self.reg.verify("muse", "ghu_owner", "v-muse"))
        self.assertIsNotNone(self.rows.get("muse")["revoked_at"])
        # A host re-declaration clears the stamp with
        # the binding it resets; the next presentation
        # enrols the row again.
        self.reg.enroll("muse", type_name="muse")
        self.assertIsNone(self.rows.get("muse")["revoked_at"])
        self.assertIsNotNone(self.reg.verify("muse", "ghu_owner", "v-muse"))

    def test_a_surface_with_no_relation_reads_none(self):
        self.assertIsNone(self.reg.relation("muse"))
        self.assertIsNone(self.reg.relation_desk("muse"))


if __name__ == "__main__":
    unittest.main()
