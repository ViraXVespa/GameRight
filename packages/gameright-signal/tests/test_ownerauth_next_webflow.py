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
from gameright.core.surfacecredential import ACCESS_TOKEN_URL, AUTHORIZE_URL
from gameright.signal import publish
from gameright.signal.ownerauth.gate import OwnerGate
from surfaceauthkit import registry as kit_registry


class _Registry:
    def __init__(self, app=None, attested=("ghu_owner",)):
        self._app = app if app is not None else {
            "client_id": "Iv1.signal", "client_secret": "secret",
            "owner": "ViraXVespa"}
        self._attested = set(attested)

    def app(self):
        return self._app

    def owner_attested(self, token):
        return token in self._attested


class _WebGitHub:
    """GitHub's token endpoint for the web flow,
    scripted: each code exchange answers as the test
    directs, and every exchange's fields stand
    recorded for the test to read."""

    def __init__(self):
        self.exchange_answers: list[dict] = []
        self.exchanges: list[dict] = []

    def __call__(self, request, timeout=None):
        if request.full_url == ACCESS_TOKEN_URL:
            fields = urllib.parse.parse_qs(request.data.decode("ascii"))
            self.exchanges.append(fields)
            answer = self.exchange_answers.pop(0) if self.exchange_answers \
                else {"error": "bad_verification_code",
                      "error_description": "The code passed is incorrect."}
            return io.BytesIO(json.dumps(answer).encode())
        raise AssertionError(f"unexpected URL {request.full_url}")


def _state_of(url):
    return urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)


class WebGateTests(unittest.TestCase):
    """The owner gate's web flow (GR #2338): the
    authorize address carries the App's client id and
    a state the serve holds; the callback stands only
    for that state, exchanges its code under the App's
    secret, and ends in the one session form."""

    def setUp(self):
        self.github = _WebGitHub()
        self.now = [1000.0]
        self.gate = OwnerGate(_Registry(), opener=self.github,
                              clock=lambda: self.now[0])

    def begin(self):
        location, pending_id = self.gate.begin_web()
        return location, pending_id, _state_of(location)["state"][0]

    def arm_owner_token(self):
        self.github.exchange_answers = [{
            "access_token": "ghu_owner", "refresh_token": "ghr_1",
            "expires_in": 28800}]

    def test_authorize_carries_the_client_id_and_scope(self):
        location, _, _ = self.begin()
        self.assertTrue(location.startswith(AUTHORIZE_URL + "?"))
        query = _state_of(location)
        self.assertEqual(query["client_id"], ["Iv1.signal"])
        self.assertEqual(query["scope"], ["offline_access"])
        self.assertTrue(query["state"][0])

    def test_completion_exchanges_and_stands_the_session(self):
        _, pending_id, state = self.begin()
        self.arm_owner_token()
        answer = self.gate.complete_web(pending_id, "code-1", state)
        self.assertEqual(answer["state"], "signed-in")
        self.assertEqual(answer["owner"], "ViraXVespa")
        self.assertEqual(
            self.gate.session_owner(answer["session_id"]), "ViraXVespa")
        exchange = self.github.exchanges[0]
        self.assertEqual(exchange["client_id"], ["Iv1.signal"])
        self.assertEqual(exchange["client_secret"], ["secret"])
        self.assertEqual(exchange["code"], ["code-1"])

    def test_an_unheld_state_is_refused(self):
        _, pending_id, state = self.begin()
        answer = self.gate.complete_web(pending_id, "code-1", "forged")
        self.assertEqual(answer["state"], "refused")
        self.assertEqual(self.github.exchanges, [])
        # The guess burned the true state with it: the
        # sign-in never completes on a second asking.
        self.arm_owner_token()
        answer = self.gate.complete_web(pending_id, "code-1", state)
        self.assertEqual(answer["state"], "refused")

    def test_an_unknown_pending_is_refused(self):
        _, _, state = self.begin()
        answer = self.gate.complete_web("no-such-pending", "code-1", state)
        self.assertEqual(answer["state"], "refused")

    def test_a_state_completes_once(self):
        _, pending_id, state = self.begin()
        self.arm_owner_token()
        answer = self.gate.complete_web(pending_id, "code-1", state)
        self.assertEqual(answer["state"], "signed-in")
        answer = self.gate.complete_web(pending_id, "code-1", state)
        self.assertEqual(answer["state"], "refused")

    def test_a_state_expires(self):
        _, pending_id, state = self.begin()
        self.now[0] += 601
        answer = self.gate.complete_web(pending_id, "code-1", state)
        self.assertEqual(answer["state"], "refused")
        self.assertIn("does not stand held", answer["error"])

    def test_another_accounts_approval_stands_no_session(self):
        _, pending_id, state = self.begin()
        self.github.exchange_answers = [{
            "access_token": "ghu_someone_else", "expires_in": 28800}]
        answer = self.gate.complete_web(pending_id, "code-1", state)
        self.assertEqual(answer["state"], "refused")
        self.assertIn("not the owner's", answer["error"])

    def test_githubs_refusal_is_named(self):
        _, pending_id, state = self.begin()
        answer = self.gate.complete_web(pending_id, "code-1", state)
        self.assertEqual(answer["state"], "refused")
        self.assertIn("The code passed is incorrect.", answer["error"])


class _ServeGitHub:
    """The token endpoint for the handler's gate: a
    code exchange answers the token the test arms."""

    def __init__(self):
        self.token = "ghu_owner"

    def __call__(self, request, timeout=None):
        if request.full_url == ACCESS_TOKEN_URL:
            fields = urllib.parse.parse_qs(request.data.decode("ascii"))
            if "code" in fields or fields.get("grant_type") == ["refresh_token"]:
                return io.BytesIO(json.dumps({
                    "access_token": self.token, "refresh_token": "ghr_1",
                    "expires_in": 28800}).encode())
            return io.BytesIO(json.dumps(
                {"error": "authorization_pending"}).encode())
        raise AssertionError(f"unexpected URL {request.full_url}")


class _StubDomain:
    """The serve's owner acts, recorded — the same
    stub form the device flow's handler tests stand
    on."""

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


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class _Client:
    def __init__(self, base):
        self.base = base
        self.cookies: dict[str, str] = {}
        self.opener = urllib.request.build_opener(_NoRedirect)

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
            with self.opener.open(request, timeout=10) as response:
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
        return status, (json.loads(raw) if raw else {}), info


class WebGateHandlerTests(unittest.TestCase):
    """The web flow's routes over the composed serve
    (GR #2338): the authorize step redirects to GitHub
    carrying the client id and the held state, a bare
    callback stands refused, and the completed flow
    sets the session the intake answers under."""

    @classmethod
    def setUpClass(cls):
        cls.root = tempfile.mkdtemp()
        cls.reg, _ = kit_registry(cls.root)
        cls.github = _ServeGitHub()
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
        type(self).github.token = "ghu_owner"

    def authorize(self):
        status, _, info = self.client.call("GET", "/auth/authorize")
        self.assertEqual(status, 302)
        location = info["Location"]
        self.assertTrue(location.startswith(AUTHORIZE_URL + "?"))
        self.assertIn("gameright_owner_pending", self.client.cookies)
        return _state_of(location)["state"][0]

    def test_authorize_redirect_carries_client_id_and_state(self):
        state = self.authorize()
        # A second authorize on the same server, read
        # for its own query: the client id is the App's.
        client = _Client(self.base)
        status, _, info = client.call("GET", "/auth/authorize")
        self.assertEqual(status, 302)
        query = _state_of(info["Location"])
        self.assertEqual(query["client_id"], ["Iv1.signal"])
        self.assertTrue(state)

    def test_a_bare_callback_stands_refused(self):
        status, answer, _ = self.client.call("GET", "/auth/callback")
        self.assertEqual(status, 400)
        self.assertIn("begun at /auth/authorize", answer["error"])
        status, answer, _ = self.client.call(
            "GET", "/auth/callback?code=code-1&state=some-state")
        self.assertEqual(status, 400)

    def test_the_web_flow_stands_the_session_the_intake_answers_under(self):
        state = self.authorize()
        status, answer, _ = self.client.call(
            "GET", f"/auth/callback?code=code-1&state={state}")
        self.assertEqual((status, answer["state"]), (200, "signed-in"))
        self.assertEqual(answer["owner"], "Owner")
        self.assertIn("gameright_owner_session", self.client.cookies)
        status, answer, _ = self.client.call("GET", "/auth/session")
        self.assertEqual((status, answer["owner"]), (200, "Owner"))
        status, answer, _ = self.client.call("POST", "/intake/notes", {
            "text": "card: #2338\nthe web flow carried this write"})
        self.assertEqual(status, 201)
        self.assertEqual(answer["home"], {
            "repo": "Owner/GameRight", "issue": 2338, "kind": "card"})

    def test_a_forged_state_is_refused_and_stands_no_session(self):
        self.authorize()
        status, answer, _ = self.client.call(
            "GET", "/auth/callback?code=code-1&state=forged")
        self.assertEqual(status, 401)
        self.assertEqual(answer["state"], "refused")
        self.assertNotIn("gameright_owner_session", self.client.cookies)
        status, _, _ = self.client.call("GET", "/auth/session")
        self.assertEqual(status, 401)

    def test_a_non_owner_approval_is_refused(self):
        type(self).github.token = "ghu_intruder"
        state = self.authorize()
        status, answer, _ = self.client.call(
            "GET", f"/auth/callback?code=code-1&state={state}")
        self.assertEqual(status, 401)
        self.assertEqual(answer["state"], "refused")
        self.assertIn("not the owner's", answer["error"])


if __name__ == "__main__":
    unittest.main()
