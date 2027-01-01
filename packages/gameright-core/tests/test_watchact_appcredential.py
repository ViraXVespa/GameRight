from __future__ import annotations
"""GR #2815, leg 2: the machinery identity — the
gameright-signal App's installation-token git
credential, in specimens.

The key material below is a specimen key, generated
for these specimens and standing for nothing: it
signs no real act, guards no real App, and its only
work is to be a true RSA key in the two wrappers a
real download takes, so the reader and the signing
stand proved against it — the signature vector is
openssl's own answer over the same key and input,
carried as a fixture, so the specimen judges the
module against an outside implementation and not
against itself. The token answers are a fake
opener's; no specimen reaches GitHub.
"""
import io
import json
import tempfile
import unittest
from pathlib import Path

from gameright.core.watchact import appcredential

PKCS8 = """-----BEGIN PRIVATE KEY-----
MIIEvQIBADANBgkqhkiG9w0BAQEFAASCBKcwggSjAgEAAoIBAQC/SGxI0Mb3jZTm
NmVqSxVrY+hH63z+oeSYq7CjZC/RTucDaHxkl6RnhOvHi2YYZrI0lbZoI2wEy5F7
fVQUeLdOGoyaJ6PhmOroQ6u7gEQ8ruS4GhWPfb5ptoif+btuKqkpy9WMKKhOTPPt
As+Os8tlvhdtUFmajCkZP9ls1Nlbm52/86YZOCg2Z/hrIlgwEZhsRiWOzemZhfaw
YO+/VqoYeUl11ZKDT0nNmivFQbOplFqwCux33yiKJLAb/ZlGEbhGXS39WjAptNxX
7+AZn2aWCXsGQ962S3rZd8yBTdYcTbfFRmcvi9P6EDlgJOLTI3jwgFJgsb05rKqK
c36ORbq5AgMBAAECggEAQujl+9iP6LMtRRP9CJ/oB68kZtfwWq+to1vXR2g5s8ka
VN5dOOC0gQOFaEESPvHZXzyJWEcft1Ov+Zbe7ORHFnqB+UBpenX/oaxeK5HUDLgO
yHlTVmShUSApDXCRSBmDH9wtwD/Ok8kmQB9OFDg/K0FBt5q2JTHnBG6JsyCHQZwD
MiYjq7zAM7RsrxR88dis2NpAJvx+2hvos/tGEFqkCwKDP9JCOI+5Ea72PTY7aCOd
0xSMAIq/7sFX6Dijef2HHi8U9XiWW9i6qIuF1/6lrxtQFCDo6V/XfDUTNGfjkt1Z
MtwtrA+xyb7wjeUwyWCqd8eyW0fTLsakAZC9Vd/QQwKBgQD5stmlAYq5MRIpNqNC
Sip0crZuHzRwcje4RsJBmXtnYHqZVrOD+gcGfLIc4sfl6xgeL12DovdGIWg1ANEX
4E5ml2ro7pS+H73n93s7Sfv6GYHcCaaIgX3MKFhChultid9Qb1YwASpml3UvLlwt
P9xNGqo6pF6WcNBlf2kQg2hc8wKBgQDEHC9AbZNb9BpbZvseP0+VjKiof09ZEFC1
T1DmpXdVQo+lJW5iJXL4VH8Q5fz4lR3V8oy2GfL5PusBuvUqK3+lMbGsD/czzMSd
AJyvRNTeojUjinKtkZ8Ztg7yFs+5dq0jwXZJjGGNQyalv5Hh5ZAxz2+LNY7t6kHx
Y102bdZEowKBgCr1TSJpOH+R5Kj4gG/oKJOuJJqffbsWu2VVrxfwGt33KEB3PR0o
h8ri6xWzImb44kZXKcR65gXHu5Da2h48deCKjlcSrL5k4Zwl5KqXmOU3PDMp6d+0
P3s/OagAY+p3fNbuwKozmSLbTcrXM/6I7RLK0pySKL/DGudLWzz/DpZnAoGAURub
C1mGZbSKphzsZTEoGCEJrE6jIaHWz3YTbqEmvrN9t37IrXzxlPVVbEbCnokFwvPC
8JnA3QcBqUCKnztIWqk344Li6aCZ/JlBNFgSdlW+Bon/LfwZQkgC3GtE1F7Z8vzT
kE2oFwWb2Vdm3XfVcFRrvLaU+580UMKYzacVxGMCgYEA04YiStEpnNqfZmt7dB3k
9OQxkcVpt3OShcDv78N13y8jDxi4iZSzEG1G3KX5YmygaoT+id/A5TQKyDsjsgVG
PRwQ4QCNSgwx3dltVjWgHAH+uKrl1JNlAon0rIdJSxBxajZcexz/7Dc6VugtNQSo
7CbONkNeC6rJ8iCKyaKUyFg=
-----END PRIVATE KEY-----
"""

PKCS1 = """-----BEGIN RSA PRIVATE KEY-----
MIIEowIBAAKCAQEAv0hsSNDG942U5jZlaksVa2PoR+t8/qHkmKuwo2Qv0U7nA2h8
ZJekZ4Trx4tmGGayNJW2aCNsBMuRe31UFHi3ThqMmiej4Zjq6EOru4BEPK7kuBoV
j32+abaIn/m7biqpKcvVjCioTkzz7QLPjrPLZb4XbVBZmowpGT/ZbNTZW5udv/Om
GTgoNmf4ayJYMBGYbEYljs3pmYX2sGDvv1aqGHlJddWSg09JzZorxUGzqZRasArs
d98oiiSwG/2ZRhG4Rl0t/VowKbTcV+/gGZ9mlgl7BkPetkt62XfMgU3WHE23xUZn
L4vT+hA5YCTi0yN48IBSYLG9OayqinN+jkW6uQIDAQABAoIBAELo5fvYj+izLUUT
/Qif6AevJGbX8FqvraNb10doObPJGlTeXTjgtIEDhWhBEj7x2V88iVhHH7dTr/mW
3uzkRxZ6gflAaXp1/6GsXiuR1Ay4Dsh5U1ZkoVEgKQ1wkUgZgx/cLcA/zpPJJkAf
ThQ4PytBQbeatiUx5wRuibMgh0GcAzImI6u8wDO0bK8UfPHYrNjaQCb8ftob6LP7
RhBapAsCgz/SQjiPuRGu9j02O2gjndMUjACKv+7BV+g4o3n9hx4vFPV4llvYuqiL
hdf+pa8bUBQg6Olf13w1EzRn45LdWTLcLawPscm+8I3lMMlgqnfHsltH0y7GpAGQ
vVXf0EMCgYEA+bLZpQGKuTESKTajQkoqdHK2bh80cHI3uEbCQZl7Z2B6mVazg/oH
BnyyHOLH5esYHi9dg6L3RiFoNQDRF+BOZpdq6O6Uvh+95/d7O0n7+hmB3AmmiIF9
zChYQobpbYnfUG9WMAEqZpd1Ly5cLT/cTRqqOqRelnDQZX9pEINoXPMCgYEAxBwv
QG2TW/QaW2b7Hj9PlYyoqH9PWRBQtU9Q5qV3VUKPpSVuYiVy+FR/EOX8+JUd1fKM
thny+T7rAbr1Kit/pTGxrA/3M8zEnQCcr0TU3qI1I4pyrZGfGbYO8hbPuXatI8F2
SYxhjUMmpb+R4eWQMc9vizWO7epB8WNdNm3WRKMCgYAq9U0iaTh/keSo+IBv6CiT
riSan327FrtlVa8X8Brd9yhAdz0dKIfK4usVsyJm+OJGVynEeuYFx7uQ2toePHXg
io5XEqy+ZOGcJeSql5jlNzwzKenftD97PzmoAGPqd3zW7sCqM5ki203K1zP+iO0S
ytKckii/wxrnS1s8/w6WZwKBgFEbmwtZhmW0iqYc7GUxKBghCaxOoyGh1s92E26h
Jr6zfbd+yK188ZT1VWxGwp6JBcLzwvCZwN0HAalAip87SFqpN+OC4umgmfyZQTRY
EnZVvgaJ/y38GUJIAtxrRNRe2fL805BNqBcFm9lXZt131XBUa7y2lPufNFDCmM2n
FcRjAoGBANOGIkrRKZzan2Zre3Qd5PTkMZHFabdzkoXA7+/Ddd8vIw8YuImUsxBt
Rtyl+WJsoGqE/onfwOU0Csg7I7IFRj0cEOEAjUoMMd3ZbVY1oBwB/riq5dSTZQKJ
9KyHSUsQcWo2XHsc/+w3OlboLTUEqOwmzjZDXguqyfIgismilMhY
-----END RSA PRIVATE KEY-----
"""

#: openssl's signature over the module's own signing
#: input for the fixture claims below (app 123456,
#: clock 1700000060) — the outside implementation's
#: answer, carried as the specimen's ground.
SIGNING_INPUT = (
    "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9."
    "eyJpYXQiOjE3MDAwMDAwMDAsImV4cCI6MTcwMDAwMDU0MCw"
    "iaXNzIjoiMTIzNDU2In0")
SIGNATURE = (
    "CCR8nTVnSxZ-EOCSoUQfBkYHbfX_uX3Qqvtq1BK6BjR786n"
    "0OoAJmyyUI4RFU36ZKndfzpczgQIBBK36XDOrokqdRTkHum"
    "IdZQci-vvPPoVLGN6XHkyNBqMMWFETIA93apGzmiUxtEtab"
    "c1PnalXtEnEvHrilZ8VvqbMMMo1DxKZErKkCz8nA-YQrr9v"
    "zm-BG2cyRyzF_qj9ksCXZenl8IFbWQWjxjkrttjqZ0VoyYM"
    "x4Avjl7EMwxxNQWHvCDLjVZpIsOtY7GLr1_IVu8yI6Cg_sA"
    "omGCLAhthoChzbyImfAqUmtvK0BvOnqDg5W5hd6KQvEE8vK"
    "Ay5v5bx_QtLlw")


class KeyAndSigningTests(unittest.TestCase):
    def test_both_wrappers_read_as_the_one_key(self):
        self.assertEqual(appcredential.rsa_private_numbers(PKCS8),
                         appcredential.rsa_private_numbers(PKCS1))

    def test_the_numbers_are_an_rsa_key(self):
        n, e, d = appcredential.rsa_private_numbers(PKCS8)
        self.assertEqual(e, 65537)
        self.assertEqual(n.bit_length(), 2048)
        # The pair inverts: a value taken to d and
        # back to e stands as it stood.
        self.assertEqual(pow(pow(42, d, n), e, n), 42)

    def test_signing_matches_openssls_answer(self):
        numbers = appcredential.rsa_private_numbers(PKCS8)
        jwt = appcredential.app_jwt(
            numbers, "123456", clock=lambda: 1700000060)
        self.assertEqual(jwt, f"{SIGNING_INPUT}.{SIGNATURE}")

    def test_a_key_that_is_not_a_key_refuses_in_words(self):
        with self.assertRaises(appcredential.AppCredentialProblem):
            appcredential.rsa_private_numbers(
                "-----BEGIN PRIVATE KEY-----\nAAAA\n"
                "-----END PRIVATE KEY-----\n")


class _Response:
    def __init__(self, payload):
        self._payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def read(self):
        return json.dumps(self._payload).encode()


class _Opener:
    """GitHub's two answers, in the mint's order; the
    requests stand recorded for the specimen to read
    — their headers carry a JWT, whose value no
    assertion touches beyond its three-part shape."""

    def __init__(self, installations=({"id": 4242},),
                 expires="2999-01-01T00:00:00Z"):
        self.calls = []
        self._installations = list(installations)
        self._expires = expires

    def __call__(self, request, timeout=None):
        self.calls.append(request)
        if request.full_url.endswith("/app/installations"):
            return _Response(self._installations)
        if request.full_url.endswith("/access_tokens"):
            return _Response({"token": "specimen-token",
                              "expires_at": self._expires})
        raise AssertionError(request.full_url)


class MintTests(unittest.TestCase):
    def _key(self, root):
        path = Path(root) / "gameright-signal-app.pem"
        path.write_text(PKCS8)
        return path

    def test_the_mint_walks_the_installation_form(self):
        with tempfile.TemporaryDirectory() as root:
            opener = _Opener()
            token = appcredential.installation_token(
                self._key(root), "123456", opener=opener,
                clock=lambda: 1700000060)
            self.assertEqual(token, "specimen-token")
            self.assertEqual(
                [call.full_url for call in opener.calls],
                ["https://api.github.com/app/installations",
                 "https://api.github.com/app/installations"
                 "/4242/access_tokens"])
            for call in opener.calls:
                auth = call.headers["Authorization"]
                self.assertTrue(auth.startswith("Bearer "))
                self.assertEqual(len(auth.split(".")), 3)

    def test_the_cache_answers_inside_the_margin(self):
        with tempfile.TemporaryDirectory() as root:
            opener = _Opener()
            key = self._key(root)
            appcredential.installation_token(
                key, "123456", opener=opener,
                clock=lambda: 1700000060)
            calls = len(opener.calls)
            token = appcredential.installation_token(
                key, "123456", opener=opener,
                clock=lambda: 1700000060)
            self.assertEqual(token, "specimen-token")
            self.assertEqual(len(opener.calls), calls)
            cache = Path(root) / "gameright-signal-app.pem.token.json"
            record = json.loads(cache.read_text())
            self.assertEqual(sorted(record),
                             ["expires_at", "token"])
            self.assertEqual(
                cache.stat().st_mode & 0o777, 0o600)

    def test_no_installation_standing_refuses_in_words(self):
        with tempfile.TemporaryDirectory() as root:
            with self.assertRaises(
                    appcredential.AppCredentialProblem) as held:
                appcredential.installation_token(
                    self._key(root), "123456",
                    opener=_Opener(installations=()),
                    clock=lambda: 1700000060)
            self.assertIn("0 installations", str(held.exception))

    def test_a_missing_key_refuses_in_words(self):
        with tempfile.TemporaryDirectory() as root:
            missing = Path(root) / "gameright-signal-app.pem"
            with self.assertRaises(
                    appcredential.AppCredentialProblem) as held:
                appcredential.installation_token(
                    missing, "123456", opener=_Opener())
            self.assertIn("does not stand", str(held.exception))
            self.assertIn(str(missing), str(held.exception))


class CredentialFormTests(unittest.TestCase):
    def test_the_git_args_reset_then_name_the_helper(self):
        cred = appcredential.AppCredential(
            "/deployment/gameright-signal-app.pem", "123456")
        args = cred.git_args(python="/venv/bin/python")
        self.assertEqual(args[:2], ["-c", "credential.helper="])
        helper = args[3]
        self.assertTrue(helper.startswith("credential.helper=!"))
        for word in ("appcredential",
                     "/deployment/gameright-signal-app.pem",
                     "123456"):
            self.assertIn(word, helper)

    def test_a_windows_shaped_path_renders_forward_slashed(self):
        # GR #3111: the helper rides git's shell,
        # which eats a backslash path's backslashes
        # as escapes — the estate's recorded refusal.
        # Both paths render forward-slashed, so the
        # shell carries the helper whole.
        cred = appcredential.AppCredential(
            "C:\\Users\\Vira\\GameRight\\signal\\deployment"
            "\\landing-app.pem", "6426801")
        args = cred.git_args(
            python="C:\\Users\\Vira\\GameRight\\signal\\venv"
                   "\\Scripts\\python.exe")
        helper = args[3]
        self.assertEqual(
            helper,
            "credential.helper="
            "!C:/Users/Vira/GameRight/signal/venv/Scripts/"
            "python.exe -m "
            "gameright.core.watchact.appcredential "
            "C:/Users/Vira/GameRight/signal/deployment/"
            "landing-app.pem 6426801")
        self.assertNotIn("\\", helper)

    def test_the_bot_identity_derives_from_the_app_id(self):
        cred = appcredential.AppCredential("/k.pem", "123456")
        self.assertEqual(
            cred.bot_identity(),
            ("gameright-signal[bot]",
             "123456+gameright-signal[bot]"
             "@users.noreply.github.com"))

    def test_standing_reads_the_key_files_presence(self):
        with tempfile.TemporaryDirectory() as root:
            key = Path(root) / "k.pem"
            cred = appcredential.AppCredential(key, "123456")
            self.assertFalse(cred.standing())
            self.assertIn("does not stand", cred.refusal_ground())
            key.write_text(PKCS8)
            self.assertTrue(cred.standing())


class HelperTests(unittest.TestCase):
    def _key(self, root):
        path = Path(root) / "gameright-signal-app.pem"
        path.write_text(PKCS8)
        return path

    def test_get_answers_for_github_alone(self):
        with tempfile.TemporaryDirectory() as root:
            out = io.StringIO()
            code = appcredential.main(
                [str(self._key(root)), "123456", "get"],
                opener=_Opener(), clock=lambda: 1700000060,
                stdin=io.StringIO(
                    "protocol=https\nhost=github.com\n\n"),
                stdout=out)
            self.assertEqual(code, 0)
            self.assertEqual(
                out.getvalue(),
                "username=x-access-token\n"
                "password=specimen-token\n")

    def test_get_for_another_host_answers_nothing(self):
        with tempfile.TemporaryDirectory() as root:
            opener = _Opener()
            out = io.StringIO()
            code = appcredential.main(
                [str(self._key(root)), "123456", "get"],
                opener=opener, clock=lambda: 1700000060,
                stdin=io.StringIO(
                    "protocol=https\nhost=example.com\n\n"),
                stdout=out)
            self.assertEqual(code, 0)
            self.assertEqual(out.getvalue(), "")
            self.assertEqual(opener.calls, [])

    def test_store_and_erase_stand_silent(self):
        opener = _Opener()
        for operation in ("store", "erase"):
            code = appcredential.main(
                ["/no/key.pem", "123456", operation],
                opener=opener, stdin=io.StringIO(""),
                stdout=io.StringIO())
            self.assertEqual(code, 0)
        self.assertEqual(opener.calls, [])


if __name__ == "__main__":
    unittest.main()
