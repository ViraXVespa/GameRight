"""The claims journal leg's read (GR #1680): the
windowed scan walks its window in pages, so the read
completes at any journal size — and refuses whole,
never partial, when a page fails.

The fake serve stands in the publish endpoint's own
form: /health carries the head count; /tail answers
``from``/``limit`` with the handler's standing bound
(default 50, capped at 1,000). These tests are the
sole proof of the scan's paging behavior: the window
assembling across pages (including claim events
standing past the first page, where the unpaged read
silently stopped), and the specimen's truncated
transfer — one response body ending before its stated
length — refusing the read whole in plain words
instead of escaping as a raw transport error or
returning a prefix as the window.
"""
from __future__ import annotations

import json
import threading
import unittest
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from gameright.core import statusclaimjournal
from gameright.core.statusclaimjournal import Journal, JournalProblem


def _envelope(seq: int, kind: str = "worker.started",
              issue: int = 0, agent: str = "") -> dict:
    event = {
        "type": kind,
        "occurred_at": 1_700_000_000.0 + seq,
        "repo": "ViraXVespa/GameRight",
        "worker": agent,
        "refs": {},
    }
    if issue:
        event["refs"] = {"issue": issue, "door": "status"}
    return {"seq": seq, "event": event}


class _Serve:
    """The tail surface in the endpoint's form, over a
    fixed journal of `total` events; claim events stand
    at the seqs `claims` maps to (kind, issue, agent).
    `truncate_page` (1-based over /tail requests) makes
    that page's body end before its stated length."""

    def __init__(self, total: int, claims: dict | None = None,
                 truncate_page: int = 0):
        self.items = []
        claims = claims or {}
        for seq in range(1, total + 1):
            if seq in claims:
                kind, issue, agent = claims[seq]
                self.items.append(_envelope(seq, kind, issue, agent))
            else:
                self.items.append(_envelope(seq))
        self.total = total
        self.truncate_page = truncate_page
        self.tail_requests = 0
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):  # silence
                pass

            def do_GET(self):
                parsed = urllib.parse.urlparse(self.path)
                query = urllib.parse.parse_qs(parsed.query)
                if parsed.path == "/health":
                    self._answer({"events": outer.total})
                    return
                if parsed.path == "/tail":
                    outer.tail_requests += 1
                    from_seq = int(query["from"][0])
                    limit = int(query.get("limit", ["50"])[0])
                    limit = max(1, min(limit, 1000))
                    page = [
                        item for item in outer.items
                        if item["seq"] >= from_seq
                    ][:limit]
                    body = json.dumps(
                        {"events": page, "latest": outer.total}
                    ).encode("utf-8")
                    if outer.tail_requests == outer.truncate_page:
                        self.send_response(200)
                        self.send_header(
                            "Content-Type", "application/json")
                        self.send_header(
                            "Content-Length", str(len(body) + 5000))
                        self.end_headers()
                        self.wfile.write(body)
                        self.close_connection = True
                        return
                    self._answer({"events": page,
                                  "latest": outer.total})
                    return
                self.send_response(404)
                self.end_headers()

            def _answer(self, payload):
                body = json.dumps(payload).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(
            target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = f"http://127.0.0.1:{self.server.server_port}"

    def close(self):
        self.server.shutdown()
        self.server.server_close()


class ClaimEventsPagingTests(unittest.TestCase):
    def _journal(self, serve: _Serve) -> Journal:
        return Journal(serve.url, "main", "token")

    def test_window_assembles_across_pages(self):
        serve = _Serve(2600, claims={
            101: ("claim.taken", 1500, "gr-a"),
            1500: ("claim.released", 1500, "gr-a"),
            2600: ("claim.taken", 1680, "gr-b"),
        })
        try:
            events, span = self._journal(serve).claim_events(scan=2500)
        finally:
            serve.close()
        # The window is seq 101–2600: three pages of
        # 1,000 walked, not one request.
        self.assertEqual(serve.tail_requests, 3)
        self.assertEqual(span, {
            "from_seq": 101, "latest": 2600,
            "scanned": 2500, "claim_events": 3,
        })
        # Every claim event in the window stands,
        # oldest first — including the head's, past
        # both the old default page and the first
        # paged answer.
        self.assertEqual(
            [(e["seq"], e["kind"], e["issue"], e["agent"])
             for e in events],
            [(101, "claim.taken", 1500, "gr-a"),
             (1500, "claim.released", 1500, "gr-a"),
             (2600, "claim.taken", 1680, "gr-b")],
        )

    def test_truncated_page_refuses_whole(self):
        serve = _Serve(2600, truncate_page=2)
        try:
            with self.assertRaises(JournalProblem) as caught:
                self._journal(serve).claim_events(scan=2500)
        finally:
            serve.close()
        # The refusal names where the scan stopped and
        # what it had covered; no partial scan returns.
        self.assertIn("stopped at seq 1101", str(caught.exception))
        self.assertIn("after 1000", str(caught.exception))

    def test_journal_smaller_than_the_window(self):
        serve = _Serve(12, claims={12: ("claim.taken", 1680, "gr-b")})
        try:
            events, span = self._journal(serve).claim_events()
        finally:
            serve.close()
        self.assertEqual(serve.tail_requests, 1)
        self.assertEqual(span["from_seq"], 1)
        self.assertEqual(span["scanned"], 12)
        self.assertEqual([e["seq"] for e in events], [12])


if __name__ == "__main__":
    unittest.main()
