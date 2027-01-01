"""The domain claims read (GR #1691's composed read,
re-homed GR #1729, crossed to the domain form
GR #1959): the derivation in one request — the domain
serve composes the layer's standing claims with their
span, and the client asks once.

The fake serve stands in the domain serve's own form:
/claims answers the derivation's rows (repo, number,
worker, desk, taken_at) with the span the composition
states (standing_claims). These tests are the sole
proof of the composed read's behavior at this seam:
the derivation answered in exactly one request, the
specimen's truncated transfer refusing the read whole
in plain words instead of escaping as a raw transport
error, and an answer short of its own stated count
naming itself short — the composition carries its span
and count so a short read cannot pass as the whole.
"""
from __future__ import annotations

import json
import threading
import unittest
import urllib.parse
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from gameright.core.statusclaimdomain import DomainRead, ReadProblem


def _claim(order: int, number: int, agent: str) -> dict:
    return {
        "repo": "GameRight",
        "number": number,
        "worker": agent,
        "desk": "GameRight",
        "taken_at": 1_700_000_000.0 + order,
    }


class _Serve:
    """The composed claims read in the domain serve's
    form, over a fixed derivation: `claims` rows
    standing. `truncate` makes the one response's body
    end before its stated length; `short_by` makes the
    composition ship that many fewer claims than its
    span states; `span_override` replaces the span
    wholesale."""

    def __init__(self, claims: list | None = None,
                 truncate: bool = False, short_by: int = 0,
                 span_override: dict | None = None):
        self.claims = claims or []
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
                    span = outer.span_override if (
                        outer.span_override is not None
                    ) else {
                        "standing_claims": len(outer.claims),
                    }
                    shipped = outer.claims[
                        :len(outer.claims) - outer.short_by
                    ] if outer.short_by else outer.claims
                    payload = {
                        "claims": shipped,
                        "span": span,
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
    def _read(self, serve: _Serve) -> DomainRead:
        return DomainRead(serve.url, "main", {"Authorization": "Bearer token", "X-GameRight-Surface": "main"})

    def test_the_read_travels_the_serves_route(self):
        # GR #3112: the client opens through
        # the surface configuration's opener for
        # the serve's own address — the carriage
        # the serve's readers stand on.
        import urllib.request

        from gameright.core import surfacecredential

        seen = []
        real = surfacecredential.opener_for

        def recording(url, env=None):
            seen.append(url)
            return real(url, env)

        serve = _Serve(claims=[])
        surfacecredential.opener_for = recording
        try:
            self._read(serve).standing_claims()
        finally:
            surfacecredential.opener_for = real
            serve.close()
        self.assertEqual(seen, [serve.url])

    def test_derivation_composed_in_one_request(self):
        serve = _Serve(claims=[
            _claim(101, 1500, "gr-a"),
            _claim(2600, 1680, "gr-b"),
        ])
        try:
            claims, span = self._read(serve).standing_claims()
        finally:
            serve.close()
        # The derivation is answered in exactly one
        # request to the composed read — no scan, no
        # window, no tail walk.
        self.assertEqual(serve.requests, ["/claims"])
        self.assertEqual(span, {"standing_claims": 2})
        # Every standing claim stands, oldest first,
        # normalized to the ledger's shape.
        self.assertEqual(
            [(c["repo"], c["issue"], c["agent"], c["desk"])
             for c in claims],
            [("GameRight", 1500, "gr-a", "GameRight"),
             ("GameRight", 1680, "gr-b", "GameRight")],
        )
        self.assertEqual(
            claims[0]["at"],
            datetime.fromtimestamp(1_700_000_101.0, timezone.utc),
        )

    def test_truncated_answer_refuses_whole(self):
        serve = _Serve(claims=[_claim(12, 1680, "gr-b")],
                       truncate=True)
        try:
            with self.assertRaises(ReadProblem) as caught:
                self._read(serve).standing_claims()
        finally:
            serve.close()
        # The one response ending before its stated
        # length is a read problem in plain words at
        # this seam; no partial read returns.
        self.assertIn("/claims", str(caught.exception))
        self.assertEqual(serve.requests, ["/claims"])

    def test_short_answer_names_itself(self):
        serve = _Serve(claims=[
            _claim(101, 1500, "gr-a"),
            _claim(2600, 1680, "gr-b"),
        ], short_by=1)
        try:
            with self.assertRaises(ReadProblem) as caught:
                self._read(serve).standing_claims()
        finally:
            serve.close()
        # The composition stated two standing claims and
        # shipped one: the read names itself short
        # against its own span and refuses whole.
        self.assertIn("names itself short", str(caught.exception))
        self.assertIn("stated count 2", str(caught.exception))

    def test_a_span_without_its_count_refuses(self):
        serve = _Serve(claims=[], span_override={})
        try:
            with self.assertRaises(ReadProblem) as caught:
                self._read(serve).standing_claims()
        finally:
            serve.close()
        self.assertIn("standing_claims", str(caught.exception))

    def test_an_empty_derivation_reads_empty(self):
        serve = _Serve(claims=[])
        try:
            claims, span = self._read(serve).standing_claims()
        finally:
            serve.close()
        self.assertEqual(serve.requests, ["/claims"])
        self.assertEqual(claims, [])
        self.assertEqual(span, {"standing_claims": 0})


if __name__ == "__main__":
    unittest.main()
