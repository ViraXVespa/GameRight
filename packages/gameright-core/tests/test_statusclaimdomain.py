"""The claims journal leg's read (GR #1691's composed
read, re-homed GR #1729): the derivation in one request —
the serve composes the journal's standing claims with
their span, and the client asks once.

The fake serve stands in the publish endpoint's own
form: /claims answers the derivation's rows (repo,
number, worker, desk, door, taken_at, taken_seq) with
the span the composition states (derived_through,
standing_claims). These tests are the sole proof of the
composed read's behavior at this seam: the derivation
answered in exactly one request, the specimen's
truncated transfer refusing the read whole in plain
words instead of escaping as a raw transport error, and
an answer short of its own stated count naming itself
short — the composition carries its span and count so a
short read cannot pass as the whole.
"""
from __future__ import annotations

import json
import threading
import unittest
import urllib.parse
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from gameright.core.statusclaimjournal import Journal, JournalProblem


def _claim(seq: int, number: int, agent: str,
           door: str = "signal.claims") -> dict:
    return {
        "repo": "GameRight",
        "number": number,
        "worker": agent,
        "desk": "GameRight",
        "door": door,
        "taken_at": 1_700_000_000.0 + seq,
        "taken_seq": seq,
    }


class _Serve:
    """The composed claims read in the endpoint's form,
    over a fixed derivation: `claims` rows standing,
    through seq `through`. `truncate` makes the one
    response's body end before its stated length;
    `short_by` makes the composition ship that many
    fewer claims than its span states; `span_override`
    replaces the span wholesale."""

    def __init__(self, claims: list | None = None, through: int = 0,
                 truncate: bool = False, short_by: int = 0,
                 span_override: dict | None = None):
        self.claims = claims or []
        self.through = through
        self.truncate = truncate
        self.short_by = short_by
        self.span_override = span_override
        self.requests: list[str] = []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):  # silence
                pass

            def do_GET(self):
                parsed = urllib.parse.urlparse(self.path)
                outer.requests.append(parsed.path)
                if parsed.path == "/claims":
                    span = outer.span_override or {
                        "derived_through": outer.through,
                        "standing_claims": len(outer.claims),
                    }
                    shipped = outer.claims[
                        :len(outer.claims) - outer.short_by
                    ] if outer.short_by else outer.claims
                    payload = {
                        "claims": shipped,
                        "span": span,
                        "latest": outer.through,
                    }
                    body = json.dumps(payload).encode("utf-8")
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
                    self._answer(payload)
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


class StandingClaimsComposedTests(unittest.TestCase):
    def _journal(self, serve: _Serve) -> Journal:
        return Journal(serve.url, "main", {"Authorization": "Bearer token", "X-GameRight-Surface": "main"})

    def test_derivation_composed_in_one_request(self):
        serve = _Serve(claims=[
            _claim(101, 1500, "gr-a"),
            _claim(2600, 1680, "gr-b", door="signal.routes"),
        ], through=2600)
        try:
            claims, span = self._journal(serve).standing_claims()
        finally:
            serve.close()
        # The derivation is answered in exactly one
        # request to the composed read — no scan, no
        # window, no tail walk.
        self.assertEqual(serve.requests, ["/claims"])
        self.assertEqual(span, {
            "derived_through": 2600, "standing_claims": 2,
        })
        # Every standing claim stands, oldest first,
        # normalized to the ledger's shape.
        self.assertEqual(
            [(c["seq"], c["repo"], c["issue"], c["agent"], c["door"])
             for c in claims],
            [(101, "GameRight", 1500, "gr-a", "signal.claims"),
             (2600, "GameRight", 1680, "gr-b", "signal.routes")],
        )
        self.assertEqual(
            claims[0]["at"],
            datetime.fromtimestamp(1_700_000_101.0, timezone.utc),
        )

    def test_truncated_answer_refuses_whole(self):
        serve = _Serve(claims=[_claim(12, 1680, "gr-b")],
                       through=12, truncate=True)
        try:
            with self.assertRaises(JournalProblem) as caught:
                self._journal(serve).standing_claims()
        finally:
            serve.close()
        # The one response ending before its stated
        # length is a journal problem in plain words at
        # this seam; no partial read returns.
        self.assertIn("/claims", str(caught.exception))
        self.assertEqual(serve.requests, ["/claims"])

    def test_short_answer_names_itself(self):
        serve = _Serve(claims=[
            _claim(101, 1500, "gr-a"),
            _claim(2600, 1680, "gr-b"),
        ], through=2600, short_by=1)
        try:
            with self.assertRaises(JournalProblem) as caught:
                self._journal(serve).standing_claims()
        finally:
            serve.close()
        # The composition stated two standing claims and
        # shipped one: the read names itself short
        # against its own span and refuses whole.
        self.assertIn("names itself short", str(caught.exception))
        self.assertIn("stated count 2", str(caught.exception))

    def test_a_span_without_its_numbers_refuses(self):
        serve = _Serve(claims=[], through=12,
                       span_override={"standing_claims": 0})
        try:
            with self.assertRaises(JournalProblem) as caught:
                self._journal(serve).standing_claims()
        finally:
            serve.close()
        self.assertIn("derived_through", str(caught.exception))

    def test_an_empty_derivation_reads_empty(self):
        serve = _Serve(claims=[], through=12)
        try:
            claims, span = self._journal(serve).standing_claims()
        finally:
            serve.close()
        self.assertEqual(serve.requests, ["/claims"])
        self.assertEqual(claims, [])
        self.assertEqual(span, {
            "derived_through": 12, "standing_claims": 0,
        })


if __name__ == "__main__":
    unittest.main()
