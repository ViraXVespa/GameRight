from __future__ import annotations
from domainservekit import *  # noqa: F401,F403
import unittest
from domainservekit import _Http


class DomainServePostgres_part5:
    def test_the_read_connections_carry_the_statement_bound(self):
        # GR #1642: the read bound stands at the serve's
        # one connection seam — a connection the reads
        # take reads its statement_timeout back as the
        # weighed thirty seconds, and the refresher's
        # ear, the one unbounded caller, reads none.
        db = self.domain._connect()
        try:
            shown = db.execute(
                "SHOW statement_timeout").fetchone()[0]
        finally:
            db.close()
        self.assertEqual(shown, "30s")
        ear = self.domain._connect(bound=False)
        try:
            ear_shown = ear.execute(
                "SHOW statement_timeout").fetchone()[0]
        finally:
            ear.close()
        self.assertEqual(ear_shown, "0")

    def test_a_statement_past_the_bound_is_cancelled_by_the_store(self):
        # GR #1642: a statement that runs long on a
        # read connection — the specimen's composing
        # read, in its current form — is cancelled by
        # the store at the bound: it raises the
        # cancellation at thirty seconds rather than
        # holding its reader without limit, and the
        # routes' standing refusal names that answer
        # (the route specimen below).
        import time

        import psycopg

        db = self.domain._connect()
        try:
            started = time.monotonic()
            with self.assertRaises(psycopg.errors.QueryCanceled):
                db.execute("SELECT pg_sleep(31)")
            elapsed = time.monotonic() - started
        finally:
            db.close()
        self.assertGreaterEqual(elapsed, 28.0)
        self.assertLess(elapsed, 45.0)


def _cancelled() -> Exception:
    """The store's cancellation, as the layer surfaces
    it: psycopg's QueryCanceled where the driver
    stands, and — in a tier without the postgres
    extra — an exception carrying the cancellation's
    own words. The route cannot tell them apart,
    which is the route's contract: every failure of
    the read is refused the same named way."""
    try:
        import psycopg

        return psycopg.errors.QueryCanceled(
            "canceling statement due to statement timeout")
    except ImportError:
        return Exception(
            "canceling statement due to statement timeout")


class _CancelledDomain:
    """The layer whose composition the store cancelled
    at the bound: its reads raise the cancellation the
    store surfaces — the composed document's read, and
    (GR #2776) the page state's read the public leg
    takes first, with the marks record's read beside
    it — its health answers the standing. The routes'
    half of GR #1642's cure — the cancelled composition
    is refused named, and the door keeps answering."""

    def read_state(self):
        raise _cancelled()

    def read_page_state(self):
        raise _cancelled()

    def layer_marks(self):
        raise _cancelled()

    def read_series(self, now):
        return {"t0": (now - 600.0) * 1000.0,
                "t1": now * 1000.0, "pts": []}

    def note_sample(self, at, viewers, document):
        pass

    def health(self):
        return {"tables_standing": 6,
                "presentation_ready": True,
                "presentation_generation": 1,
                "presentation_refreshed_at": None}


class CancelledCompositionRouteTests(unittest.TestCase):
    """GR #1642, the route specimen: a composition the
    store cancels at the bound answers /state with the
    named 503 — the state named, the reason carried —
    and /health on the same serve answers whole after
    it. The door is never silent."""

    def setUp(self):
        import tempfile
        import threading
        from http.server import ThreadingHTTPServer

        from gameright.signal import publish
        from gameright.signal.githubadapter import AdapterConfig
        from surfaceauthkit import registry

        self._tmp = tempfile.TemporaryDirectory()
        surfaces, _ = registry(self._tmp.name)
        handler = publish.make_domain_handler(
            _CancelledDomain(), surfaces, "test-secret", AdapterConfig())
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.port = self.server.server_address[1]
        self._thread = threading.Thread(
            target=self.server.serve_forever, daemon=True)
        self._thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self._tmp.cleanup()

    def test_state_refuses_a_cancelled_composition_named(self):
        http = _Http(f"http://127.0.0.1:{self.port}")
        status, answer = http.call("GET", "/state")
        self.assertEqual(status, 503)
        self.assertIn("does not answer", answer["error"])
        self.assertIn("statement timeout", answer["error"])
        status, answer = http.call("GET", "/health")
        self.assertEqual(status, 200)
        self.assertTrue(answer["domain"]["presentation_ready"])
