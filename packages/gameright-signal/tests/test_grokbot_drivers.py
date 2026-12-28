"""Unit tests for GrokBotIngestion, GrokBotRealization, and adapter registration."""
from __future__ import annotations

import datetime
import io
import json
import unittest
import urllib.error
from pathlib import Path
from tempfile import TemporaryDirectory

from gameright.signal.grokbotdriver import (
    OBSERVATION_KINDS,
    SIGNATURE_HEADER,
    SURFACE,
    GrokBotIngestion,
    GrokBotRealization,
    deliver_pending,
    normalize_observation,
    sign_webhook_payload,
    verify_webhook_signature,
)
from gameright.signal.surfaceadapter import adapter_for


class _FakeResp:
    def __init__(self, status: int, body: str = "ok"):
        self.status = status
        self._body = body.encode("utf-8")

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class _FakeCursor:
    def __init__(self, rows=None, rowcount: int = 1):
        self._rows = list(rows or [])
        self.rowcount = rowcount

    def fetchall(self):
        return list(self._rows)


class _FakeDeliveryDB:
    def __init__(self, rows):
        self.rows = list(rows)
        self.acked_ids: list[tuple[int, str]] = []
        self.commits = 0

    def execute(self, sql: str, params=()):
        if sql.lstrip().startswith("SELECT"):
            if "addressee = %s" in sql:
                # The address-keyed read (GR #2271, slice 3):
                # rows standing in the named persona's name.
                key = params[0]
                matching = [r for r in self.rows if r[7] == key]
                return _FakeCursor(rows=matching)
            desk = params[0]
            matching = [r for r in self.rows if r[1] == desk]
            return _FakeCursor(rows=matching)
        if sql.lstrip().startswith("UPDATE deliveries"):
            row_id, desk = int(params[0]), str(params[1])
            self.acked_ids.append((row_id, desk))
            return _FakeCursor(rowcount=1)
        raise AssertionError(f"unexpected SQL: {sql}")

    def commit(self):
        self.commits += 1


class TestGrokBotIngestion(unittest.TestCase):
    def test_normalize_all_four_kinds(self):
        for kind in OBSERVATION_KINDS:
            ev = normalize_observation(
                {
                    "kind": kind,
                    "worker": "grok-refactorer-1",
                    "desk": "signal",
                    "summary": f"did {kind}",
                    "ts": 1700000000.0,
                    "issue_ref": "ViraXVespa/GameRight#2250",
                },
                now=1700000001.0,
            )
            self.assertEqual(ev.type, f"worker.{kind}")
            self.assertEqual(ev.worker, "grok-refactorer-1")
            self.assertEqual(ev.sub_contact, "signal")
            self.assertEqual(ev.refs["issue_ref"], "ViraXVespa/GameRight#2250")
            self.assertEqual(ev.refs["surface"], SURFACE)
            self.assertTrue(ev.source_key.startswith("grok-bot:signal:"))

    def test_normalize_deterministic_source_key_and_validation(self):
        raw = {"kind": "activity", "worker": "w1", "desk": "d1", "ts": 100.0}
        ev1 = normalize_observation(raw, now=101.0)
        ev2 = normalize_observation(raw, now=102.0)
        self.assertEqual(ev1.source_key, ev2.source_key)

        with self.assertRaises(ValueError):
            normalize_observation({"kind": "bogus", "worker": "w1"})
        with self.assertRaises(ValueError):
            normalize_observation({"kind": "started", "worker": ""})

    def test_cursor_advancement_and_adapter_registration(self):
        with TemporaryDirectory() as tmp:
            feed = Path(tmp) / "obs.jsonl"
            line1 = json.dumps({"kind": "started", "worker": "w1", "desk": "d1", "seq": 1})
            feed.write_text(line1 + "\n", encoding="utf-8")

            adapter = adapter_for("grok-bot", root=feed, desk="d1")
            self.assertIsInstance(adapter.ingestion, GrokBotIngestion)
            self.assertIsInstance(adapter.realization, GrokBotRealization)

            first = adapter.poll(1000.0)
            self.assertEqual(len(first), 1)
            self.assertEqual(first[0].type, "worker.started")
            self.assertEqual(adapter.poll(1001.0), [])

            line2 = json.dumps({"kind": "finished", "worker": "w1", "desk": "d1", "seq": 2})
            with feed.open("a", encoding="utf-8") as fh:
                fh.write(line2 + "\n")
            second = adapter.poll(1002.0)
            self.assertEqual(len(second), 1)
            self.assertEqual(second[0].type, "worker.finished")


class TestGrokBotRealization(unittest.TestCase):
    def test_make_surface_and_desk_filter(self):
        drv = GrokBotRealization(desk="signal")
        notice = drv.make_surface({
            "id": 7,
            "desk": "signal",
            "kind": "wake",
            "summary": "PR ready",
            "refs": {"pr": 2250},
        })
        self.assertIsNotNone(notice)
        assert notice is not None
        self.assertEqual(notice.surface, SURFACE)
        self.assertEqual(notice.target, "signal")
        self.assertEqual(notice.refs["pr"], 2250)
        self.assertEqual(notice.refs["delivery_id"], 7)

        other = drv.make_surface({"id": 8, "desk": "other", "kind": "wake", "summary": "x"})
        self.assertIsNone(other)

    def test_stripe_style_hmac_sign_and_verify(self):
        body = b'{"desk":"signal","id":1}'
        secret = "test-secret-key"
        header, ts = sign_webhook_payload(body, secret, timestamp=1700000000)
        self.assertTrue(header.startswith("t=1700000000,v1="))
        self.assertTrue(verify_webhook_signature(body, secret, header, now=1700000010))
        self.assertFalse(verify_webhook_signature(body + b" ", secret, header, now=1700000010))
        self.assertFalse(verify_webhook_signature(body, "wrong", header, now=1700000010))
        self.assertFalse(verify_webhook_signature(body, secret, header, now=1700001000, tolerance=60))

    def test_deliver_pending_acks_only_after_2xx(self):
        ts = datetime.datetime(2026, 12, 27, 12, 0, tzinfo=datetime.timezone.utc)
        rows = [
            (10, "signal", "wake", "ok row",
             "Answer on the card naming this delivery.",
             {"issue": 2250}, ts, "graphpaw"),
            (11, "signal", "wake", "fail row", None,
             {"issue": 2251}, ts, None),
        ]
        db = _FakeDeliveryDB(rows)
        seen_headers: list[str] = []
        seen_asks: dict[int, object] = {}
        seen_addressees: dict[int, object] = {}

        def fake_opener(req, timeout=10.0):
            headers_ci = {k.lower(): v for k, v in req.header_items()}
            sig = headers_ci.get(SIGNATURE_HEADER.lower(), "")
            self.assertTrue(verify_webhook_signature(req.data, "sec", sig, tolerance=0))
            seen_headers.append(sig)
            payload = json.loads(req.data.decode("utf-8"))
            # The posted delivery carries the row's ask
            # whole (GR #2448); the notice form carries None.
            seen_asks[payload["delivery"]["id"]] = (
                payload["delivery"]["ask"])
            # And its addressee (GR #2271, slice 2): the
            # addressed persona's own name, or None on an
            # address-less row, the crossing's form.
            seen_addressees[payload["delivery"]["id"]] = (
                payload["delivery"]["addressee"])
            if payload["delivery"]["id"] == 10:
                return _FakeResp(202, '{"ok":true}')
            raise urllib.error.HTTPError(
                req.full_url, 502, "Bad Gateway", {}, io.BytesIO(b"upstream down")
            )

        res = deliver_pending(
            db, "signal", "https://example.invalid/hook", "sec", opener=fake_opener
        )
        self.assertEqual(res["attempted"], 2)
        self.assertEqual(res["acked"], [10])
        self.assertEqual(len(res["failed"]), 1)
        self.assertEqual(res["failed"][0]["id"], 11)
        self.assertEqual(res["failed"][0]["status"], 502)
        self.assertEqual(db.acked_ids, [(10, "signal")])
        self.assertEqual(len(seen_headers), 2)
        self.assertEqual(
            seen_asks[10], "Answer on the card naming this delivery.")
        self.assertIsNone(seen_asks[11])
        self.assertEqual(seen_addressees[10], "graphpaw")
        self.assertIsNone(seen_addressees[11])

    def test_deliver_pending_keyed_by_the_personas_address(self):
        # GR #2271, slice 3: the egress's read keyed by the
        # persona's address beside its desk's — the rows
        # standing in the persona's name are posted and
        # acked, and nothing standing in another name is.
        ts = datetime.datetime(2026, 12, 28, 12, 0, tzinfo=datetime.timezone.utc)
        rows = [
            (20, "Refactorer", "desk.notice", "For GraphPaw.",
             None, {"reply_to": 9}, ts, "graphpaw"),
            (21, "Refactorer", "desk.notice", "For Piper.",
             None, {}, ts, "piper"),
            (22, "Refactorer", "desk.notice", "The desk form.",
             None, {}, ts, None),
        ]
        db = _FakeDeliveryDB(rows)
        posted: list[int] = []

        def fake_opener(req, timeout=10.0):
            payload = json.loads(req.data.decode("utf-8"))
            posted.append(payload["delivery"]["id"])
            return _FakeResp(202, '{"ok":true}')

        res = deliver_pending(
            db, "Refactorer", "https://example.invalid/hook", "sec",
            opener=fake_opener, addressee="graphpaw")
        self.assertEqual(res["attempted"], 1)
        self.assertEqual(res["acked"], [20])
        self.assertEqual(res["failed"], [])
        self.assertEqual(posted, [20])
        self.assertEqual(db.acked_ids, [(20, "Refactorer")])
        # The desk-keyed read stands as it did: every row at
        # the desk, in its own name or none.
        res = deliver_pending(
            db, "Refactorer", "https://example.invalid/hook", "sec",
            opener=fake_opener)
        self.assertEqual(res["attempted"], 3)


if __name__ == "__main__":
    unittest.main()
