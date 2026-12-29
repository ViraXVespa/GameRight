"""The serve's webhook wake retries: Retry-After, permanent
refusals, and each persona's independent backoff."""
from __future__ import annotations

import io
import json
import unittest
import urllib.error
from email.utils import formatdate

from gameright.signal.grokbotdriver.wakedispatch import WebhookWakeDispatcher
from gameright.signal.grokbotdriver.wakeretry import parse_retry_after

import test_grokbot_webhook_wakes as wakes


class _OK:
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return b""


class TestWebhookWakeRetries(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        wakes.TestServeWebhookWakes.setUpClass()

    def setUp(self):
        self.f = wakes.TestServeWebhookWakes()
        self.f.setUp()
        self.addCleanup(self.f.tearDown)
        self.db = self.f.db
        self._clear_triggers()
        self.addCleanup(self._clear_triggers)
        self.now = 100.0
        self.answers = {}
        self.sent = []
        self.f._register()
        self.d = self._dispatcher()

    def _clear_triggers(self):
        self.db.rollback()
        where = "SELECT id FROM triggers WHERE name LIKE 'grok-bot-webhook:%'"
        self.db.execute(f"DELETE FROM trigger_fires WHERE trigger_id IN ({where})")
        self.db.execute("DELETE FROM triggers WHERE name LIKE 'grok-bot-webhook:%'")
        self.db.commit()

    def _open(self, req, timeout=10.0):
        persona = req.full_url.rsplit("/", 1)[-1]
        self.sent.append(persona)
        answer = self.answers.get(persona, (200, None))
        status, retry_after = answer
        if status == 200:
            return _OK()
        headers = {} if retry_after is None else {"Retry-After": retry_after}
        raise urllib.error.HTTPError(
            req.full_url, status, "refused", headers, io.BytesIO(b""))

    def _dispatcher(self):
        return WebhookWakeDispatcher(
            self.f.dsn, self.f.webhooks, opener=self._open,
            clock=lambda: self.now)

    def _take(self):
        sent, self.sent = self.sent, []
        return sent

    def _change(self, persona, **fields):
        data = json.loads(self.f.webhooks.read_text(encoding="utf-8"))
        data["personas"][persona].update(fields)
        self.f.webhooks.write_text(json.dumps(data), encoding="utf-8")

    def _triggers(self):
        rows = self.db.execute(
            "SELECT t.name, f.error, t.last_success_at"
            " FROM triggers t"
            " JOIN trigger_fires f ON f.trigger_id = t.id"
            " ORDER BY f.id").fetchall()
        self.db.commit()
        return rows

    def test_429_and_503_wait_for_retry_after(self):
        graph = self.f._deliver("graphpaw")
        second = self.f._deliver("graphpaw")
        self.answers["graphpaw"] = (429, "42")
        result = self.d.dispatch_pending(self.db)
        self.assertEqual(result["failed"][0]["status"], 429)
        self.assertEqual(result["failed"][0]["retry_after"], "42")
        self.assertEqual(self._take(), ["graphpaw"])
        self.assertEqual(self.d._wait(), 42.0)

        self.now += 41
        self.d._pass(self.db, "delivery written")
        self.assertEqual(self._take(), [])
        self.assertFalse(self.f._delivered(graph))

        self.now += 1
        self.answers["graphpaw"] = (503, None)
        self.d._pass(self.db, "retry")
        self.assertEqual(self._take(), ["graphpaw"])
        self.assertEqual(self.d._wait(), 15.0)  # normal second backoff

        self.now += 15
        self.answers["graphpaw"] = (503, "99999")
        self.d._pass(self.db, "retry")
        self.assertEqual(self.d._wait(), 3600.0)

        self.now += 3600
        self.answers["graphpaw"] = (200, None)
        self.d._pass(self.db, "retry")
        self.assertTrue(self.f._delivered(graph))
        self.assertTrue(self.f._delivered(second))
        self.assertIsNone(self.d._wait())

    def test_retry_after_reads_seconds_and_http_dates(self):
        self.assertEqual(parse_retry_after("30", now=1000), 30.0)
        self.assertEqual(
            parse_retry_after(formatdate(1120, usegmt=True), now=1000), 120.0)
        self.assertEqual(
            parse_retry_after(formatdate(900, usegmt=True), now=1000), 0.0)
        self.assertEqual(
            parse_retry_after(formatdate(99999, usegmt=True), now=1000), 3600.0)
        for value in (None, "", "later", "-1", "nan"):
            self.assertIsNone(parse_retry_after(value, now=1000))

    def test_permanent_refusal_stops_and_is_recorded_until_reregistered(self):
        graph = self.f._deliver("graphpaw")
        for count, status in enumerate((401, 403, 404, 410), start=1):
            self.answers["graphpaw"] = (status, None)
            self.d._pass(self.db, "delivery written")
            self.assertEqual(self._take(), ["graphpaw"])
            self.assertIsNone(self.d._wait())
            self.now += 10000
            self.d._pass(self.db, "delivery written")
            self.d._pass(self.db, "listen stood")
            self.assertEqual(self._take(), [])
            self.assertFalse(self.f._delivered(graph))
            rows = self._triggers()
            self.assertEqual(len(rows), count)
            self.assertEqual(rows[-1][0], "grok-bot-webhook:graphpaw")
            self.assertIn(f"HTTP {status}", rows[-1][1])
            self.assertNotIn("sec-graphpaw", rows[-1][1])
            self.assertNotIn(self.f.url, rows[-1][1])
            # Another persona's registration does not resume this one.
            self._change("piper", secret=f"piper-{count}")
            self.d._pass(self.db, "delivery written")
            self.assertEqual(self._take(), [])
            if status == 403:
                self._change("graphpaw",
                             webhook_url=f"{self.f.url}/fixed/graphpaw")
            elif status != 410:
                self._change("graphpaw", secret=f"graphpaw-{count}")

        # A restart tries the stopped persona again.
        self.d = self._dispatcher()
        self.answers["graphpaw"] = (401, None)
        self.d._pass(self.db, "listen stood")
        self.assertEqual(self._take(), ["graphpaw"])
        self.answers["graphpaw"] = (200, None)
        self._change("graphpaw", secret="graphpaw-fixed")
        self.d._pass(self.db, "delivery written")
        self.assertEqual(self._take(), ["graphpaw"])
        self.assertTrue(self.f._delivered(graph))
        self.assertIsNotNone(self._triggers()[-1][2])
        self.assertIsNone(self.d._wait())

    def test_personas_back_off_independently(self):
        graph = self.f._deliver("graphpaw")
        piper = self.f._deliver("piper")
        self.answers = {"graphpaw": (500, None), "piper": (429, "2")}
        self.d._pass(self.db, "delivery written")
        self.assertEqual(sorted(self._take()), ["graphpaw", "piper"])
        self.assertEqual(self.d._wait(), 2.0)

        self.now += 2
        self.d._pass(self.db, "retry")
        self.assertEqual(self._take(), ["piper"])
        self.assertEqual(self.d._wait(), 2.0)

        self.now += 2
        self.answers["piper"] = (200, None)
        self.d._pass(self.db, "retry")
        self.assertEqual(self._take(), ["piper"])
        self.assertTrue(self.f._delivered(piper))
        self.assertEqual(self.d._wait(), 1.0)

        # A new delivery reaches its own persona while another waits.
        new_piper = self.f._deliver("piper")
        self.d._pass(self.db, "delivery written")
        self.assertEqual(self._take(), ["piper"])
        self.assertTrue(self.f._delivered(new_piper))
        self.assertFalse(self.f._delivered(graph))

        self.now += 1
        self.d._pass(self.db, "retry")
        self.assertEqual(self._take(), ["graphpaw"])
        self.assertEqual(self.d._wait(), 15.0)

        # A retry timer sends only the persona that is due.
        self.f_pending = self.f._deliver("piper")
        self.now += 15
        self.answers["graphpaw"] = (200, None)
        self.d._pass(self.db, "retry")
        self.assertEqual(self._take(), ["graphpaw"])
        self.assertTrue(self.f._delivered(graph))
        self.assertFalse(self.f._delivered(self.f_pending))
        self.assertIsNone(self.d._wait())
