from __future__ import annotations
from journalpostgreskit import *  # noqa: F401,F403
import json
import tempfile
import threading
import time
import unittest
from pathlib import Path
from gameright.signal import journal_postgres  # noqa: E402
from gameright.signal.journal import SqliteJournal, journal_backend_for, open_journal  # noqa: E402
from gameright.signal.journal_postgres import JournalConnectionLost, JournalOpenLockTimeout, PostgresJournal  # noqa: E402
from gameright.signal.setup import mask_dsn, run_setup  # noqa: E402
from journalpostgreskit import FakePsycopg, FakeServer, event


class JournalDenominationTests(unittest.TestCase):
    """The denomination verdict and the DSN mask — no server:
    both DSN forms name Postgres, paths name their stores, and
    no form of the mask passes a password through. (The conninfo
    verdict is the cure for the misroute the server class's
    dispatch specimen caught: a keyword conninfo used to fall
    through to the JSONL store.)"""

    def test_backend_verdicts(self):
        cases = {
            "postgres://u@h:5432/db": "postgres",
            "postgresql://u@h/db": "postgres",
            "host=h dbname=d user=u": "postgres",
            "dbname=d password=x": "postgres",
            "journal.db": "sqlite",
            "journal.sqlite3": "sqlite",
            "journal.jsonl": "jsonl",
            "some/dir/journal": "jsonl",
        }
        for ref, want in cases.items():
            assert journal_backend_for(ref) == want, ref

    def test_mask_dsn_conninfo_form(self):
        masked = mask_dsn("host=db.local port=5432 dbname=journal password=s3cret")
        assert "s3cret" not in masked
        assert "db.local" in masked and "journal" in masked
        quoted = mask_dsn("dbname=journal password='a b c'")
        assert "a b c" not in quoted and "journal" in quoted


class SetupDenominationTests(unittest.TestCase):
    """The backend denomination at setup — no server needed: the
    refusals are the denomination working."""

    def test_mask_dsn_hides_the_password(self):
        masked = mask_dsn("postgres://agent:secret@dbhost:5432/journal?sslmode=require")
        assert "secret" not in masked and "sslmode" not in masked
        assert masked == "postgres://agent@dbhost:5432/journal"

    def test_setup_default_is_sqlite_and_stands(self):
        with tempfile.TemporaryDirectory() as tmp:
            found = run_setup(tmp, ["ViraXVespa/GameRight"], ["orchestrator"])
            assert found.status == "PASS"
            assert found.fields["journal_backend"] == "sqlite"
            config = json.loads((Path(tmp) / "deployment.json").read_text(encoding="utf-8"))
            assert config["journal"] == str(Path(tmp) / "journal.db")

    def test_setup_refuses_bad_denominations_before_writing(self):
        cases = [
            {"journal_backend": "postgres", "journal_dsn": ""},  # no DSN named
            {"journal_backend": "mysql", "journal_dsn": "x"},  # no such backend
        ]
        for kwargs in cases:
            with self.subTest(**kwargs), tempfile.TemporaryDirectory() as tmp:
                found = run_setup(tmp, [], [], **kwargs)
                assert found.status == "FAIL"
                assert not (Path(tmp) / "deployment.json").exists()

    def test_setup_refuses_an_unreachable_postgres_before_writing(self):
        with tempfile.TemporaryDirectory() as tmp:
            found = run_setup(
                tmp, [], [],
                journal_backend="postgres",
                journal_dsn="postgres://postgres@127.0.0.1:1/postgres?connect_timeout=2",
            )
            assert found.status == "FAIL"
            assert found.fields["reason"] == "postgres journal did not open"
            assert not (Path(tmp) / "deployment.json").exists()
            assert "127.0.0.1" in "\n".join(found.lines)


class ConnectionRecoveryTests(unittest.TestCase):
    """The connection supervision (GR #1535), over the fake
    driver: an operation that meets a lost connection recovers
    inside the bound when the server returns; the bound
    exhausted, the store latches lost and refuses with the
    reason named; and the health answer names the recovering
    state while a recovery stands in flight."""

    def setUp(self):
        self.server = FakeServer()
        self._real_driver = journal_postgres._driver
        journal_postgres._driver = lambda: FakePsycopg(self.server)
        self._real_shape = (
            journal_postgres.RECOVERY_BOUND_SECONDS,
            journal_postgres.RECOVERY_BACKOFF_START,
            journal_postgres.RECOVERY_BACKOFF_CAP,
        )
        # The recovery's clock at specimen scale: the bound and
        # the backoff shrink so a test lives in fractions of a
        # second; the shape — retries on a backoff inside a
        # stated bound — is the standing form's own.
        journal_postgres.RECOVERY_BOUND_SECONDS = 5.0
        journal_postgres.RECOVERY_BACKOFF_START = 0.01
        journal_postgres.RECOVERY_BACKOFF_CAP = 0.05

    def tearDown(self):
        journal_postgres._driver = self._real_driver
        (journal_postgres.RECOVERY_BOUND_SECONDS,
         journal_postgres.RECOVERY_BACKOFF_START,
         journal_postgres.RECOVERY_BACKOFF_CAP) = self._real_shape

    def test_an_operation_recovers_when_the_server_returns(self):
        journal = PostgresJournal("postgres://fake/journal")
        journal.append(event(1))
        assert journal.count() == 1
        # The sever: the server drops, and returns while the
        # recovery the next operation opens stands inside its
        # bound.
        self.server.up = False
        timer = threading.Timer(0.3, setattr, args=(self.server, "up", True))
        timer.start()
        try:
            result = journal.append(event(2))
        finally:
            timer.join()
        assert result.inserted
        assert journal.count() == 2
        assert journal.connection_state() == ("ok", None)
        journal.close()

    def test_the_bound_exhausted_latches_lost_and_refuses(self):
        journal_postgres.RECOVERY_BOUND_SECONDS = 0.4
        journal = PostgresJournal("postgres://fake/journal")
        journal.append(event(1))
        self.server.up = False
        with self.assertRaises(JournalConnectionLost):
            journal.append(event(2))
        assert journal.connection_fatal()
        assert journal.connection_state()[0] == "lost"
        # Every later operation refuses with the reason named,
        # at once — no second wait, and no silent hang.
        with self.assertRaises(JournalConnectionLost):
            journal.count()
        with self.assertRaises(JournalConnectionLost):
            journal.health()
        journal.close()

    def test_health_names_the_recovering_state(self):
        journal = PostgresJournal("postgres://fake/journal")
        journal.append(event(1))
        assert journal.health().store_state == "ok"
        self.server.up = False
        outcome: dict = {}

        def blocked_append():
            try:
                outcome["result"] = journal.append(event(2))
            except Exception as exc:  # the flip below lands first
                outcome["error"] = exc

        worker = threading.Thread(target=blocked_append)
        worker.start()
        try:
            deadline = time.time() + 5
            while journal.connection_state()[0] != "recovering":
                assert time.time() < deadline
                time.sleep(0.01)
            health = journal.health()
            assert health.store_state == "recovering"
            assert health.chain_ok is False
            assert "5s bound" in health.store_detail
            assert health.events == 1  # the last count the store answered
        finally:
            self.server.up = True
            worker.join(timeout=10)
        assert outcome["result"].inserted
        assert journal.health().store_state == "ok"
        journal.close()


if __name__ == "__main__":
    unittest.main()
