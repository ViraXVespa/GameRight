from __future__ import annotations
from healthkit import *  # noqa: F401,F403
import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
from gameright.signal.journal import (  # noqa: E402
    GENESIS,
    HEALTH_ADVANCE_BUDGET,
    SqliteJournal,
    _chain,
)
from gameright.signal.journal_jsonl import JsonlJournal  # noqa: E402
from gameright.signal.publish import make_handler  # noqa: E402
from gameright.signal.tokens import TokenStore  # noqa: E402
from healthkit import UnansweringJournal, bulk_fill, event


class FrontierTests(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmpdir.name)

    def tearDown(self):
        self._tmpdir.cleanup()

    def test_advance_is_bounded_and_health_converges(self):
        journal = SqliteJournal(self.tmp_path / "j.db")
        for i in range(10):
            journal.append(event(f"a:{i}", 1000.0 + i))
        # Health reports the census and the frontier as it
        # stands. It does not walk the chain (GR #1658).
        health = journal.health()
        self.assertTrue(health.chain_ok)
        self.assertEqual(health.events, 10)
        self.assertEqual(health.chain_verified_through, 0)
        moved = journal.advance_verification(4)
        self.assertEqual(moved, 4)
        self.assertEqual(journal.health().chain_verified_through, 4)
        self.assertEqual(journal.advance_verification(100), 6)
        health = journal.health()
        self.assertEqual(health.chain_verified_through, 10)
        self.assertGreater(health.chain_verified_at, 0)
        journal.close()

    def test_health_advance_never_exceeds_its_budget(self):
        journal = SqliteJournal(self.tmp_path / "j.db")
        total = HEALTH_ADVANCE_BUDGET + 500
        bulk_fill(journal, total)
        health = journal.health()
        self.assertTrue(health.chain_ok)
        self.assertEqual(health.events, total)
        # The answer itself verifies nothing.
        self.assertEqual(health.chain_verified_through, 0)
        moved = journal.advance_verification(HEALTH_ADVANCE_BUDGET)
        self.assertLessEqual(moved, HEALTH_ADVANCE_BUDGET)
        self.assertEqual(
            journal.health().chain_verified_through, HEALTH_ADVANCE_BUDGET)
        journal.advance_verification(total)
        health = journal.health()
        self.assertEqual(health.chain_verified_through, total)
        journal.close()

    def test_tamper_ahead_of_the_frontier_latches_by_seq(self):
        path = self.tmp_path / "j.db"
        journal = SqliteJournal(path)
        for i in range(6):
            journal.append(event(f"t:{i}", 1000.0 + i))
        row = journal._db.execute(
            "SELECT envelope FROM events WHERE seq = 3").fetchone()
        envelope = json.loads(row[0])
        envelope["summary"] = "tampered"
        journal._db.execute(
            "UPDATE events SET envelope = ? WHERE seq = 3",
            (json.dumps(envelope, sort_keys=True),))
        journal._db.commit()
        journal.close()
        fresh = SqliteJournal(path)
        # Health has not walked, so it has not reached the
        # tamper. The audit and the frontier do.
        health = fresh.health()
        self.assertTrue(health.chain_ok)
        self.assertEqual(health.chain_verified_through, 0)
        self.assertEqual(health.events, 6)
        verdict = fresh.verify()
        self.assertFalse(verdict.ok)
        self.assertEqual(verdict.first_bad_seq, 3)
        fresh.advance_verification(10)
        health = fresh.health()
        self.assertFalse(health.chain_ok)
        self.assertEqual(health.chain_first_bad_seq, 3)
        self.assertEqual(health.chain_verified_through, 2)
        self.assertFalse(fresh.health().chain_ok)
        fresh.close()

    def test_tamper_behind_the_frontier_is_the_audits_catch(self):
        journal = SqliteJournal(self.tmp_path / "j.db")
        for i in range(6):
            journal.append(event(f"t:{i}", 1000.0 + i))
        self.assertEqual(journal.advance_verification(100), 6)
        self.assertEqual(journal.health().chain_verified_through, 6)
        self.assertTrue(journal.health().chain_ok)  # frontier at head
        row = journal._db.execute(
            "SELECT envelope FROM events WHERE seq = 2").fetchone()
        envelope = json.loads(row[0])
        envelope["summary"] = "tampered"
        journal._db.execute(
            "UPDATE events SET envelope = ? WHERE seq = 2",
            (json.dumps(envelope, sort_keys=True),))
        journal._db.commit()
        # Health stands on the ground its fields state — the
        # frontier already passed seq 2 — and the audit, one
        # explicit call away, catches the edit whole.
        self.assertTrue(journal.health().chain_ok)
        verdict = journal.verify()
        self.assertFalse(verdict.ok)
        self.assertEqual(verdict.first_bad_seq, 2)
        journal.close()

    def test_jsonl_health_and_latch(self):
        path = self.tmp_path / "j.jsonl"
        journal = JsonlJournal(path)
        for i in range(5):
            journal.append(event(f"j:{i}", 1000.0 + i))
        health = journal.health()
        self.assertTrue(health.chain_ok)
        self.assertEqual(health.events, 5)
        self.assertEqual(health.chain_verified_through, 5)
        journal.close()
        lines = path.read_text(encoding="utf-8").splitlines()
        row = json.loads(lines[1])
        row["event"]["summary"] = "tampered"
        lines[1] = json.dumps(row, sort_keys=True)
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        fresh = JsonlJournal(path)
        health = fresh.health()
        self.assertFalse(health.chain_ok)
        self.assertEqual(health.chain_first_bad_seq, 2)
        fresh.close()


class HealthRouteTests(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmpdir.name)
        self.journal = SqliteJournal(self.tmp_path / "journal.db")
        tokens = TokenStore(self.tmp_path / "tokens.json")
        self.server = ThreadingHTTPServer(
            ("127.0.0.1", 0), make_handler(self.journal, tokens, "hook-secret")
        )
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def tearDown(self):
        self.server.shutdown()
        self.journal.close()
        self._tmpdir.cleanup()

    def get_health(self):
        with urllib.request.urlopen(
                f"http://127.0.0.1:{self.port}/health", timeout=10) as response:
            return response.status, json.loads(response.read())

    def test_health_route_shape(self):
        for i in range(3):
            self.journal.append(event(f"r:{i}", 1000.0 + i))
        status, body = self.get_health()
        self.assertEqual(status, 200)
        self.assertEqual(body["events"], 3)
        self.assertIs(body["chain_ok"], True)
        # The route does not walk. The frontier stays where
        # the pump, which this handler does not start, left it.
        self.assertEqual(body["chain_verified_through"], 0)
        self.assertEqual(body["chain_verified_at"], 0)
        self.assertIsNone(body["chain_first_bad_seq"])
        # The store's own standing rides along (GR #1535): a
        # store that supervises its connection states it here;
        # the local stores stand ok.
        self.assertEqual(body["store"], "ok")
        self.assertEqual(body["store_detail"], "")

    def test_health_route_first_answer_is_bounded_at_scale(self):
        total = HEALTH_ADVANCE_BUDGET + 500
        bulk_fill(self.journal, total)
        status, body = self.get_health()
        self.assertEqual(status, 200)
        self.assertIs(body["chain_ok"], True)
        self.assertEqual(body["events"], total)
        self.assertEqual(body["chain_verified_through"], 0)


class HealthRefusalTests(unittest.TestCase):
    def test_health_route_refuses_when_the_store_does_not_answer(self):
        tmpdir = tempfile.TemporaryDirectory()
        tokens = TokenStore(Path(tmpdir.name) / "tokens.json")
        server = ThreadingHTTPServer(
            ("127.0.0.1", 0),
            make_handler(UnansweringJournal(), tokens, "hook-secret"),
        )
        port = server.server_address[1]
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with self.assertRaises(urllib.error.HTTPError) as caught:
                urllib.request.urlopen(
                    f"http://127.0.0.1:{port}/health", timeout=10)
            self.assertEqual(caught.exception.code, 503)
            body = json.loads(caught.exception.read())
            self.assertIs(body["chain_ok"], False)
        finally:
            server.shutdown()
            tmpdir.cleanup()
