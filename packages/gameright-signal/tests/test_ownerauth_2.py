from __future__ import annotations
import io
import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
from http.server import ThreadingHTTPServer

from domainservekit import _free_port
from gameright.core.surfacecredential import ACCESS_TOKEN_URL, DEVICE_CODE_URL
from gameright.signal import publish
from surfaceauthkit import registry as kit_registry


class _DeviceGitHub:
    """The device endpoints for the handler's gate:
    the grant opens; the token poll answers pending
    until the test arms the owner's token."""

    def __init__(self):
        self.token = None

    def __call__(self, request, timeout=None):
        if request.full_url == DEVICE_CODE_URL:
            return io.BytesIO(json.dumps({
                "device_code": "dc-1", "user_code": "WDJB-MJHT",
                "verification_uri": "https://github.com/login/device",
                "interval": 5, "expires_in": 900}).encode())
        if request.full_url == ACCESS_TOKEN_URL:
            if self.token is None:
                return io.BytesIO(json.dumps(
                    {"error": "authorization_pending"}).encode())
            return io.BytesIO(json.dumps({
                "access_token": self.token, "refresh_token": "ghr_1",
                "expires_in": 28800}).encode())
        raise AssertionError(f"unexpected URL {request.full_url}")


class _StubDomain:
    """The serve's owner acts, recorded: the write
    lands in memory, the read answers what landed."""

    def __init__(self):
        self.notes = []

    def write_owner_note(self, author, body, home):
        note = {"id": len(self.notes) + 1, "author": author, "body": body,
                "home_repo": home["repo"], "home_issue": home["issue"],
                "home_kind": home["kind"], "homed_at": None,
                "homed_ref": None}
        self.notes.append(note)
        return note

    def read_owner_notes(self, limit=50):
        return list(reversed(self.notes))[:limit]


class _Client:
    def __init__(self, base):
        self.base = base
        self.cookies: dict[str, str] = {}

    def call(self, method, path, body=None):
        data = None
        headers = {}
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        if self.cookies:
            headers["Cookie"] = "; ".join(
                f"{k}={v}" for k, v in self.cookies.items())
        request = urllib.request.Request(
            self.base + path, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(request, timeout=10) as response:
                status, raw, info = (response.status,
                                     response.read().decode("utf-8"),
                                     response.info())
        except urllib.error.HTTPError as err:
            status, raw, info = err.code, err.read().decode("utf-8"), err.info()
        for header in info.get_all("Set-Cookie") or []:
            name, _, value = header.split(";", 1)[0].partition("=")
            if value:
                self.cookies[name] = value
            else:
                self.cookies.pop(name, None)
        return status, json.loads(raw) if raw else {}


class OwnerGateHandlerTests(unittest.TestCase):
    """The gate's routes over the composed serve
    (GR #2338): the intake refuses the unauthenticated,
    the device flow stands a session, and the session
    carries the owner's writes."""

    @classmethod
    def setUpClass(cls):
        cls.root = tempfile.mkdtemp()
        cls.reg, _ = kit_registry(cls.root)
        cls.github = _DeviceGitHub()
        cls.domain = _StubDomain()
        handler = publish.make_domain_handler(cls.domain, cls.reg, "whsecret")
        handler._serve.owner_gate._opener = cls.github
        cls.server = ThreadingHTTPServer(("127.0.0.1", _free_port()), handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever,
                                      daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        self.client = _Client(self.base)
        type(self).github.token = None

    def sign_in(self):
        status, answer = self.client.call("POST", "/auth/device/start")
        self.assertEqual(status, 200)
        self.assertEqual(answer["user_code"], "WDJB-MJHT")
        status, answer = self.client.call("POST", "/auth/device/poll")
        self.assertEqual((status, answer["state"]), (202, "pending"))
        # The grant's interval has nominally not run
        # out in wall time; the test reaches into the
        # gate's store and stands the next poll due, the
        # way the clock's advance does in the gate's own
        # unit tests.
        gate = type(self).server.RequestHandlerClass._serve.owner_gate
        pending_id = self.client.cookies["gameright_owner_pending"]
        gate.sessions._pending[pending_id]["next_poll_at"] = 0
        type(self).github.token = "ghu_owner"
        status, answer = self.client.call("POST", "/auth/device/poll")
        self.assertEqual((status, answer["state"]), (200, "signed-in"))
        return answer

    def test_intake_refuses_the_unauthenticated(self):
        status, answer = self.client.call(
            "POST", "/intake/notes", {"text": "a note"})
        self.assertEqual(status, 401)
        self.assertIn("owner login is required", answer["error"])
        status, _ = self.client.call("GET", "/intake/notes")
        self.assertEqual(status, 401)
        status, _ = self.client.call("GET", "/auth/session")
        self.assertEqual(status, 401)

    def test_the_gate_stands_a_session_and_carries_the_write(self):
        answer = self.sign_in()
        self.assertEqual(answer["owner"], "Owner")
        status, answer = self.client.call("GET", "/auth/session")
        self.assertEqual((status, answer["owner"]), (200, "Owner"))
        status, answer = self.client.call("POST", "/intake/notes", {
            "text": "card: #2338\nthe gate should refuse politely"})
        self.assertEqual(status, 201)
        self.assertEqual(answer["home"], {
            "repo": "Owner/GameRight", "issue": 2338, "kind": "card"})
        status, answer = self.client.call("GET", "/intake/notes")
        self.assertEqual(status, 200)
        self.assertEqual(answer["notes"][0]["state"], "standing")
        status, _ = self.client.call("POST", "/auth/logout")
        self.assertEqual(status, 200)
        status, _ = self.client.call("GET", "/auth/session")
        self.assertEqual(status, 401)

    def test_an_empty_note_is_refused_named(self):
        self.sign_in()
        status, answer = self.client.call(
            "POST", "/intake/notes", {"text": "  "})
        self.assertEqual(status, 400)
        self.assertIn("carries no text", answer["error"])


if __name__ == "__main__":
    unittest.main()
