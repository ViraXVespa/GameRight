"""The claims journal leg's read (GR #1691): the whole
span in one request — the serve composes the window's
claim events with their span, and the client asks once.

The fake serve stands in the publish endpoint's own
form: /claims answers ``scan`` with the window's claim
events and the span the composition states (from_seq,
latest, scanned, claim events found). These tests are
the sole proof of the composed read's behavior at this
seam: the window answered in exactly one request (the
paged walk of GR #1680's cure is retired — no /health,
no /tail), the specimen's truncated transfer refusing
the read whole in plain words instead of escaping as a
raw transport error, and an answer short of its own
stated count naming itself short — the composition
carries its span and count so a short read cannot pass
as the window.
"""
from __future__ import annotations

import json
import threading
import unittest
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from gameright.core.statusclaimjournal import Journal, JournalProblem

CLAIM_KINDS = ("claim.taken", "claim.released")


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
    """The composed claims read in the endpoint's form,
    over a fixed journal of `total` events; claim events
    stand at the seqs `claims` maps to (kind, issue,
    agent). `truncate` makes the one response's body end
    before its stated length; `short_by` makes the
    composition ship that many fewer claim events than
    its span states."""

    def __init__(self, total: int, claims: dict | None = None,
                 truncate: bool = False, short_by: int = 0):
        self.items = []
        claims = claims or {}
        for seq in range(1, total + 1):
            if seq in claims:
                kind, issue, agent = claims[seq]
                self.items.append(_envelope(seq, kind, issue, agent))
            else:
                self.items.append(_envelope(seq))
        self.total = total
        self.truncate = truncate
        self.short_by = short_by
        self.requests: list[str] = []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):  # silence
                pass

            def do_GET(self):
                parsed = urllib.parse.urlparse(self.path)
                query = urllib.parse.parse_qs(parsed.query)
                outer.requests.append(parsed.path)
                if parsed.path == "/claims":
                    scan = int(query["scan"][0])
                    floor = max(1, outer.total - scan + 1)
                    window = [
                        item for item in outer.items
                        if item["seq"] >= floor
                    ]
                    found = [
                        item for item in window
                        if item["event"]["type"] in CLAIM_KINDS
                    ]
                    span = {
                        "from_seq": floor,
                        "latest": outer.total,
                        "scanned": len(window),
                        "claim_events": len(found),
                    }
                    shipped = found[:len(found) - outer.short_by] \
                        if outer.short_by else found
                    body = json.dumps({
                        "events": shipped,
                        "span": span,
                        "latest": outer.total,
                    }).encode("utf-8")
                    if outer.truncate:
                        self.send_response(200)
                        self.send_header(
                            "Content-Type", "application/json")
                        self.send_header(
                            "Content-Length", str(len(body) + 5000))
                        self.end_headers()
                        self.wfile.write(body)
                        self.close_connection = True
                        return
                    self._answer({
                        "events": shipped,
                        "span": span,
                        "latest": outer.total,
                    })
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


class ClaimEventsComposedTests(unittest.TestCase):
    def _journal(self, serve: _Serve) -> Journal:
        return Journal(serve.url, "main", "token")

    def test_window_composed_in_one_request(self):
        serve = _Serve(2600, claims={
            101: ("claim.taken", 1500, "gr-a"),
            1500: ("claim.released", 1500, "gr-a"),
            2600: ("claim.taken", 1680, "gr-b"),
        })
        try:
            events, span = self._journal(serve).claim_events(scan=2500)
        finally:
            serve.close()
        # The window is seq 101–2600, answered in exactly
        # one request to the composed read — no health
        # probe, no tail walk.
        self.assertEqual(serve.requests, ["/claims"])
        self.assertEqual(span, {
            "from_seq": 101, "latest": 2600,
            "scanned": 2500, "claim_events": 3,
        })
        # Every claim event in the window stands, oldest
        # first — including the head's, which the unpaged
        # form's silent slice and the paged form's
        # transport both lost in their specimens.
        self.assertEqual(
            [(e["seq"], e["kind"], e["issue"], e["agent"])
             for e in events],
            [(101, "claim.taken", 1500, "gr-a"),
             (1500, "claim.released", 1500, "gr-a"),
             (2600, "claim.taken", 1680, "gr-b")],
        )

    def test_truncated_answer_refuses_whole(self):
        serve = _Serve(2600, truncate=True)
        try:
            with self.assertRaises(JournalProblem) as caught:
                self._journal(serve).claim_events(scan=2500)
        finally:
            serve.close()
        # The one response ending before its stated
        # length is a journal problem in plain words at
        # this seam; no partial read returns.
        self.assertIn("/claims", str(caught.exception))
        self.assertEqual(serve.requests, ["/claims"])

    def test_short_answer_names_itself(self):
        serve = _Serve(2600, claims={
            101: ("claim.taken", 1500, "gr-a"),
            2600: ("claim.taken", 1680, "gr-b"),
        }, short_by=1)
        try:
            with self.assertRaises(JournalProblem) as caught:
                self._journal(serve).claim_events(scan=2500)
        finally:
            serve.close()
        # The composition stated two claim events and
        # shipped one: the read names itself short
        # against its own span and refuses whole.
        self.assertIn("names itself short", str(caught.exception))
        self.assertIn("stated count 2", str(caught.exception))

    def test_journal_smaller_than_the_window(self):
        serve = _Serve(12, claims={12: ("claim.taken", 1680, "gr-b")})
        try:
            events, span = self._journal(serve).claim_events()
        finally:
            serve.close()
        self.assertEqual(serve.requests, ["/claims"])
        self.assertEqual(span["from_seq"], 1)
        self.assertEqual(span["scanned"], 12)
        self.assertEqual([e["seq"] for e in events], [12])


if __name__ == "__main__":
    unittest.main()
