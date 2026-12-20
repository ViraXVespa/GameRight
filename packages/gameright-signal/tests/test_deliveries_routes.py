"""Delivery as rows, served (GR #1565): the serve's
/deliveries read and /deliveries/ack route — the wake form's
one question to the store, and its acknowledgement — plus
the boundary's tabling at the webhook door and the health
answer's evaluation facts.

The specimens run over HTTP against a handler bound to a
typed store, in the feed route suite's form.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import sys
import tempfile
import threading
import unittest
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.journal import SqliteJournal  # noqa: E402
from gameright.signal.publish import make_handler  # noqa: E402
from gameright.signal.tokens import TokenStore  # noqa: E402
from gameright.signal.typedstore import TypedStore  # noqa: E402

R = "ViraXVespa/GameRight"
T0 = 1_000_000.0
SECRET = "hook-secret"


class DeliveriesRouteTests(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        tmp = Path(self._tmpdir.name)
        self.journal = SqliteJournal(tmp / "journal.db")
        self.store = TypedStore(tmp / "journal.db")
        tokens = TokenStore(tmp / "tokens.json")
        self.token = tokens.issue("reader")
        self.server = ThreadingHTTPServer(
            ("127.0.0.1", 0),
            make_handler(self.journal, tokens, SECRET, store=self.store),
        )
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def tearDown(self):
        self.server.shutdown()
        self.store.close()
        self.journal.close()
        self._tmpdir.cleanup()

    def _call(self, method: str, path: str, body: dict | None = None,
              auth: bool = True):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}", data=data, method=method)
        if auth:
            req.add_header("Authorization", f"Bearer {self.token}")
        if data is not None:
            req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req) as resp:
                return resp.status, json.loads(resp.read() or b"{}")
        except urllib.error.HTTPError as exc:
            return exc.code, json.loads(exc.read() or b"{}")

    def test_the_read_names_the_desks_undelivered_rows(self):
        self.store.register_desk("GameRight", "chat-9")
        self.store.add_delivery(desk="GameRight", kind="staffing.wake",
                                summary="a job failed", refs={"job": "j1"}, at=T0)
        self.store.add_delivery(desk="DepthDriver", kind="staffing.wake",
                                summary="another desk's", refs={}, at=T0)
        status, payload = self._call("GET", "/deliveries?desk=GameRight")
        self.assertEqual(status, 200)
        rows = payload["deliveries"]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["summary"], "a job failed")
        self.assertEqual(rows[0]["chat_id"], "chat-9")

    def test_the_read_refuses_an_unpublished_caller(self):
        status, _ = self._call("GET", "/deliveries?desk=GameRight", auth=False)
        self.assertEqual(status, 401)

    def test_the_ack_marks_the_rows_delivered(self):
        row_id = self.store.add_delivery(
            desk="GameRight", kind="staffing.wake", summary="a wake",
            refs={}, at=T0)
        status, payload = self._call("POST", "/deliveries/ack",
                                     {"ids": [row_id]})
        self.assertEqual(status, 200)
        self.assertEqual(payload["marked"], 1)
        status, payload = self._call("GET", "/deliveries?desk=GameRight")
        self.assertEqual(payload["deliveries"], [])

    def test_a_webhook_delivery_tables_its_issue_at_the_door(self):
        payload = {
            "repository": {"full_name": R},
            "action": "opened",
            "issue": {"number": 21, "title": "tabled at the door",
                      "state": "open", "labels": [{"name": "task:ci"}],
                      "created_at": "2026-12-20T00:00:00Z",
                      "updated_at": "2026-12-20T00:00:00Z", "milestone": None},
        }
        raw = json.dumps(payload).encode()
        signature = "sha256=" + hmac.new(
            SECRET.encode(), raw, hashlib.sha256).hexdigest()
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/webhooks/github",
            data=raw, method="POST")
        req.add_header("X-Hub-Signature-256", signature)
        req.add_header("X-GitHub-Event", "issues")
        req.add_header("Content-Type", "application/json")
        with urllib.request.urlopen(req) as resp:
            self.assertEqual(resp.status, 200)
        got = self.store.issue_record(R, 21)
        self.assertIsNotNone(got)
        self.assertEqual(got.title, "tabled at the door")
        self.assertIn("task:ci", got.labels)

    def test_the_health_answer_carries_the_evaluations(self):
        self.store.record_evaluation(
            "staffing", at=T0, outcome="refused",
            detail="a torn read", dead_letters=3)
        status, payload = self._call("GET", "/health")
        self.assertEqual(status, 200)
        self.assertEqual(payload["evaluations"]["staffing"]["outcome"],
                         "refused")
        self.assertEqual(payload["evaluations"]["staffing"]["dead_letters"], 3)


if __name__ == "__main__":
    unittest.main()
