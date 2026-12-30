"""GR #2845's and GR #2846's specimen: the
relation modes carried in the routing, walked
end to end over a scratch layer in the domain
suites' form — a pseudo-desk pair on a
surface-key primary (traffic lands on the
primary, leaves from the primary, reads and
acks travel through the primary) and on a
desk-named primary (the desk's pending set the
contact), a co-orchestrator pair (communication
direct, work routed through the orchestrator
and taken up through it, the pair reading as
one surface), and the standalone form standing
untouched beside them. The claims and events
legs stand as GR #2795's walk proved them and
are not re-walked here."""
from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory

from domainconditionskit import DSN
from domainscratchkit import create_scratch, drop_scratch, scratch_dsn

PSEUDO = "grok-build-21"
PSEUDO_DESK = "grok-build-22"
COORCH = "grok-build-23"
COORCH_DESK = "grok-build-24"


def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def _num(value: int) -> str:
    return _b64(value.to_bytes((value.bit_length() + 7) // 8, "big"))


def _jwt(claims: dict, n: int, d: int) -> str:
    head = _b64(json.dumps({"alg": "RS256", "kid": "k1", "typ": "JWT"}).encode())
    body = _b64(json.dumps(claims).encode())
    signed = f"{head}.{body}".encode("ascii")
    digest = hashlib.sha256(signed).digest()
    prefix = bytes.fromhex("3031300d060960864801650304020105000420")
    key_bytes = (n.bit_length() + 7) // 8
    block = (b"\x00\x01" + b"\xff" * (key_bytes - len(prefix) - len(digest) - 3)
             + b"\x00" + prefix + digest)
    sig = pow(int.from_bytes(block, "big"), d, n).to_bytes(key_bytes, "big")
    return f"{head}.{body}.{_b64(sig)}"


def _claims(subject: str) -> dict:
    import time

    now = int(time.time())
    return {"iss": "https://api.cursor.com", "aud": "https://serve",
            "sub": subject, "agent_runtime": "managed",
            "nbf": now - 60, "exp": now + 240,
            "repo_urls": ["github.com/ViraXVespa/DepthDriver"]}


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class ServeRouteRelationsPostgresTests(unittest.TestCase):

    _scratch = "gr_relations_test_serve_route"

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
        # Two projects' records, and desk traffic
        # on both desks, so both desks stand in
        # the layer.
        self.db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'DepthDriver'),"
            " ('ViraXVespa', 'GameRight')")
        self.db.execute(
            "INSERT INTO deliveries (desk, kind, summary)"
            " VALUES ('DepthDriver', 'desk.notice',"
            " 'For the DepthDriver desk'),"
            " ('GameRight', 'desk.notice', 'For the GameRight desk')")
        self.db.commit()

    def _enroll_house(self):
        from gameright.core import surfacecredential as cred

        self.db.execute(
            "UPDATE surfaces SET enrolled_at = now(),"
            " verifier_hash = %s, login = 'owner' WHERE key = 'muse'",
            (cred.verifier_hash("v-muse"),))
        self.db.execute(
            "UPDATE surfaces SET enrolled_at = now(),"
            " verifier_hash = %s, login = 'clerk'"
            " WHERE key = 'grok-cli'",
            (cred.verifier_hash("v-clerk"),))
        self.db.commit()

    def test_the_modes_carried_in_the_routing(self):
        import psycopg

        from domainservekit import _free_port
        from surfaceauthkit import TEST_D, TEST_N, FakeGitHub
        from gameright.signal.publish.domain_serve import DomainServe
        from gameright.signal.publish.domain_serve_handler import (
            make_domain_handler)
        from gameright.signal.surfaceauth import SurfaceRegistry
        from gameright.signal.surfaceauth.registry import (
            SurfaceRows, app_path, save_app)

        self._seed()
        self._enroll_house()
        rows = SurfaceRows(lambda: psycopg.connect(self.dsn))
        muse_desk = rows.get("muse")["desk"]

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            save_app(root, "Iv1.signal", "secret-Iv1.signal", "Owner")
            github = FakeGitHub()
            github.tokens["ghu_owner"] = ("Iv1.signal", "owner")
            github.tokens["ghu_clerk"] = ("Iv1.signal", "clerk")
            jwks = {"keys": [{"kty": "RSA", "kid": "k1",
                              "n": _num(TEST_N), "e": _num(65537)}]}

            def opener(request, timeout=None):
                if "api.github.com" in request.full_url:
                    return github(request, timeout=timeout)
                return io.BytesIO(json.dumps(jwks).encode())

            registry = SurfaceRegistry(rows, app_path(root), opener=opener)
            serve = DomainServe(self.dsn)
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
                third = {"Authorization": "Bearer ghu_clerk",
                         "X-GameRight-Surface": "grok-cli",
                         "X-GameRight-Verifier": "v-clerk"}

                def caller(key, subject):
                    token = _jwt(_claims(subject), TEST_N, TEST_D)
                    return {"Authorization": f"Bearer {token}",
                            "X-GameRight-Surface": key}

                def call(method, path, headers=None, body=None):
                    request = urllib.request.Request(
                        base + path, method=method,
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

                def declare(key, subject, mode, primary):
                    status, answer = call(
                        "POST", "/surfaces/declare", caller(key, subject), {
                            "type": "grok-build", "mode": mode,
                            "primary": primary,
                            "display_name": f"Specimen {key}"})
                    self.assertEqual(status, 201, answer)
                    self.assertTrue(answer["enrolled"])
                    return caller(key, subject)

                pseudo = declare(PSEUDO, "specimen-pseudo-subject",
                                 "pseudo-desk", "muse")
                pseudo_desk = declare(
                    PSEUDO_DESK, "specimen-pseudo-desk-subject",
                    "pseudo-desk", "DepthDriver")
                coorch = declare(COORCH, "specimen-coorch-subject",
                                 "co-orchestrator", "muse")
                self.assertEqual(registry.relation_desk(PSEUDO), muse_desk)
                self.assertEqual(
                    registry.relation_desk(PSEUDO_DESK), "DepthDriver")
                self.assertEqual(registry.relation_desk(COORCH), muse_desk)

                # — Pseudo-desk on a surface-key
                # primary: a third surface's delivery
                # to the instance lands on the
                # primary, in the primary's form; the
                # instance's own pending set does not
                # carry it.
                status, answer = call("POST", "/deliveries", third, {
                    "summary": "For the pseudo-desk instance",
                    "to": PSEUDO})
                self.assertEqual(status, 201, answer)
                self.assertEqual(answer["addressee"], "muse")
                self.assertEqual(answer["desk"], muse_desk)
                self.assertEqual(answer["refs"]["addressed_to"], PSEUDO)
                landed = answer["id"]
                self.assertEqual(self.db.execute(
                    "SELECT count(*) FROM deliveries"
                    " WHERE addressee = %s", (PSEUDO,)).fetchone()[0], 0)

                # Its reads travel through the
                # primary: naming its own key takes
                # the primary's desk set, and the
                # row stands there.
                status, answer = call(
                    "GET", f"/deliveries?desk={PSEUDO}", pseudo)
                self.assertEqual(status, 200)
                self.assertIn(
                    "For the pseudo-desk instance",
                    [row["summary"] for row in answer["deliveries"]])
                status, answer = call("GET", "/deliveries", pseudo)
                self.assertEqual(status, 200)
                self.assertIn(
                    "For the pseudo-desk instance",
                    [row["summary"] for row in answer["deliveries"]])

                # Its ack travels that one contact.
                status, answer = call("POST", "/deliveries/ack", pseudo,
                                      {"ids": [landed]})
                self.assertEqual(status, 200)
                self.assertEqual(answer["marked"], 1)

                # A delivery it sends leaves from
                # the primary, and an answer to it
                # derives to the primary.
                status, answer = call("POST", "/deliveries", pseudo, {
                    "summary": "From the pseudo-desk instance",
                    "to": "grok-cli"})
                self.assertEqual(status, 201, answer)
                self.assertEqual(answer["sender"], "muse")
                sent = answer["id"]
                status, answer = call("POST", "/deliveries", third, {
                    "summary": "Answering the instance",
                    "reply_to": sent})
                self.assertEqual(status, 201, answer)
                self.assertEqual(answer["addressee"], "muse")

                # — Pseudo-desk on a desk-named
                # primary: the row resolves to the
                # primary's desk, the address
                # standing as written; the
                # instance's read is the desk set
                # alone; its sends stand in its own
                # name, there being no primary
                # surface to leave from.
                status, answer = call("POST", "/deliveries", third, {
                    "summary": "For the desk-paired instance",
                    "to": PSEUDO_DESK})
                self.assertEqual(status, 201, answer)
                self.assertEqual(answer["desk"], "DepthDriver")
                self.assertEqual(answer["addressee"], PSEUDO_DESK)
                status, answer = call(
                    "GET", f"/deliveries?desk={PSEUDO_DESK}", pseudo_desk)
                self.assertEqual(status, 200)
                self.assertEqual(
                    sorted(row["summary"] for row in answer["deliveries"]),
                    ["For the DepthDriver desk",
                     "For the desk-paired instance"])
                status, answer = call("POST", "/deliveries", pseudo_desk, {
                    "summary": "From the desk-paired instance",
                    "to": "grok-cli"})
                self.assertEqual(status, 201, answer)
                self.assertEqual(answer["sender"], PSEUDO_DESK)

                # — Co-orchestrator: communication is
                # direct — a notice to the subject
                # stands in its own set, and it
                # takes it up itself.
                status, answer = call("POST", "/deliveries", third, {
                    "summary": "A notice for the paired subject",
                    "to": COORCH})
                self.assertEqual(status, 201, answer)
                self.assertEqual(answer["addressee"], COORCH)
                notice = answer["id"]
                status, answer = call("GET", "/deliveries", coorch)
                self.assertEqual(status, 200)
                self.assertIn(
                    "A notice for the paired subject",
                    [row["summary"] for row in answer["deliveries"]])

                # The merged read, the primary's
                # side: the primary reading its own
                # key's set reads the subject's rows
                # in the same answer.
                status, answer = call(
                    "GET", "/deliveries?desk=muse", muse)
                self.assertEqual(status, 200)
                self.assertIn(
                    "A notice for the paired subject",
                    [row["summary"] for row in answer["deliveries"]])
                status, answer = call("POST", "/deliveries/ack", coorch,
                                      {"ids": [notice]})
                self.assertEqual(answer["marked"], 1)

                # Work addressed to the subject
                # routes through the orchestrator:
                # it stands at the primary, the
                # subject's ack over it marks
                # nothing, the primary's takes it
                # up.
                status, answer = call("POST", "/deliveries", third, {
                    "summary": "Work for the paired side",
                    "ask": "Take this work up",
                    "to": COORCH})
                self.assertEqual(status, 201, answer)
                self.assertEqual(answer["addressee"], "muse")
                self.assertEqual(answer["desk"], muse_desk)
                self.assertEqual(answer["refs"]["addressed_to"], COORCH)
                work = answer["id"]

                # The merged read, the subject's
                # side: the pair's traffic across
                # the pairing stands in its answer —
                # the routed work, at the primary,
                # included.
                status, answer = call("GET", "/deliveries", coorch)
                self.assertEqual(status, 200)
                self.assertIn(
                    "Work for the paired side",
                    [row["summary"] for row in answer["deliveries"]])
                status, answer = call("POST", "/deliveries/ack", coorch,
                                      {"ids": [work]})
                self.assertEqual(answer["marked"], 0)
                status, answer = call("POST", "/deliveries/ack", muse,
                                      {"ids": [work]})
                self.assertEqual(answer["marked"], 1)

                # Desk-to-desk communication between
                # the pair stands carried: the
                # subject writes to the primary
                # directly, in its own name.
                status, answer = call("POST", "/deliveries", coorch, {
                    "summary": "Word from the paired subject",
                    "to": "muse"})
                self.assertEqual(status, 201, answer)
                self.assertEqual(answer["sender"], COORCH)
                self.assertEqual(answer["addressee"], "muse")

                # The routed kind on a desk-named
                # primary: work addressed to a
                # co-orchestrator subject paired to
                # a desk resolves to that desk, the
                # address standing as written — and
                # the subject's ack marks none of
                # it there either; the desk's side
                # takes it up.
                coorch_desk = declare(
                    COORCH_DESK, "specimen-coorch-desk-subject",
                    "co-orchestrator", "DepthDriver")
                status, answer = call("POST", "/deliveries", third, {
                    "summary": "Work for the desk-paired subject",
                    "ask": "Take this work up",
                    "to": COORCH_DESK})
                self.assertEqual(status, 201, answer)
                self.assertEqual(answer["desk"], "DepthDriver")
                self.assertEqual(answer["addressee"], COORCH_DESK)
                desk_work = answer["id"]
                status, answer = call(
                    "POST", "/deliveries/ack", coorch_desk,
                    {"ids": [desk_work]})
                self.assertEqual(answer["marked"], 0)
                status, answer = call("POST", "/deliveries/ack", muse,
                                      {"ids": [desk_work]})
                self.assertEqual(answer["marked"], 1)

                # — Standalone stands untouched: two
                # surfaces in no relation address one
                # another directly, as the house's
                # traffic stands.
                status, answer = call("POST", "/deliveries", muse, {
                    "summary": "A direct house notice",
                    "to": "grok-cli"})
                self.assertEqual(status, 201, answer)
                self.assertEqual(answer["sender"], "muse")
                self.assertEqual(answer["addressee"], "grok-cli")
            finally:
                httpd.shutdown()
                httpd.server_close()


if __name__ == "__main__":
    unittest.main()
