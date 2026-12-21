"""The webhook intake's own firings (GR #1173, the triggers
census): a delivery the intake refuses — a signature that does
not verify, a payload that does not parse — and a delivery
that maps to no event leave a ``trigger.fired`` receipt in the
journal, so a refusal is a visible state and not a silence. A
delivered delivery's payload events are its firing's evidence
and earn no receipt. Refused receipts latch per reason for an
hour: an unverified caller can flood the endpoint, but it
cannot flood the journal — the flood reads as one standing
refusal, and the count of suppressed refusals rides the next
receipt's detail. Quiet receipts latch per repo and delivery
class for the same hour (GR #1514): unlatched, every no-event
delivery wrote its own receipt — 24,556 in the 2026-12-20
window count, 92.8% of them check_run residue — the intake
recording every evaluation that matched nothing, the
construction GR #1498 retired for the chain's other triggers.
The trace stands at latch cadence: one standing receipt per
class, the suppressed count riding the next receipt's detail.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.journal import SqliteJournal  # noqa: E402
from gameright.signal.publish import ReceiptLatch, make_handler  # noqa: E402
from gameright.signal.tokens import TokenStore  # noqa: E402

SECRET = "hook-secret"
REPO = "ViraXVespa/GameRight"


def sign(body: bytes) -> str:
    return "sha256=" + hmac.new(
        SECRET.encode("utf-8"), body, hashlib.sha256).hexdigest()


def issue_opened_body() -> bytes:
    return json.dumps({
        "action": "opened",
        "repository": {"full_name": REPO},
        "issue": {"number": 5, "title": "a thing",
                  "created_at": "2026-12-18T10:00:00Z",
                  "updated_at": "2026-12-18T10:00:00Z",
                  "labels": [], "assignees": []},
    }).encode("utf-8")


class WebhookReceiptTests(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmpdir.name)
        self.journal = SqliteJournal(self.tmp_path / "journal.db")
        tokens = TokenStore(self.tmp_path / "tokens.json")
        tokens.issue("reader")
        self.server = ThreadingHTTPServer(
            ("127.0.0.1", 0), make_handler(self.journal, tokens, SECRET)
        )
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever,
                         daemon=True).start()

    def tearDown(self):
        self.server.shutdown()
        self.journal.close()
        self._tmpdir.cleanup()

    def post(self, body: bytes, signature: str | None,
             event: str = "issues", delivery: str = ""):
        request = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/webhooks/github",
            data=body, method="POST")
        if signature is not None:
            request.add_header("X-Hub-Signature-256", signature)
        request.add_header("X-GitHub-Event", event)
        if delivery:
            request.add_header("X-GitHub-Delivery", delivery)
        try:
            with urllib.request.urlopen(request, timeout=10) as response:
                return response.status, json.loads(response.read())
        except urllib.error.HTTPError as err:
            return err.code, json.loads(err.read())

    def events(self):
        read = self.journal.read(from_seq=1)
        return [ev for _, ev in read.events]

    def receipts(self):
        return [ev for ev in self.events()
                if ev.type == "trigger.fired"]

    def test_a_delivered_delivery_earns_no_receipt(self):
        status, _ = self.post(issue_opened_body(),
                              sign(issue_opened_body()))
        self.assertEqual(status, 200)
        self.assertEqual([ev.type for ev in self.events()],
                         ["issue.opened"])
        self.assertEqual(self.receipts(), [])

    def test_a_bad_signature_is_refused_and_journaled(self):
        status, _ = self.post(issue_opened_body(), "sha256=deadbeef")
        self.assertEqual(status, 401)
        receipts = self.receipts()
        self.assertEqual(len(receipts), 1)
        receipt = receipts[0]
        self.assertEqual(receipt.provenance, "reported")
        self.assertEqual(receipt.ingress, "github-webhook")
        self.assertEqual(receipt.refs["trigger"], "webhook")
        self.assertEqual(receipt.refs["outcome"], "refused")
        # An unverified delivery carries no trusted repo.
        self.assertEqual(receipt.repo, "")

    def test_refusals_latch_inside_the_hour(self):
        for _ in range(3):
            status, _ = self.post(issue_opened_body(), "sha256=deadbeef")
            self.assertEqual(status, 401)
        self.assertEqual(len(self.receipts()), 1,
                         "a flood of refusals reads as one standing "
                         "refusal in the journal, not a flood")

    def test_an_unparseable_payload_is_refused_and_journaled(self):
        body = b"{not json"
        status, _ = self.post(body, sign(body))
        self.assertEqual(status, 400)
        receipts = self.receipts()
        self.assertEqual(len(receipts), 1)
        self.assertEqual(receipts[0].refs["outcome"], "refused")
        self.assertIn("did not parse", receipts[0].refs["detail"])

    def test_a_delivery_carrying_no_event_leaves_its_trace(self):
        body = json.dumps({
            "action": "edited",
            "repository": {"full_name": REPO},
            "issue": {"number": 5, "title": "a thing",
                      "labels": [], "assignees": []},
        }).encode("utf-8")
        status, payload = self.post(body, sign(body),
                                    delivery="delivery-1")
        self.assertEqual(status, 200)
        self.assertEqual(payload["appended"], 0)
        receipts = self.receipts()
        self.assertEqual(len(receipts), 1)
        self.assertEqual(receipts[0].refs["outcome"], "quiet")
        self.assertEqual(receipts[0].repo, REPO)

    def test_the_same_quiet_delivery_redelivered_dedupes(self):
        body = json.dumps({
            "action": "edited",
            "repository": {"full_name": REPO},
            "issue": {"number": 5, "title": "a thing",
                      "labels": [], "assignees": []},
        }).encode("utf-8")
        self.post(body, sign(body), delivery="delivery-1")
        self.post(body, sign(body), delivery="delivery-1")
        self.assertEqual(len(self.receipts()), 1)

    def edited_issue_body(self, repo: str) -> bytes:
        return json.dumps({
            "action": "edited",
            "repository": {"full_name": repo},
            "issue": {"number": 5, "title": "a thing",
                      "labels": [], "assignees": []},
        }).encode("utf-8")

    def test_quiet_receipts_latch_inside_the_hour(self):
        # GR #1514: distinct no-event deliveries of one class
        # for one repo inside the latch's hour read as one
        # standing receipt, not one receipt per delivery.
        body = self.edited_issue_body(REPO)
        for i in range(3):
            status, _ = self.post(body, sign(body),
                                  delivery=f"delivery-q{i}")
            self.assertEqual(status, 200)
        receipts = self.receipts()
        self.assertEqual(len(receipts), 1,
                         "three no-event deliveries inside the "
                         "hour stand as one quiet receipt")
        self.assertEqual(receipts[0].refs["outcome"], "quiet")

    def test_quiet_receipts_latch_per_repo_and_class(self):
        # The latch key is the repo and the delivery class:
        # another repo's no-event delivery, and another
        # class's, each earn their own standing receipt.
        body = self.edited_issue_body(REPO)
        self.post(body, sign(body), delivery="delivery-a")
        other_repo = self.edited_issue_body("ViraXVespa/DepthDriver")
        self.post(other_repo, sign(other_repo),
                  delivery="delivery-b")
        pr_body = json.dumps({
            "action": "edited",
            "repository": {"full_name": REPO},
            "pull_request": {"number": 7, "title": "a change"},
        }).encode("utf-8")
        self.post(pr_body, sign(pr_body), event="pull_request",
                  delivery="delivery-c")
        receipts = self.receipts()
        self.assertEqual(len(receipts), 3)
        keys = {(r.repo, r.refs["detail"].split()[1])
                for r in receipts}
        self.assertEqual(keys, {
            (REPO, "issues"),
            ("ViraXVespa/DepthDriver", "issues"),
            (REPO, "pull_request"),
        })


class ReceiptLatchTests(unittest.TestCase):
    """The latch itself (GR #1514, the refusals' form): a key
    earns one receipt per window; receipts inside the window
    are counted, and the count is what the next earned receipt
    carries."""

    def test_earn_counts_suppressed_inside_the_window(self):
        latch = ReceiptLatch(window=3600.0)
        self.assertEqual(latch.earn("k", 1000.0), 0)
        self.assertIsNone(latch.earn("k", 1010.0))
        self.assertIsNone(latch.earn("k", 1020.0))
        # The next window's earn returns the two suppressed.
        self.assertEqual(latch.earn("k", 1000.0 + 3601.0), 2)
        # And the count resets with the new standing receipt.
        self.assertIsNone(latch.earn("k", 1000.0 + 3602.0))
        self.assertEqual(latch.earn("k", 1000.0 + 7202.0), 1)

    def test_keys_latch_independently(self):
        latch = ReceiptLatch(window=3600.0)
        self.assertEqual(latch.earn("a", 1000.0), 0)
        self.assertEqual(latch.earn("b", 1001.0), 0)
        self.assertIsNone(latch.earn("a", 1002.0))
        self.assertIsNone(latch.earn("b", 1003.0))


def check_run_body() -> bytes:
    return json.dumps({
        "action": "completed",
        "repository": {"full_name": REPO},
        "check_run": {
            "id": 101, "name": "tests", "head_sha": "abc1234def",
            "status": "completed", "conclusion": "failure",
            "completed_at": "2026-12-18T10:05:00Z",
            "check_suite": {"id": 55},
            "pull_requests": [{
                "number": 11,
                "head": {"ref": "seat/fixture", "sha": "abc1234def"},
                "base": {"ref": "main", "sha": "0000000aaa"},
            }],
        },
    }).encode("utf-8")


class WebhookCheckRunReceiptTests(unittest.TestCase):
    """The settled red at the intake's own door (GR #1479,
    and GR #1514's shrink): a check-run delivery whose head
    stands settled red derives its ``ci.red`` (and, since
    GR #1698, its settlement record ``ci.settled``) and
    earns no quiet receipt; one whose head has not settled
    red keeps the receipt — its class is the genuinely
    unmoved, and it shrinks by exactly the settled reds."""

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

    def test_a_red_so_far_delivery_keeps_its_quiet_receipt(self):
        self.facts = ([
            {"name": "tests", "status": "completed", "conclusion": "failure", "suite": 55},
            {"name": "lint", "status": "in_progress", "conclusion": None, "suite": 55},
        ], self.SUITES)
        status, payload = self.post(check_run_body())
        self.assertEqual(status, 200)
        self.assertEqual(payload["appended"], 0)
        events = self.events()
        self.assertEqual([ev.type for ev in events], ["trigger.fired"])
        self.assertEqual(events[0].refs["outcome"], "quiet")
        self.assertIn("check_run", events[0].refs["detail"])


if __name__ == "__main__":
    unittest.main()
