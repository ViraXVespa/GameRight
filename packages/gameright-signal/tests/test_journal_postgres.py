"""The Postgres journal store (GR #1091), over a real server:
the contract's specimens against the optional backend, plus the
two proofs only it can give — a NOTIFY arriving at a LISTENing
consumer on append, and the chain reading identically over the
same history under both backends. The server class stands only
where ``GAMERIGHT_TEST_POSTGRES_DSN`` names a reachable server
the run may create a scratch database on; elsewhere it skips
with the reason named (board CI carries no Postgres today —
that gap is denominated on #1091).
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import threading
import time
import unittest
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.envelope import make_event  # noqa: E402
from gameright.signal.journal import SqliteJournal, journal_backend_for, open_journal  # noqa: E402
from gameright.signal.journal_postgres import PostgresJournal  # noqa: E402
from gameright.signal.setup import mask_dsn, run_setup  # noqa: E402

DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"


def event(i: int, ingress: str = "test"):
    return make_event(
        "issue.updated",
        occurred_at=2000.0 + i,
        observed_at=2000.0 + i,
        provenance="reported",
        source_key=f"test:{ingress}:{i}",
        source_record={"i": i},
        ingress=ingress,
        repo="ViraXVespa/GameRight",
        summary=f"event {i}",
    )


class PostgresJournalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        dsn = os.environ.get(DSN_ENV)
        if not dsn:
            raise unittest.SkipTest(
                f"{DSN_ENV} is not set — no Postgres server stands for this proof "
                "(board CI carries none; see #1091 for the standing witness)"
            )
        try:
            import psycopg
            from psycopg import conninfo
        except ImportError:
            raise unittest.SkipTest("psycopg is not installed — the postgres extra is the cure")
        try:
            maint = psycopg.connect(dsn, connect_timeout=5, autocommit=True)
        except Exception as exc:
            raise unittest.SkipTest(f"the named Postgres server does not answer: {exc}")
        cls._scratch = f"gr_sig_test_{uuid.uuid4().hex[:12]}"
        create = psycopg.sql.SQL("CREATE DATABASE {}")
        maint.execute(create.format(psycopg.sql.Identifier(cls._scratch)))
        maint.close()
        cls._maint_dsn = dsn
        cls.dsn = conninfo.make_conninfo(dsn, dbname=cls._scratch)

    @classmethod
    def tearDownClass(cls):
        import psycopg

        maint = psycopg.connect(cls._maint_dsn, connect_timeout=5, autocommit=True)
        maint.execute(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = %s",
            (cls._scratch,),
        )
        drop = psycopg.sql.SQL("DROP DATABASE IF EXISTS {}")
        maint.execute(drop.format(psycopg.sql.Identifier(cls._scratch)))
        maint.close()

    def setUp(self):
        self._journals: list[PostgresJournal] = []

    def tearDown(self):
        for journal in self._journals:
            journal.close()

    def _fresh(self) -> PostgresJournal:
        import psycopg

        conn = psycopg.connect(self.dsn, autocommit=True)
        # CASCADE: the journal's open lays the state view over
        # the table (stateview's schema statements, applied at
        # PostgresJournal's construction), so a bare drop fails
        # wherever the view stands. The journal constructed
        # below re-states the schema whole, view included —
        # the reset symmetric with the setup (GR #1304).
        conn.execute("DROP TABLE IF EXISTS events CASCADE")
        conn.close()
        journal = PostgresJournal(self.dsn)
        self._journals.append(journal)
        return journal

    def test_append_read_tail_count_and_dedupe(self):
        journal = self._fresh()
        seqs = [journal.append(event(i)).seq for i in range(5)]
        assert seqs == [1, 2, 3, 4, 5]
        assert journal.count() == 5
        read = journal.read(from_seq=3)
        assert [seq for seq, _ in read.events] == [3, 4, 5]
        assert [seq for seq, _ in journal.tail(2).events] == [4, 5]
        assert read.dead_letters == []
        first = journal.append(event(9))
        again = journal.append(event(9))
        assert first.inserted and not again.inserted and again.seq == first.seq
        assert journal.count() == 6
        assert journal.verify().ok

    def test_chain_verify_and_tamper_evidence(self):
        import psycopg

        journal = self._fresh()
        for i in range(4):
            journal.append(event(i))
        assert journal.verify().ok
        conn = psycopg.connect(self.dsn, autocommit=True)
        conn.execute("DELETE FROM events WHERE seq = 2")
        conn.close()
        verdict = journal.verify()
        assert not verdict.ok and verdict.first_bad_seq is not None

    def test_no_update_or_delete_surface(self):
        journal = self._fresh()
        for name in ("update", "delete", "remove", "edit", "truncate"):
            assert not hasattr(journal, name), f"journal grew a {name} method"

    def test_chain_matches_sqlite_over_the_same_history(self):
        journal = self._fresh()
        with tempfile.TemporaryDirectory() as tmp:
            lite = SqliteJournal(Path(tmp) / "journal.db")
            for i in range(6):
                journal.append(event(i))
                lite.append(event(i))
            assert journal.verify().ok and lite.verify().ok
            sql = "SELECT chain FROM events ORDER BY seq"
            pg_chains = [row[0] for row in journal._db.execute(sql)]
            lite_chains = [row[0] for row in lite._db.execute(sql)]
            assert pg_chains == lite_chains
            lite.close()

    def test_notify_arrives_on_append_and_not_on_duplicate(self):
        listener = self._fresh()
        writer = PostgresJournal(self.dsn)
        self._journals.append(writer)

        def listen(collect: list, timeout: float):
            for notice in listener.subscribe(timeout=timeout):
                collect.append(notice)

        notices: list = []
        thread = threading.Thread(target=listen, args=(notices, 5), daemon=True)
        thread.start()
        time.sleep(0.5)  # the LISTEN stands before the append
        ev = event(1)
        result = writer.append(ev)
        thread.join(timeout=10)
        assert len(notices) == 1
        assert notices[0].seq == result.seq
        assert (notices[0].event_id, notices[0].type) == (ev.event_id, ev.type)

        dup: list = []
        thread = threading.Thread(target=listen, args=(dup, 2), daemon=True)
        thread.start()
        time.sleep(0.5)
        assert not writer.append(ev).inserted  # a duplicate inserts nothing
        thread.join(timeout=8)
        assert dup == []  # and notifies nothing

    def test_concurrent_instances_no_event_lost(self):
        # Two instances appending at once — #983, in Postgres form.
        first = self._fresh()
        second = PostgresJournal(self.dsn)
        self._journals.append(second)
        per_ingress = 30

        def publish(journal, ingress: str, offset: int):
            for i in range(per_ingress):
                journal.append(event(offset + i, ingress=ingress))

        threads = [
            threading.Thread(target=publish, args=(first, "ingress-a", 0)),
            threading.Thread(target=publish, args=(second, "ingress-b", 10_000)),
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        assert first.count() == 2 * per_ingress
        seqs = [seq for seq, _ in first.read().events]
        assert seqs == list(range(1, 2 * per_ingress + 1))
        assert first.verify().ok

    def test_open_journal_dispatches_on_the_denomination(self):
        # self.dsn is a keyword conninfo (make_conninfo's form);
        # the maintenance DSN is the URI form. Both denominate
        # the Postgres store.
        journal = open_journal(self.dsn)
        self._journals.append(journal)
        assert isinstance(journal, PostgresJournal)
        uri_journal = open_journal(self._maint_dsn)
        self._journals.append(uri_journal)
        assert isinstance(uri_journal, PostgresJournal)
        with tempfile.TemporaryDirectory() as tmp:
            lite = open_journal(Path(tmp) / "journal.db")
            assert isinstance(lite, SqliteJournal)
            lite.close()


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


if __name__ == "__main__":
    unittest.main()
