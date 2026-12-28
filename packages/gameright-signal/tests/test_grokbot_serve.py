"""Unit tests for POST /observations, GET /deliveries refs, and desk-scoped ack."""
from __future__ import annotations

import datetime
import threading
import unittest
from http.server import ThreadingHTTPServer
from tempfile import TemporaryDirectory

from gameright.signal.publish.domain_serve import DomainServe
from gameright.signal.publish.domain_serve_handler import make_domain_handler

from domainservekit import _Http, _free_port
from surfaceauthkit import registry


class _MemCursor:
    def __init__(self, rows=None, rowcount: int = 0):
        self._rows = list(rows or [])
        self.rowcount = rowcount

    def fetchall(self):
        return list(self._rows)

    def fetchone(self):
        return self._rows[0] if self._rows else None


class _MemDomainDB:
    """In-memory fake Postgres connection exercising DomainSurfaceSink & deliveries."""

    def __init__(self):
        self.observations: dict[str, tuple] = {}
        self.workers: dict[str, dict] = {}
        self.deliveries: list[dict] = []

    def execute(self, sql: str, params=()):
        s = " ".join(sql.split())
        if s.startswith("INSERT INTO surface_observations"):
            source_key = params[7]
            if source_key in self.observations:
                return _MemCursor(rowcount=0)
            self.observations[source_key] = params
            return _MemCursor(rowcount=1)
        if s.startswith("INSERT INTO workers"):
            name = params[0]
            self.workers.setdefault(name, {"alive": False, "last_seen": None})
            return _MemCursor(rowcount=1)
        if s.startswith("UPDATE workers SET alive"):
            alive, ts, name = params[0], float(params[1]), params[2]
            row = self.workers[name]
            if row["last_seen"] is None or ts >= row["last_seen"]:
                row["alive"] = bool(alive)
                row["last_seen"] = ts
            return _MemCursor(rowcount=1)
        if s.startswith("SELECT desk FROM surfaces WHERE key"):
            # The pending read's address resolution
            # (GR #2271, slice 2): no surfaces row stands
            # in this double, so an argument stands as no
            # key and reads as a desk name, as it did
            # before the address stood.
            return _MemCursor(rows=[])
        if s.startswith("SELECT id, desk, sender, addressee, kind, summary, ask, refs, created_at FROM deliveries"):
            desk = params[0] if params else None
            rows = [
                (d["id"], d["desk"], d.get("sender"), d.get("addressee"), d["kind"], d["summary"], d.get("ask"), d["refs"], d["created_at"])
                for d in self.deliveries
                if d["delivered_at"] is None and (desk is None or d["desk"] == desk)
            ]
            return _MemCursor(rows=rows)
        if s.startswith("UPDATE deliveries SET delivered_at = now()"):
            ids = set(params[0])
            desk = params[1] if len(params) > 1 else None
            marked = 0
            for d in self.deliveries:
                if d["id"] in ids and d["delivered_at"] is None:
                    if desk is None or d["desk"] == desk:
                        d["delivered_at"] = 1.0
                        marked += 1
            return _MemCursor(rowcount=marked)
        raise AssertionError(f"unexpected SQL: {s}")

    def commit(self):
        pass

    def rollback(self):
        pass

    def close(self):
        pass


class TestDomainServeObservationsAndDeliveries(unittest.TestCase):
    def _make_server(self):
        db = _MemDomainDB()
        serve = object.__new__(DomainServe)
        serve._write_lock = threading.Lock()
        serve._write_db = db
        serve._connect = lambda: db
        return db, serve

    def test_post_observations_and_deliveries_http(self):
        db, domain = self._make_server()
        now = datetime.datetime(2026, 12, 27, 13, 0, tzinfo=datetime.timezone.utc)
        db.deliveries = [
            {"id": 1, "desk": "signal", "kind": "wake", "summary": "check PR",
             "ask": "Take up the PR and answer on its card.",
             "refs": {"pr": 2250}, "created_at": now, "delivered_at": None},
            {"id": 2, "desk": "other", "kind": "wake", "summary": "other desk",
             "refs": '{"issue":9}', "created_at": now, "delivered_at": None},
        ]
        with TemporaryDirectory() as tmp:
            surfaces, signed = registry(tmp, "grok-bot")
            port = _free_port()
            handler = make_domain_handler(domain, surfaces, "whsec")
            httpd = ThreadingHTTPServer(("127.0.0.1", port), handler)
            t = threading.Thread(target=httpd.serve_forever, daemon=True)
            t.start()
            try:
                base = f"http://127.0.0.1:{port}"
                unauth = _Http(base)
                status, _ = unauth.call("POST", "/observations", {"kind": "started", "worker": "w1"})
                self.assertEqual(status, 401)

                client = _Http(base, signed=signed["grok-bot"])
                status, ans = client.call("POST", "/observations", {
                    "kind": "started", "worker": "gb-1", "desk": "signal",
                    "source_key": "k-1", "occurred_at": 100.0, "summary": "boot",
                })
                self.assertEqual(status, 202)
                self.assertEqual(ans, {"accepted": 1, "duplicates": 0, "total": 1})
                self.assertTrue(db.workers["gb-1"]["alive"])
                self.assertEqual(db.workers["gb-1"]["last_seen"], 100.0)

                # Idempotent duplicate source_key
                status, ans = client.call("POST", "/observations", {
                    "kind": "started", "worker": "gb-1", "desk": "signal",
                    "source_key": "k-1", "occurred_at": 100.0,
                })
                self.assertEqual(status, 202)
                self.assertEqual(ans, {"accepted": 0, "duplicates": 1, "total": 1})

                # Batch observations including finished -> alive=False
                status, ans = client.call("POST", "/observations", {
                    "observations": [
                        {"kind": "activity", "worker": "gb-1", "desk": "signal",
                         "source_key": "k-2", "occurred_at": 150.0, "summary": "editing"},
                        {"kind": "finished", "worker": "gb-1", "desk": "signal",
                         "source_key": "k-3", "occurred_at": 200.0, "summary": "done"},
                    ],
                })
                self.assertEqual(status, 202)
                self.assertEqual(ans, {"accepted": 2, "duplicates": 0, "total": 2})
                self.assertFalse(db.workers["gb-1"]["alive"])
                self.assertEqual(db.workers["gb-1"]["last_seen"], 200.0)

                # Invalid kind -> 400
                status, _ = client.call("POST", "/observations", {
                    "kind": "unknown", "worker": "gb-1",
                })
                self.assertEqual(status, 400)

                # GET /deliveries includes refs
                status, body = client.call("GET", "/deliveries?desk=signal")
                self.assertEqual(status, 200)
                self.assertEqual(len(body["deliveries"]), 1)
                self.assertEqual(body["deliveries"][0]["refs"], {"pr": 2250})
                # The read carries the row's ask whole (GR #2448)
                self.assertEqual(
                    body["deliveries"][0]["ask"],
                    "Take up the PR and answer on its card.")

                # Desk-scoped ack ignores rows belonging to another desk
                status, ack = client.call("POST", "/deliveries/ack", {"ids": [1, 2], "desk": "signal"})
                self.assertEqual(status, 200)
                self.assertEqual(ack["marked"], 1)
                self.assertIsNotNone(db.deliveries[0]["delivered_at"])
                self.assertIsNone(db.deliveries[1]["delivered_at"])

                # Unscoped ack preserves backwards compatibility
                status, ack2 = client.call("POST", "/deliveries/ack", {"ids": [2]})
                self.assertEqual(status, 200)
                self.assertEqual(ack2["marked"], 1)
                self.assertIsNotNone(db.deliveries[1]["delivered_at"])
            finally:
                httpd.shutdown()
                httpd.server_close()


if __name__ == "__main__":
    unittest.main()
