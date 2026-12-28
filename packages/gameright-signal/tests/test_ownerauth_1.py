from __future__ import annotations
import io
import json
import unittest
import urllib.parse

from gameright.core.surfacecredential import ACCESS_TOKEN_URL, DEVICE_CODE_URL
from gameright.signal.ownerauth import derive_home
from gameright.signal.ownerauth.gate import GateRefused, OwnerGate


class HomeDerivationTests(unittest.TestCase):
    """The note's addressing (GR #2338): the home is
    derived from the note's own marks, deterministically
    — a card mark homes to the card, a repo mark names
    the repo, and the unmarked note homes to the
    default repo's inbox."""

    def home(self, text):
        return derive_home(text, owner="ViraXVespa",
                           default_repo="ViraXVespa/GameRight")

    def test_unmarked_note_homes_to_the_default_inbox(self):
        self.assertEqual(self.home("a thought about the board"),
                         {"repo": "ViraXVespa/GameRight",
                          "issue": None, "kind": "inbox"})

    def test_card_mark_homes_to_the_card(self):
        self.assertEqual(self.home("card: #2338\nthe gate should stand"),
                         {"repo": "ViraXVespa/GameRight",
                          "issue": 2338, "kind": "card"})

    def test_repo_mark_names_the_repo(self):
        home = self.home("repo: DepthDriver\ncard: 3015\nthe coupling")
        self.assertEqual(home, {"repo": "ViraXVespa/DepthDriver",
                                "issue": 3015, "kind": "card"})

    def test_full_repo_mark_stands_as_written(self):
        home = self.home("repo: ViraXVespa/WhatDwellsBelow\nno card")
        self.assertEqual(home["repo"], "ViraXVespa/WhatDwellsBelow")
        self.assertEqual(home["kind"], "inbox")


class _DeviceGitHub:
    """GitHub's device endpoints, scripted: the grant
    opens, the token poll answers as the test directs,
    and the App's token check attests the owner's token
    alone (the registry's own opener in the gate's
    tests is the surfaceauth kit's fake; here the gate
    stands on a stub registry, so the attestation is
    the stub's)."""

    def __init__(self):
        self.poll_answers: list[dict] = []
        self.polls = 0

    def __call__(self, request, timeout=None):
        if request.full_url == DEVICE_CODE_URL:
            return io.BytesIO(json.dumps({
                "device_code": "dc-1", "user_code": "WDJB-MJHT",
                "verification_uri": "https://github.com/login/device",
                "interval": 5, "expires_in": 900}).encode())
        if request.full_url == ACCESS_TOKEN_URL:
            self.polls += 1
            fields = urllib.parse.parse_qs(request.data.decode("ascii"))
            if fields.get("grant_type") == ["refresh_token"]:
                return io.BytesIO(json.dumps({
                    "access_token": "ghu_owner",
                    "refresh_token": "ghr_new",
                    "expires_in": 28800}).encode())
            answer = self.poll_answers.pop(0) if self.poll_answers else {
                "error": "authorization_pending"}
            return io.BytesIO(json.dumps(answer).encode())
        raise AssertionError(f"unexpected URL {request.full_url}")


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


class GateTests(unittest.TestCase):
    """The owner gate (GR #2338): a grant polls to
    pending, completes only under the owner's attested
    token, and holds a session the serve alone keeps."""

    def setUp(self):
        self.github = _DeviceGitHub()
        self.now = [1000.0]
        self.gate = OwnerGate(_Registry(), opener=self.github,
                              clock=lambda: self.now[0])

    def begin(self):
        public, pending_id = self.gate.begin()
        self.assertEqual(public["user_code"], "WDJB-MJHT")
        return pending_id

    def test_poll_waits_out_the_interval(self):
        pending_id = self.begin()
        self.assertEqual(self.gate.poll(pending_id)["state"], "pending")
        self.assertEqual(self.github.polls, 1)
        # Inside the interval the gate answers from its
        # own record and asks GitHub nothing more.
        self.assertEqual(self.gate.poll(pending_id)["state"], "pending")
        self.assertEqual(self.github.polls, 1)

    def test_completion_stands_a_session_for_the_owner(self):
        pending_id = self.begin()
        self.github.poll_answers = [{
            "access_token": "ghu_owner", "refresh_token": "ghr_1",
            "expires_in": 28800}]
        self.now[0] += 6
        answer = self.gate.poll(pending_id)
        self.assertEqual(answer["state"], "signed-in")
        self.assertEqual(answer["owner"], "ViraXVespa")
        self.assertEqual(
            self.gate.session_owner(answer["session_id"]), "ViraXVespa")

    def test_another_accounts_approval_stands_no_session(self):
        pending_id = self.begin()
        self.github.poll_answers = [{
            "access_token": "ghu_someone_else", "expires_in": 28800}]
        self.now[0] += 6
        answer = self.gate.poll(pending_id)
        self.assertEqual(answer["state"], "refused")
        # The grant is dead: a later poll reads it gone.
        self.assertEqual(self.gate.poll(pending_id)["state"], "expired")

    def test_expired_grant_answers_expired(self):
        pending_id = self.begin()
        self.github.poll_answers = [{"error": "expired_token"}]
        self.now[0] += 6
        self.assertEqual(self.gate.poll(pending_id)["state"], "expired")

    def test_session_renews_from_its_refresh_token(self):
        pending_id = self.begin()
        self.github.poll_answers = [{
            "access_token": "ghu_owner", "refresh_token": "ghr_1",
            "expires_in": 100}]
        self.now[0] += 6
        session_id = self.gate.poll(pending_id)["session_id"]
        self.now[0] += 200  # the token's span has run out
        self.assertEqual(self.gate.session_owner(session_id), "ViraXVespa")

    def test_logout_ends_the_session(self):
        pending_id = self.begin()
        self.github.poll_answers = [{
            "access_token": "ghu_owner", "expires_in": 28800}]
        self.now[0] += 6
        session_id = self.gate.poll(pending_id)["session_id"]
        self.gate.logout(session_id)
        self.assertIsNone(self.gate.session_owner(session_id))

    def test_no_app_configured_refuses_the_gate_named(self):
        registry = _Registry()
        registry._app = None
        gate = OwnerGate(registry, opener=self.github,
                         clock=lambda: self.now[0])
        with self.assertRaises(GateRefused):
            gate.begin()


if __name__ == "__main__":
    unittest.main()
