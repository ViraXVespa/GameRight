from __future__ import annotations
from privacykit import *  # noqa: F401,F403
import json
import tempfile
import threading
import unittest
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
from gameright.signal import privacy  # noqa: E402
from gameright.signal.journal import SqliteJournal  # noqa: E402
from gameright.signal.publish import make_handler  # noqa: E402
from gameright.signal.tokens import TokenStore  # noqa: E402
from privacykit import MARKS, SECRETS, private_issue_event, private_pr_event, private_worker_event, public_event


class RouteTests(unittest.TestCase):
    """The acceptance's proof form, over HTTP: the raw
    served bytes of /state, /feed and /tail carry none of
    the specimen's content strings, and the public event's
    served form is byte-for-byte its uncensored form."""

    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmpdir.name)
        self.journal = SqliteJournal(self.tmp_path / "journal.db")
        tokens = TokenStore(self.tmp_path / "tokens.json")
        self.token = tokens.issue("reader")
        for ev in (private_issue_event(), private_pr_event(),
                   private_worker_event(), public_event()):
            self.journal.append(ev)
        self.server = ThreadingHTTPServer(
            ("127.0.0.1", 0),
            make_handler(self.journal, tokens, "hook-secret",
                         privacy_marks=lambda: MARKS))
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever,
                         daemon=True).start()
        self.plain = ThreadingHTTPServer(
            ("127.0.0.1", 0),
            make_handler(self.journal, tokens, "hook-secret"))
        self.plain_port = self.plain.server_address[1]
        threading.Thread(target=self.plain.serve_forever,
                         daemon=True).start()

    def tearDown(self):
        self.server.shutdown()
        self.plain.shutdown()
        self.journal.close()
        self._tmpdir.cleanup()

    def get_bytes(self, path, port=None, token=None):
        request = urllib.request.Request(
            f"http://127.0.0.1:{port or self.port}{path}")
        if token:
            request.add_header("Authorization", f"Bearer {token}")
        with urllib.request.urlopen(request, timeout=30) as r:
            return r.read()

    def test_no_secret_leaves_through_any_read_form(self):
        for path in ("/state", "/state?initial=1", "/feed",
                     "/state?from_seq=1"):
            blob = self.get_bytes(path).decode("utf-8")
            for secret in SECRETS:
                self.assertNotIn(secret, blob, f"{secret} via {path}")
        blob = self.get_bytes("/tail?from=1",
                              token=self.token).decode("utf-8")
        for secret in SECRETS:
            self.assertNotIn(secret, blob, f"{secret} via /tail")

    def test_the_censored_entry_stands_present_in_the_state(self):
        data = json.loads(self.get_bytes("/state"))
        item = data["state"]["items"]["private#5"]
        self.assertEqual(item["title"], privacy.CENSORED_LABEL)
        self.assertIn("GameRight#1471", data["state"]["items"])

    def test_the_public_event_serves_byte_for_byte(self):
        censored = json.loads(self.get_bytes("/feed"))
        plain = json.loads(self.get_bytes("/feed",
                                          port=self.plain_port))
        mine = [e for e in censored["events"]
                if e.get("repo") == "ViraXVespa/GameRight"]
        theirs = [e for e in plain["events"]
                  if e.get("repo") == "ViraXVespa/GameRight"]
        self.assertEqual(len(mine), 1)
        self.assertEqual(json.dumps(mine[0], sort_keys=True),
                         json.dumps(theirs[0], sort_keys=True))


if __name__ == "__main__":
    unittest.main()
