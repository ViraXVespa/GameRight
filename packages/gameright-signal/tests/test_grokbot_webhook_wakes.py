"""The serve's webhook wakes for Grok Bot personas: registration,
persona routing, the 2xx ack, retry, and the LISTEN wake."""
from __future__ import annotations

import json
from types import SimpleNamespace
import os
import stat
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory

import domainscratchkit
from gameright.signal.commands.grokbot import grok_bot_webhook_cmd
from gameright.signal.grokbotdriver import SIGNATURE_HEADER, verify_webhook_signature
from gameright.signal.grokbotdriver.wakedispatch import WebhookWakeDispatcher
from gameright.signal.grokbotdriver.webhooks import load_webhooks, webhooks_path

SCRATCH = "gameright_webhook_wakes_scratch"


class _Receiver(BaseHTTPRequestHandler):
    received: list = []
    status = 200
    lock = threading.Lock()

    def do_POST(self):  # noqa: N802
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        with self.lock:
            self.received.append({
                "path": self.path,
                "body": body,
                "signature": self.headers.get(SIGNATURE_HEADER, ""),
            })
            status = self.status
        self.send_response(status)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, *args):
        pass


def _ctx(**args):
    return SimpleNamespace(out=[], args=SimpleNamespace(**args))


class TestWebhookRegistration(unittest.TestCase):
    def test_register_writes_0600_and_keeps_other_personas(self):
        with TemporaryDirectory() as tmp:
            secret = Path(tmp) / "graphpaw.hmac.secret"
            secret.write_text("s3cret-one\n", encoding="utf-8")
            for persona, url in (("graphpaw", "https://example.invalid/a"),
                                 ("piper", "https://example.invalid/b")):
                status, _ = grok_bot_webhook_cmd(_ctx(
                    deployment=tmp, persona=persona, webhook_url=url,
                    secret_file=str(secret)))
                self.assertEqual(status, "PASS")
            path = webhooks_path(tmp)
            mode = stat.S_IMODE(os.stat(path).st_mode)
            self.assertEqual(mode, 0o600)
            targets = load_webhooks(path)
            self.assertEqual(sorted(targets), ["graphpaw", "piper"])
            self.assertEqual(targets["graphpaw"]["secret"], "s3cret-one")

    def test_register_refuses_a_desk_name_and_a_bad_url(self):
        with TemporaryDirectory() as tmp:
            secret = Path(tmp) / "s"
            secret.write_text("x", encoding="utf-8")
            status, _ = grok_bot_webhook_cmd(_ctx(
                deployment=tmp, persona="GraphPaw",
                webhook_url="https://example.invalid/a",
                secret_file=str(secret)))
            self.assertEqual(status, "FAIL")
            status, _ = grok_bot_webhook_cmd(_ctx(
                deployment=tmp, persona="graphpaw", webhook_url="notaurl",
                secret_file=str(secret)))
            self.assertEqual(status, "FAIL")
            self.assertFalse(webhooks_path(tmp).exists())


class TestServeWebhookWakes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        base = domainscratchkit.base_dsn()
        psycopg = domainscratchkit._psycopg()
        with psycopg.connect(base, autocommit=True) as conn:
            conn.execute(f"DROP DATABASE IF EXISTS {SCRATCH}")
            conn.execute(f"CREATE DATABASE {SCRATCH}")
        cls.dsn = domainscratchkit.scratch_dsn(base, SCRATCH)
        from gameright.signal.domainschema.apply import apply_schema

        with psycopg.connect(cls.dsn) as conn:
            apply_schema(conn)
            conn.execute(
                "UPDATE surfaces SET enrolled_at = now(),"
                " verifier_hash = %s WHERE credential = 'github-device'",
                ("0" * 64,))
            conn.commit()

    def setUp(self):
        import psycopg

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DELETE FROM deliveries")
        self.db.commit()
        _Receiver.received = []
        _Receiver.status = 200
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), _Receiver)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        self.tmp = TemporaryDirectory()
        self.webhooks = webhooks_path(self.tmp.name)

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.db.close()
        self.tmp.cleanup()

    def _register(self, **personas):
        self.webhooks.write_text(json.dumps({"personas": {
            key: {"webhook_url": f"{self.url}/{key}", "secret": f"sec-{key}"}
            for key in personas or ("graphpaw", "piper")
        }}), encoding="utf-8")
        if not personas:
            return
        self.webhooks.write_text(json.dumps({"personas": {
            key: {"webhook_url": f"{self.url}/{key}", "secret": f"sec-{key}"}
            for key in personas
        }}), encoding="utf-8")

    def _deliver(self, addressee):
        from gameright.signal.domainwrite.deliveries import write_delivery

        row = write_delivery(self.db, "wake", f"for {addressee}", {},
                             sender="muse", addressee=addressee)
        self.db.commit()
        return int(row[0])

    def _delivered(self, row_id):
        row = self.db.execute(
            "SELECT delivered_at FROM deliveries WHERE id = %s",
            (row_id,)).fetchone()
        self.db.commit()
        return row[0] is not None

    def test_pending_rows_go_to_their_own_persona_signed(self):
        self._register()
        graph = self._deliver("graphpaw")
        piper = self._deliver("piper")
        other = self._deliver("muse")
        dispatcher = WebhookWakeDispatcher(self.dsn, self.webhooks)
        result = dispatcher.dispatch_pending(self.db)
        self.assertEqual(sorted(result["acked"]), sorted([graph, piper]))
        paths = sorted(item["path"] for item in _Receiver.received)
        self.assertEqual(paths, ["/graphpaw", "/piper"])
        for item in _Receiver.received:
            persona = item["path"].strip("/")
            self.assertTrue(verify_webhook_signature(
                item["body"], f"sec-{persona}", item["signature"]))
            payload = json.loads(item["body"])
            self.assertEqual(payload["delivery"]["addressee"], persona)
        self.assertTrue(self._delivered(graph))
        self.assertTrue(self._delivered(piper))
        self.assertFalse(self._delivered(other))

    def test_failed_post_leaves_the_row_pending_for_retry(self):
        self._register(graphpaw=True)
        row = self._deliver("graphpaw")
        _Receiver.status = 503
        now = [0.0]
        dispatcher = WebhookWakeDispatcher(
            self.dsn, self.webhooks, clock=lambda: now[0])
        result = dispatcher.dispatch_pending(self.db)
        self.assertEqual(result["acked"], [])
        self.assertEqual(len(result["failed"]), 1)
        self.assertFalse(self._delivered(row))
        _Receiver.status = 200
        now[0] += 5.0
        result = dispatcher.dispatch_pending(self.db)
        self.assertEqual(result["acked"], [row])
        self.assertTrue(self._delivered(row))

    def _wait_for(self, predicate, seconds=15.0):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            if predicate():
                return True
            time.sleep(0.1)
        return False

    def test_listen_wakes_on_a_written_delivery_and_retries(self):
        self._register(graphpaw=True)
        dispatcher = WebhookWakeDispatcher(
            self.dsn, self.webhooks, backoff=(0.5,))
        dispatcher.start()
        try:
            row = self._deliver("graphpaw")
            self.assertTrue(self._wait_for(lambda: self._delivered(row)))
            self.assertEqual([i["path"] for i in _Receiver.received],
                             ["/graphpaw"])
            _Receiver.status = 500
            retry = self._deliver("graphpaw")
            self.assertTrue(self._wait_for(
                lambda: any(i["path"] == "/graphpaw"
                            for i in _Receiver.received[1:])))
            self.assertFalse(self._delivered(retry))
            _Receiver.status = 200
            self.assertTrue(self._wait_for(lambda: self._delivered(retry)))
        finally:
            dispatcher.stop.set()
