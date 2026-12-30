"""GR #2766's specimens at the registry grain: the two
live forms the settlement charges — two instances of
one cloud type, told apart by their subjects, and two
GitHub users' instances of one device type, told apart
by their recorded logins and their bindings — over the
in-memory rows, no server."""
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
from gameright.signal.surfaceauth import oidc
from surfaceauthkit import TEST_D, TEST_N, FakeGitHub, MemoryRows, signed_in
from gameright.signal.surfaceauth import SurfaceRegistry
from gameright.signal.surfaceauth.registry import app_path, save_app


def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def _num(value: int) -> str:
    return _b64(value.to_bytes((value.bit_length() + 7) // 8, "big"))


def _jwt(claims: dict, *, alg: str = "RS256") -> str:
    head = _b64(json.dumps({"alg": alg, "kid": "k1", "typ": "JWT"}).encode())
    body = _b64(json.dumps(claims).encode())
    if alg == "none":
        return f"{head}.{body}."
    signed = f"{head}.{body}".encode("ascii")
    digest = hashlib.sha256(signed).digest()
    prefix = bytes.fromhex("3031300d060960864801650304020105000420")
    key_bytes = (TEST_N.bit_length() + 7) // 8
    block = b"\x00\x01" + b"\xff" * (key_bytes - len(prefix) - len(digest) - 3) + b"\x00" + prefix + digest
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


class TwoBuildInstancesTests(_Tmp):
    """Two cloud-OIDC rows of type grok-build: distinct
    subjects, each enrolling, each addressed, neither
    readable as the other."""

    def setUp(self):
        super().setUp()
        jwks = {"keys": [{"kty": "RSA", "kid": "k1", "n": _num(TEST_N), "e": _num(65537)}]}
        self.rows = MemoryRows()
        self.reg = SurfaceRegistry(
            self.rows, app_path(self.root), clock=lambda: 1000.0,
            opener=lambda r, timeout=None: io.BytesIO(json.dumps(jwks).encode()))
        # The second Build instance, declared in the
        # instance form: its type supplies the shape,
        # the desk binding and the credential form.
        self.reg.enroll("grok-build-2", type_name="grok-build",
                        display_name="Grok Build (DepthDriver testing)")

    def test_the_declaration_takes_the_types_facts(self):
        row = self.rows.get("grok-build-2")
        self.assertEqual(row["type"], "grok-build")
        self.assertEqual((row["shape"], row["desk"], row["credential"]),
                         ("cloud", "Grok Build", "cloud-oidc"))
        self.assertEqual(row["display_name"],
                         "Grok Build (DepthDriver testing)")
        self.assertFalse(row["enrolled"])

    def test_each_instance_enrols_under_its_own_subject(self):
        first = self.reg.verify("grok-build", _jwt(_claims("user:111")))
        self.assertEqual(first["key"], "grok-build")
        second = self.reg.verify("grok-build-2", _jwt(_claims("user:222")))
        self.assertEqual(second["key"], "grok-build-2")
        self.assertEqual(self.rows.get("grok-build")["subject"], "user:111")
        self.assertEqual(self.rows.get("grok-build-2")["subject"], "user:222")

    def test_neither_instance_reads_as_the_other(self):
        self.reg.verify("grok-build", _jwt(_claims("user:111")))
        self.reg.verify("grok-build-2", _jwt(_claims("user:222")))
        # The first instance's token against the second
        # row is checked against the second row's
        # recorded claims, and refused.
        self.assertIsNone(self.reg.verify("grok-build-2", _jwt(_claims("user:111"))))
        self.assertIsNone(self.reg.verify("grok-build", _jwt(_claims("user:222"))))

    def test_a_subject_standing_on_one_row_enrols_no_fresh_row(self):
        self.reg.verify("grok-build", _jwt(_claims("user:111")))
        self.reg.enroll("grok-build-3", type_name="grok-build")
        # The first instance's subject presented for a
        # fresh row of the same type: the cross-row
        # refusal — the fresh row enrols nothing.
        self.assertIsNone(self.reg.verify("grok-build-3", _jwt(_claims("user:111"))))
        self.assertFalse(self.rows.get("grok-build-3")["enrolled"])
        # A distinct subject enrols it on its own proof.
        self.assertIsNotNone(self.reg.verify("grok-build-3", _jwt(_claims("user:333"))))


class TwoUsersMuseInstancesTests(_Tmp):
    """Two device rows of type muse under two GitHub
    logins, and two rows under one login on two hosts:
    the identity check reads the row's recorded login,
    the binding tells the hosts apart."""

    def setUp(self):
        super().setUp()
        self.github = FakeGitHub()
        save_app(self.root, "Iv1.signal", "secret-Iv1.signal", "Owner")
        self.rows = MemoryRows()
        self.reg = SurfaceRegistry(self.rows, app_path(self.root), opener=self.github)
        self.github.tokens["ghu_owner"] = ("Iv1.signal", "owner")
        self.github.tokens["ghu_second"] = ("Iv1.signal", "second-user")
        # The second user's instance, declared with its
        # login named; the first user's second host,
        # declared under the same login as the first.
        self.reg.enroll("muse-2", type_name="muse", login="second-user",
                        display_name="Muse (second user)")
        self.reg.enroll("muse-3", type_name="muse", login="owner",
                        display_name="Muse (second host)")

    def test_the_second_user_enrols_under_their_own_login(self):
        row = self.reg.verify("muse-2", "ghu_second", "v-muse-2")
        self.assertIsNotNone(row)
        self.assertEqual(self.rows.get("muse-2")["login"], "second-user")
        # The first user's token against the second
        # user's row: the App attests it, the identity
        # check refuses it against the recorded login.
        self.assertIsNone(self.reg.verify("muse-2", "ghu_owner", "v-muse-2"))

    def test_two_hosts_under_one_login_stand_as_two_rows(self):
        self.assertIsNotNone(self.reg.verify("muse", "ghu_owner", "v-muse"))
        self.assertIsNotNone(self.reg.verify("muse-3", "ghu_owner", "v-muse-3"))
        self.assertTrue(self.rows.get("muse")["enrolled"])
        self.assertTrue(self.rows.get("muse-3")["enrolled"])
        # Each host's verifier proves only its own row.
        self.assertIsNone(self.reg.verify("muse-3", "ghu_owner", "v-muse"))
        self.assertIsNone(self.reg.verify("muse", "ghu_owner", "v-muse-3"))

    def test_a_binding_standing_on_one_row_enrols_no_fresh_row(self):
        self.assertIsNotNone(self.reg.verify("muse-3", "ghu_owner", "v-muse-3"))
        self.reg.enroll("muse-4", type_name="muse", login="owner")
        # The second host's very verifier, presented for
        # a fresh row of the same type: refused across
        # rows, the fresh row standing unenrolled.
        self.assertIsNone(self.reg.verify("muse-4", "ghu_owner", "v-muse-3"))
        self.assertFalse(self.rows.get("muse-4")["enrolled"])

    def test_setup_stands_per_instance(self):
        # Each instance's local credential stands under
        # its own key: two configurations, two verifiers,
        # neither reading as the other's.
        first = signed_in(self.root, "muse")
        second = signed_in(self.root, "muse-2")
        self.assertNotEqual(first, second)
        self.assertEqual(cred.verifier(Path(first)), "v-muse")
        self.assertEqual(cred.verifier(Path(second)), "v-muse-2")


class UptakeStatementTests(_Tmp):
    """Coverage's stated half: the bundle and cadence
    elements stand open until the surface's own uptake
    states them on its row."""

    def setUp(self):
        super().setUp()
        self.github = FakeGitHub()
        save_app(self.root, "Iv1.signal", "secret-Iv1.signal", "Owner")
        self.rows = MemoryRows()
        self.reg = SurfaceRegistry(self.rows, app_path(self.root), opener=self.github)
        self.github.tokens["ghu_owner"] = ("Iv1.signal", "owner")

    def test_the_statement_records_on_the_row(self):
        self.reg.verify("muse", "ghu_owner", "v-muse")
        row = self.reg.enroll("muse", bundle=True, cadence="on the hour")
        self.assertTrue(row["uptake_bundle_at"])
        self.assertEqual(row["uptake_cadence"], "on the hour")
        # The statement altered no binding.
        self.assertIsNotNone(self.reg.verify("muse", "ghu_owner", "v-muse"))

    def test_the_statement_on_no_row_raises(self):
        with self.assertRaises(ValueError):
            self.reg.enroll("ghost", bundle=True)


if __name__ == "__main__":
    unittest.main()
