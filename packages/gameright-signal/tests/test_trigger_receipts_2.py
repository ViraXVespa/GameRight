from __future__ import annotations
from triggerreceiptskit import *  # noqa: F401,F403
import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
from gameright.signal.journal import SqliteJournal  # noqa: E402
from gameright.signal.publish import ReceiptLatch, make_handler  # noqa: E402
from gameright.signal.tokens import TokenStore  # noqa: E402
from triggerreceiptskit import SECRET, check_run_body, sign


class WebhookCheckRunReceiptTests(unittest.TestCase):
    """The settled red at the intake's own door (GR #1479;
    GR #1728's rule): a check-run delivery whose head stands
    settled red derives its ``ci.red`` (and, since GR #1698,
    its settlement record ``ci.settled``); one whose head
    has not settled red derives nothing and leaves no
    receipt — its evaluation completed, and a completed
    firing is not tracked."""

    RED_RUNS = [
        {"name": "tests", "status": "completed", "conclusion": "failure", "suite": 55},
        {"name": "lint", "status": "completed", "conclusion": "success", "suite": 55},
    ]
    SUITES = [{"id": 55, "status": "completed", "expected": 2}]

    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmpdir.name)
        self.journal = SqliteJournal(self.tmp_path / "journal.db")
        tokens = TokenStore(self.tmp_path / "tokens.json")
        tokens.issue("reader")
        self.facts = (self.RED_RUNS, self.SUITES)
        self.server = ThreadingHTTPServer(
            ("127.0.0.1", 0),
            make_handler(self.journal, tokens, SECRET,
                         checks_reader=lambda repo, sha: self.facts),
        )
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever,
                         daemon=True).start()

    def tearDown(self):
        self.server.shutdown()
        self.journal.close()
        self._tmpdir.cleanup()

    def post(self, body: bytes):
        request = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/webhooks/github",
            data=body, method="POST")
        request.add_header("X-Hub-Signature-256", sign(body))
        request.add_header("X-GitHub-Event", "check_run")
        request.add_header("X-GitHub-Delivery", "delivery-ci-1")
        with urllib.request.urlopen(request, timeout=10) as response:
            return response.status, json.loads(response.read())

    def events(self):
        read = self.journal.read(from_seq=1)
        return [ev for _, ev in read.events]

    def test_a_settled_red_derives_its_event_and_no_receipt(self):
        status, payload = self.post(check_run_body())
        self.assertEqual(status, 200)
        self.assertEqual(payload["appended"], 2)
        self.assertEqual(
            [ev.type for ev in self.events()], ["ci.settled", "ci.red"])
        self.assertEqual(self.events()[1].refs["pr"], 11)

    def test_a_red_so_far_delivery_leaves_no_receipt(self):
        self.facts = ([
            {"name": "tests", "status": "completed", "conclusion": "failure", "suite": 55},
            {"name": "lint", "status": "in_progress", "conclusion": None, "suite": 55},
        ], self.SUITES)
        status, payload = self.post(check_run_body())
        self.assertEqual(status, 200)
        self.assertEqual(payload["appended"], 0)
        self.assertEqual(self.events(), [])


if __name__ == "__main__":
    unittest.main()
