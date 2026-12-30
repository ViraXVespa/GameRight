"""GR #2795's specimen enrolment, end to end: a fresh
cloud instance the house did not hand-carry enrols
itself from the walk's steps alone — the declaration
presented to a real domain serve over a scratch
layer, its desk-for relation standing in the registry
as data, a claim taken and worked on the named
project's public record, a delivery received at its
desk, its movements published — the boundary proved
at its edges (another desk's deliveries refused and
unackable, another project's claim refused at the
gate, the private sphere unreached) — and revocation
of the specimen instance closing the proof. The
device leg stands at the registry grain in
test_surfacedeclare. Against the seat's own scratch
database, in the domain suites' form."""
from __future__ import annotations

import base64
import hashlib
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

HELPER = "grok-build-7"
SUBJECT = "specimen-helper-subject"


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
    now = int(time.time())
    return {"iss": "https://api.cursor.com", "aud": "https://serve",
            "sub": subject, "agent_runtime": "managed",
            "nbf": now - 60, "exp": now + 240,
            "repo_urls": ["github.com/ViraXVespa/DepthDriver"]}


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class ServeRouteDeclarePostgresTests(unittest.TestCase):

    _scratch = "gr_declare_test_serve_route"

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
        # The named project's public record, and a
        # second project's beside it: two repositories,
        # a standing claim on each, one unclaimed
        # DepthDriver issue for the helper to take, one
        # unclaimed GameRight issue for the gate to
        # refuse — and desk traffic on both desks, so
        # both desks stand in the layer.
        self.db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'DepthDriver'),"
            " ('ViraXVespa', 'GameRight')")
        self.db.execute(
            "INSERT INTO workers (name, standing)"
            " VALUES ('house-worker', 'open')")
        self.db.execute(
            "INSERT INTO issues (repository_id, number, claimed_by, claimed_at)"
            " SELECT r.id, n, w.id, now() FROM repositories r, workers w,"
            " (VALUES (5), (9)) AS v(n)"
            " WHERE (r.name = 'DepthDriver' AND n = 5)"
            " OR (r.name = 'GameRight' AND n = 9)")
        self.db.execute(
            "INSERT INTO issues (repository_id, number)"
            " SELECT r.id, n FROM repositories r,"
            " (VALUES (7), (11)) AS v(n)"
            " WHERE (r.name = 'DepthDriver' AND n = 7)"
            " OR (r.name = 'GameRight' AND n = 11)")
        self.db.execute(
            "INSERT INTO deliveries (desk, kind, summary)"
            " VALUES ('DepthDriver', 'desk.notice',"
            " 'For the DepthDriver desk'),"
            " ('GameRight', 'desk.notice', 'For the GameRight desk')")
        self.db.commit()

    def _enroll_muse(self):
        from gameright.core import surfacecredential as cred

        self.db.execute(
            "UPDATE surfaces SET enrolled_at = now(),"
            " verifier_hash = %s, login = 'owner' WHERE key = 'muse'",
            (cred.verifier_hash("v-muse"),))
        self.db.commit()

    def test_the_specimen_enrolment_end_to_end(self):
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
        self._enroll_muse()
        rows = SurfaceRows(lambda: psycopg.connect(self.dsn))

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            save_app(root, "Iv1.signal", "secret-Iv1.signal", "Owner")
            github = FakeGitHub()
            github.tokens["ghu_owner"] = ("Iv1.signal", "owner")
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
                token = _jwt(_claims(SUBJECT), TEST_N, TEST_D)
                helper = {"Authorization": f"Bearer {token}",
                          "X-GameRight-Surface": HELPER}
                muse = {"Authorization": "Bearer ghu_owner",
                        "X-GameRight-Surface": "muse",
                        "X-GameRight-Verifier": "v-muse"}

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

                # Leg 1 — the declaration: the row and
                # the relation stand, and the instance
                # stands enrolled, in the one act.
                status, answer = call("POST", "/surfaces/declare", helper, {
                    "type": "grok-build", "mode": "pseudo-desk",
                    "primary": "DepthDriver",
                    "display_name": "Specimen Helper"})
                self.assertEqual(status, 201, answer)
                self.assertTrue(answer["enrolled"])
                self.assertEqual(answer["relation"]["primary"], "DepthDriver")
                standing = rows.get(HELPER)
                self.assertTrue(standing["enrolled"])
                self.assertEqual(standing["subject"], SUBJECT)
                self.assertEqual(registry.relation_desk(HELPER), "DepthDriver")

                # Leg 7, first refusal — a second
                # declaration of the standing key.
                status, answer = call("POST", "/surfaces/declare", helper, {
                    "type": "grok-build", "mode": "pseudo-desk",
                    "primary": "DepthDriver"})
                self.assertEqual(status, 400)
                self.assertIn("already stands declared", answer["error"])

                # A delivery addressed to the helper,
                # written by a house surface through the
                # standing signed route. The helper
                # stands pseudo-desk for the DepthDriver
                # desk: the write's address resolution
                # reads the mode (GR #2845) and the row
                # stands at the primary's contact — on
                # the primary's desk, the address
                # standing as written.
                status, answer = call("POST", "/deliveries", muse, {
                    "summary": "Addressed to the helper", "to": HELPER})
                self.assertEqual(status, 201, answer)
                self.assertEqual(answer["desk"], "DepthDriver")
                self.assertEqual(answer["addressee"], HELPER)
                addressed_row = answer["id"]

                # Leg 2 — deliveries: its reads travel
                # through the primary (GR #2845) — the
                # desk's set alone, the delivery
                # addressed to it standing there;
                # another desk's refused, and the ack
                # scoped to the desk it works for.
                status, answer = call(
                    "GET", "/deliveries?desk=DepthDriver", helper)
                self.assertEqual(status, 200)
                self.assertEqual(
                    [row["summary"] for row in answer["deliveries"]],
                    ["For the DepthDriver desk",
                     "Addressed to the helper"])
                status, answer = call(
                    "GET", "/deliveries?desk=GameRight", helper)
                self.assertEqual(status, 403)
                self.assertIn("not the desk", answer["error"])
                status, answer = call("GET", "/deliveries", helper)
                self.assertEqual(status, 200)
                self.assertEqual(
                    sorted(row["summary"] for row in answer["deliveries"]),
                    ["Addressed to the helper", "For the DepthDriver desk"])
                game_row = self.db.execute(
                    "SELECT id FROM deliveries WHERE desk = 'GameRight'"
                    " AND addressee IS NULL").fetchone()[0]
                depth_row = self.db.execute(
                    "SELECT id FROM deliveries WHERE desk = 'DepthDriver'"
                ).fetchone()[0]
                status, answer = call("POST", "/deliveries/ack", helper,
                                      {"ids": [game_row]})
                self.assertEqual(status, 200)
                self.assertEqual(answer["marked"], 0)
                status, answer = call("POST", "/deliveries/ack", helper,
                                      {"ids": [depth_row]})
                self.assertEqual(answer["marked"], 1)
                status, answer = call("POST", "/deliveries/ack", helper,
                                      {"ids": [addressed_row]})
                self.assertEqual(answer["marked"], 1)
                status, answer = call("POST", "/deliveries/ack", helper,
                                      {"ids": [game_row], "desk": "GameRight"})
                self.assertEqual(status, 403)

                # Leg 3 — claims: the primary's record
                # alone stands in its answer.
                status, answer = call("GET", "/claims", helper)
                self.assertEqual(status, 200)
                self.assertEqual(
                    [(row["repo"], row["number"]) for row in answer["claims"]],
                    [("ViraXVespa/DepthDriver", 5)])

                # Leg 4 — movements: a claim taken and
                # worked on the primary's record; the
                # other project's issue refused at the
                # gate, landing nothing. The layer's
                # take is the started event's work
                # record standing under the helper's
                # worker on the issue — the issue row's
                # claimed_by is the GitHub ingress's
                # mirror of the platform-side claim, not
                # the serve's write, and no leg here
                # asks the serve to write it.
                now = time.time()
                status, answer = call("POST", "/events", helper, {
                    "type": "worker.started",
                    "source_key": "specimen-helper-start-7",
                    "worker": "helper-7", "occurred_at": now,
                    "repo": "ViraXVespa/DepthDriver",
                    "refs": {"issue_ref": "DepthDriver#7"}})
                self.assertEqual(status, 202, answer)
                self.assertIn("work_record.opened", answer["writes"])
                taken = self.db.execute(
                    "SELECT wr.id FROM work_records wr"
                    " JOIN workers w ON w.id = wr.worker_id"
                    " JOIN issues i ON i.id = wr.issue_id"
                    " JOIN repositories r ON r.id = i.repository_id"
                    " WHERE w.name = 'helper-7' AND r.name = 'DepthDriver'"
                    " AND i.number = 7").fetchone()
                self.assertIsNotNone(taken)
                status, answer = call("POST", "/events", helper, {
                    "type": "worker.started",
                    "source_key": "specimen-helper-start-11",
                    "worker": "helper-7", "occurred_at": now,
                    "repo": "ViraXVespa/GameRight",
                    "refs": {"issue_ref": "GameRight#11"}})
                self.assertEqual(status, 400)
                self.assertIn("not the record of the desk", answer["error"])
                claimed = self.db.execute(
                    "SELECT claimed_by FROM issues i"
                    " JOIN repositories r ON r.id = i.repository_id"
                    " WHERE r.name = 'GameRight' AND i.number = 11"
                ).fetchone()[0]
                self.assertIsNone(claimed)

                # Leg 5 — the private sphere: a marked
                # session's event, published through
                # the helper's own route, lands nothing,
                # and no trace of the name stands in
                # anything the helper can read.
                status, answer = call("POST", "/events", helper, {
                    "type": "worker.started",
                    "source_key": "specimen-secret-start",
                    "worker": "specimen-secret", "occurred_at": now,
                    "refs": {"private": True}})
                self.assertEqual(status, 202, answer)
                self.assertIsNone(self.db.execute(
                    "SELECT id FROM workers WHERE name = 'specimen-secret'"
                ).fetchone())
                status, answer = call("GET", "/claims", helper)
                self.assertNotIn(
                    "specimen-secret",
                    [row["worker"] for row in answer["claims"]])
                self.assertIsNotNone(self.db.execute(
                    "SELECT marked_at FROM private_marks"
                    " WHERE name = 'specimen-secret'").fetchone())

                # Leg 7, the remaining refusals — a desk
                # that does not stand, and a presentation
                # that proves nothing standalone.
                other = {"Authorization": f"Bearer {token}",
                         "X-GameRight-Surface": "grok-build-9"}
                status, answer = call("POST", "/surfaces/declare", other, {
                    "type": "grok-build", "mode": "pseudo-desk",
                    "primary": "No Such Desk"})
                self.assertEqual(status, 400)
                self.assertIn("no such desk", answer["error"])
                bad = {"Authorization": "Bearer not-a-token",
                       "X-GameRight-Surface": "grok-build-10"}
                status, answer = call("POST", "/surfaces/declare", bad, {
                    "type": "grok-build", "mode": "pseudo-desk",
                    "primary": "DepthDriver"})
                self.assertEqual(status, 400)
                self.assertIn("does not prove standalone", answer["error"])
                self.assertIsNone(rows.get("grok-build-9"))
                self.assertIsNone(rows.get("grok-build-10"))

                # Leg 6 — revocation closes the proof:
                # the presentation verifies nothing, a
                # self-declaration cannot re-stand the
                # row, and a host re-declaration clears
                # the stamp so a fresh presentation
                # enrols again.
                self.assertTrue(registry.revoke(HELPER))
                status, answer = call(
                    "GET", "/deliveries?desk=DepthDriver", helper)
                self.assertEqual(status, 401)
                status, answer = call("POST", "/surfaces/declare", helper, {
                    "type": "grok-build", "mode": "pseudo-desk",
                    "primary": "DepthDriver"})
                self.assertEqual(status, 400)
                self.assertIn("already stands declared", answer["error"])
                registry.enroll(HELPER, type_name="grok-build")
                self.assertIsNone(rows.get(HELPER)["revoked_at"])
                status, answer = call(
                    "GET", "/deliveries?desk=DepthDriver", helper)
                self.assertEqual(status, 200)
            finally:
                httpd.shutdown()
                httpd.server_close()


if __name__ == "__main__":
    unittest.main()
