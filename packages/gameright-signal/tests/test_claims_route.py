"""The claims read, composed and served (GR #1691):
the serve's /claims route — the window's claim events
answered in one response, with the span the
composition states.

The specimens run over HTTP against the real handler
bound to a real journal, in the deliveries route
suite's form: the composition filters the window to
the claim kinds, the span names what the walk covered
(so a short read names itself against it), the window
bound excludes what stands older than it, and the
route is token-gated like the tail it replaces for
this read.
"""

from __future__ import annotations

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

from gameright.signal.envelope import make_event  # noqa: E402
from gameright.signal.journal import SqliteJournal  # noqa: E402
from gameright.signal.publish import make_handler  # noqa: E402
from gameright.signal.tokens import TokenStore  # noqa: E402

R = "ViraXVespa/GameRight"
T0 = 1_000_000.0
SECRET = "hook-secret"


def event(source_key: str, kind: str, occurred_at: float,
          issue: int = 0, agent: str = ""):
    refs = {"issue": issue, "door": "status"} if issue else {}
    return make_event(
        kind,
        occurred_at=occurred_at,
        observed_at=occurred_at,
        provenance="reported",
        source_key=source_key,
        source_record={},
        ingress="test",
        repo=R,
        worker=agent,
        refs=refs,
        summary=f"event {source_key}",
    )


class ClaimsRouteTests(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        tmp = Path(self._tmpdir.name)
        self.journal = SqliteJournal(tmp / "journal.db")
        tokens = TokenStore(tmp / "tokens.json")
        self.token = tokens.issue("reader")
        self.server = ThreadingHTTPServer(
            ("127.0.0.1", 0),
            make_handler(self.journal, tokens, SECRET),
        )
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def tearDown(self):
        self.server.shutdown()
        self.journal.close()
        self._tmpdir.cleanup()

    def _call(self, path: str, auth: bool = True):
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}", method="GET")
        if auth:
            req.add_header("Authorization", f"Bearer {self.token}")
        try:
            with urllib.request.urlopen(req) as resp:
                return resp.status, json.loads(resp.read() or b"{}")
        except urllib.error.HTTPError as exc:
            return exc.code, json.loads(exc.read() or b"{}")

    def _fill(self, kinds: list[str]):
        for i, kind in enumerate(kinds):
            self.journal.append(event(
                f"e:{i}", kind, T0 + i,
                issue=1500 if kind.startswith("claim.") else 0,
                agent="gr-a" if kind.startswith("claim.") else "",
            ))

    def test_the_composition_filters_to_the_claim_kinds(self):
        self._fill([
            "worker.started", "claim.taken", "issue.updated",
            "claim.released", "worker.finished",
        ])
        status, payload = self._call("/claims?scan=50000")
        self.assertEqual(status, 200)
        self.assertEqual(
            [(item["seq"], item["event"]["type"])
             for item in payload["events"]],
            [(2, "claim.taken"), (4, "claim.released")],
        )
        # The span states the whole composition: the
        # window's floor, the head, what the walk read,
        # and what it found.
        self.assertEqual(payload["span"], {
            "from_seq": 1, "latest": 5,
            "scanned": 5, "claim_events": 2,
        })
        self.assertEqual(payload["latest"], 5)

    def test_the_window_bound_excludes_the_older_claim(self):
        self._fill([
            "claim.taken", "worker.started", "worker.started",
            "worker.started", "claim.released",
        ])
        status, payload = self._call("/claims?scan=3")
        self.assertEqual(status, 200)
        # The window is seq 3–5: the claim at seq 1
        # stands outside it, and the span says so.
        self.assertEqual(
            [item["seq"] for item in payload["events"]], [5])
        self.assertEqual(payload["span"], {
            "from_seq": 3, "latest": 5,
            "scanned": 3, "claim_events": 1,
        })

    def test_the_default_scan_is_the_standing_span(self):
        self._fill(["claim.taken"])
        status, payload = self._call("/claims")
        self.assertEqual(status, 200)
        self.assertEqual(payload["span"]["scanned"], 1)
        self.assertEqual(payload["span"]["claim_events"], 1)

    def test_the_route_is_token_gated_like_the_tail(self):
        self._fill(["claim.taken"])
        status, _payload = self._call("/claims?scan=10", auth=False)
        self.assertEqual(status, 401)


if __name__ == "__main__":
    unittest.main()
