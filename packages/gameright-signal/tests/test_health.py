"""The health form (GR #1346): the endpoint's /health paid a
whole-journal chain walk per answer, so at live scale a healthy
answer arrived after its consumers' probe deadlines and cycles
refused a live endpoint. The cure's specimens:

- the frontier advances in bounded slices and a health answer
  never verifies more than its budget on its own call;
- the answer carries its staleness in numbers (the frontier's
  position, the moment it last advanced);
- a tampered row the frontier reaches latches the failure,
  named by seq; a tampered row behind the frontier is the
  audit's catch (``verify``), and the health answer's fields
  state exactly the ground it stands on;
- the route answers 200 with the health fields, and 503 when
  the store cannot answer its bounded probe;
- at specimen scale the converged health answer is prompt
  where the standing walk was the whole cost.

The suite in unittest form — CI's suites run unittest discovery
in a plain interpreter, the house's standing form.
"""

from __future__ import annotations

import json
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.envelope import make_event  # noqa: E402
from gameright.signal.journal import (  # noqa: E402
    GENESIS,
    HEALTH_ADVANCE_BUDGET,
    SqliteJournal,
    _chain,
)
from gameright.signal.journal_jsonl import JsonlJournal  # noqa: E402
from gameright.signal.publish import make_handler  # noqa: E402
from gameright.signal.tokens import TokenStore  # noqa: E402


def event(source_key: str, occurred_at: float):
    return make_event(
        "worker.started",
        occurred_at=occurred_at,
        observed_at=occurred_at,
        provenance="reported",
        source_key=source_key,
        source_record={},
        ingress="test",
        repo="ViraXVespa/GameRight",
        summary=f"event {source_key}",
    )


def bulk_fill(journal: SqliteJournal, count: int, base: float = 1000.0) -> None:
    """Rows in the append path's own shape, inserted in bulk —
    the standing scale-specimen build."""
    prev = GENESIS
    rows = []
    for i in range(count):
        ev = event(f"bulk:{i}", base + i)
        prev = _chain(prev, ev)
        rows.append((ev.event_id, ev.dedupe_key, ev.type, ev.occurred_at,
                     ev.observed_at, ev.provenance, ev.repo,
                     ev.canonical(), prev))
    journal._db.executemany(
        "INSERT INTO events (event_id, dedupe_key, type, occurred_at,"
        " observed_at, provenance, repo, envelope, chain)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", rows)
    journal._db.commit()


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


class UnansweringJournal:
    """A journal whose store does not answer its probe."""

    def health(self):
        raise RuntimeError("the store is wedged")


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


class HealthScaleTests(unittest.TestCase):
    """At specimen scale the converged health answer is prompt:
    its cost is the count and the handful of rows appended
    since the last answer, not the journal's size."""

    def test_converged_health_is_prompt_at_scale(self):
        tmpdir = tempfile.TemporaryDirectory()
        journal = SqliteJournal(Path(tmpdir.name) / "j.db")
        total = 24000
        bulk_fill(journal, total)
        started = time.perf_counter()
        health = journal.health()
        elapsed = time.perf_counter() - started
        self.assertTrue(health.chain_ok)
        self.assertEqual(health.events, total)
        self.assertEqual(health.chain_verified_through, 0)
        self.assertLess(
            elapsed, 2.0,
            f"a health answer took {elapsed:.2f}s at "
            f"{total} events — the walk is back on the path")
        while journal.advance_verification(8192):
            pass
        self.assertEqual(journal.health().chain_verified_through, total)
        journal.close()
        tmpdir.cleanup()


class StoreWatchTests(unittest.TestCase):
    """The serve's own watch over its store (GR #1535): while
    the store's recovery stands inside its bound the serve
    serves on; a store that declares its connection lost ends
    the serve, so the deployment's restart-on-failure
    supervision fires — a live process serving nothing is the
    hang the issue files."""

    def test_the_watch_stops_the_server_when_the_store_gives_up(self):
        from gameright.signal.publish import _store_watch

        class FatalJournal:
            def __init__(self):
                self.fatal = False

            def connection_fatal(self):
                return self.fatal

        class RecordingServer:
            def __init__(self):
                self.stopped = threading.Event()

            def shutdown(self):
                self.stopped.set()

        journal = FatalJournal()
        server = RecordingServer()
        stop = threading.Event()
        watch = threading.Thread(
            target=_store_watch, args=(journal, server, stop), daemon=True)
        watch.start()
        try:
            self.assertFalse(server.stopped.wait(0.3))
            journal.fatal = True
            self.assertTrue(server.stopped.wait(5))
        finally:
            stop.set()
            watch.join(timeout=5)


class PostgresHealthTests(unittest.TestCase):
    """The health form against the live backend, gated the
    standing way: no DSN, no proof — board CI carries none;
    the witness stands where a server is named."""

    DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"

    @classmethod
    def setUpClass(cls):
        import os
        import uuid

        dsn = os.environ.get(cls.DSN_ENV)
        if not dsn:
            raise unittest.SkipTest(
                f"{cls.DSN_ENV} is not set — no Postgres server stands "
                "for this proof (board CI carries none)")
        try:
            import psycopg
            from psycopg import conninfo
        except ImportError:
            raise unittest.SkipTest(
                "psycopg is not installed — the postgres extra is the cure")
        try:
            maint = psycopg.connect(dsn, connect_timeout=5, autocommit=True)
        except Exception as exc:
            raise unittest.SkipTest(
                f"the named Postgres server does not answer: {exc}")
        cls._scratch = f"gr_sig_test_{uuid.uuid4().hex[:12]}"
        create = psycopg.sql.SQL("CREATE DATABASE {}")
        maint.execute(create.format(psycopg.sql.Identifier(cls._scratch)))
        maint.close()
        cls._maint_dsn = dsn
        cls.dsn = conninfo.make_conninfo(dsn, dbname=cls._scratch)

    @classmethod
    def tearDownClass(cls):
        import psycopg

        maint = psycopg.connect(cls._maint_dsn, connect_timeout=5,
                                autocommit=True)
        maint.execute(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity"
            " WHERE datname = %s", (cls._scratch,))
        drop = psycopg.sql.SQL("DROP DATABASE IF EXISTS {}")
        maint.execute(drop.format(psycopg.sql.Identifier(cls._scratch)))
        maint.close()

    def _fresh(self):
        import psycopg

        from gameright.signal.journal_postgres import PostgresJournal

        conn = psycopg.connect(self.dsn, autocommit=True)
        # CASCADE, as in test_journal_postgres' reset (GR
        # #1304): the state view stands over the table once a
        # journal has opened, and the journal constructed
        # below re-states the schema whole.
        conn.execute("DROP TABLE IF EXISTS events CASCADE")
        conn.close()
        return PostgresJournal(self.dsn)

    def test_postgres_health_frontier(self):
        journal = self._fresh()
        for i in range(6):
            journal.append(event(f"p:{i}", 1000.0 + i))
        self.assertEqual(journal.advance_verification(2), 2)
        health = journal.health()
        self.assertTrue(health.chain_ok)
        self.assertEqual(health.events, 6)
        self.assertEqual(health.chain_verified_through, 2)
        self.assertEqual(journal.advance_verification(10), 4)
        self.assertEqual(journal.health().chain_verified_through, 6)
        journal.close()

    def test_postgres_health_latches_a_tamper(self):
        import psycopg

        journal = self._fresh()
        for i in range(4):
            journal.append(event(f"p:{i}", 1000.0 + i))
        journal.close()
        conn = psycopg.connect(self.dsn, autocommit=True)
        row = conn.execute(
            "SELECT envelope FROM events WHERE seq = 2").fetchone()
        envelope = json.loads(row[0])
        envelope["summary"] = "tampered"
        conn.execute("UPDATE events SET envelope = %s WHERE seq = 2",
                     (json.dumps(envelope, sort_keys=True),))
        conn.close()
        from gameright.signal.journal_postgres import PostgresJournal

        reopened = PostgresJournal(self.dsn)
        health = reopened.health()
        self.assertTrue(health.chain_ok)
        self.assertEqual(health.chain_verified_through, 0)
        verdict = reopened.verify()
        self.assertFalse(verdict.ok)
        self.assertEqual(verdict.first_bad_seq, 2)
        reopened.advance_verification(10)
        health = reopened.health()
        self.assertFalse(health.chain_ok)
        self.assertEqual(health.chain_first_bad_seq, 2)
        reopened.close()


if __name__ == "__main__":
    unittest.main()
