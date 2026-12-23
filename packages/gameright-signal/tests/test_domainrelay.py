"""The relay (GR #1821): a parked worker asks, a desk
answers, the answer wakes it — on the domain layer's
native machinery.

The specimens: an ask parks (the entry standing, the
worker's flag standing, the parked state in the
prepared document under its settled name); an answer
written from a second connection wakes a waiter
hanging on the channel — no polling anywhere in the
path; the ask's idempotency, by relay id and by the
flag itself; the two rehearsed cases the Author's
concerns amended into the acceptance — a cut call
re-attached (an answer landed meanwhile returns
immediately), and a restart (the parked state standing
in the prepared document with the entry whole after
the waiting process is gone); the answer's authority,
enforced by the answering worker's row; a desk's
close by hand, read by the waiter as its answer; and
the schema's application to a standing database — the
amendment's adoption rehearsed, not assumed.
"""

from __future__ import annotations

import os
import sys
import threading
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import domainread, domainrelay, domainschema  # noqa: E402

DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"

DESK = "GameRight"
SEAT = "gr-1821-relay-seat"
SEAT2 = "gr-1821-relay-seat-2"
OTHER_DESK = "DepthDriver"
OTHER_SEAT = "dd-1821-seat"
MAIN = "Main Chat"


class DomainRelayShapeTests(unittest.TestCase):
    """The denomination and the path's shape, no server:
    the payload is a key in the domain form, and no
    polling stands anywhere in the module — the wait
    hangs on the channel or it does not hang at all."""

    def test_relay_payload_is_a_key_not_a_record(self):
        self.assertEqual(
            domainrelay.relay_payload(7, SEAT),
            f'{{"id":7,"key":"{SEAT}","table":"relay_entries"}}',
        )

    def test_channel_is_its_own(self):
        self.assertEqual(domainrelay.RELAY_CHANNEL, "gameright_relay")

    def test_the_relay_reads_its_home_from_the_domain_declaration(self):
        # GR #1837: the relay's DSN resolution reads a
        # deployment's declared domain database under
        # "domain" — never the journal key, in either
        # direction: a domain declaration names its home,
        # and a journal-keyed config names none here.
        import json
        import tempfile
        from types import SimpleNamespace
        from unittest import mock

        from gameright.signal import commands
        from gameright.signal.setup import DSN_ENV

        def ctx_for(config):
            root = tempfile.mkdtemp()
            (Path(root) / "deployment.json").write_text(
                json.dumps(config), encoding="utf-8")
            return SimpleNamespace(
                args=SimpleNamespace(deployment=root, dsn=None))

        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop(DSN_ENV, None)
            self.assertEqual(
                commands._relay_dsn(ctx_for(
                    {"domain_init": True,
                     "domain": "postgres://example/domain"})),
                "postgres://example/domain")
            self.assertEqual(
                commands._relay_dsn(ctx_for(
                    {"journal": "postgres://example/journal"})),
                "")
            self.assertEqual(
                commands._relay_dsn(ctx_for(
                    {"domain_init": True,
                     "journal": "postgres://example/journal"})),
                "")

    def test_no_polling_and_no_outbound_reader(self):
        source = Path(domainrelay.__file__).read_text(encoding="utf-8")
        for forbidden in ("time.sleep", "subprocess", "urllib",
                          "github_live", "ghaccess"):
            self.assertNotIn(forbidden, source)


class DomainRelayPostgresTests(unittest.TestCase):
    """The relay over a real Postgres server, in the
    domain suites' standing form: the class stands only
    where ``GAMERIGHT_TEST_POSTGRES_DSN`` names a
    reachable server the run may create a scratch
    database on; elsewhere it skips with the reason
    named."""

    @classmethod
    def setUpClass(cls):
        dsn = os.environ.get(DSN_ENV)
        if not dsn:
            raise unittest.SkipTest(
                f"{DSN_ENV} is not set — no Postgres server stands for this proof"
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
        import uuid

        cls._scratch = f"gr_relay_test_{uuid.uuid4().hex[:12]}"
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
        import psycopg

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        domainread.apply_read_layer(self.db)
        self.refresh_db = psycopg.connect(self.dsn, autocommit=True)
        self.writer = domainrelay.RelayWriter(self.db)
        self._fixtures()

    def tearDown(self):
        self.refresh_db.close()
        self.db.close()

    # -- standing fixtures -------------------------------

    def _worker(self, name, parent=None, kind="seat"):
        if parent is None:
            row = self.db.execute(
                "INSERT INTO workers (name, kind) VALUES (%s, %s) RETURNING id",
                (name, kind),
            ).fetchone()
        else:
            row = self.db.execute(
                "INSERT INTO workers (name, kind, parent_id)"
                " VALUES (%s, %s, %s) RETURNING id",
                (name, kind, parent),
            ).fetchone()
        self.db.commit()
        return int(row[0])

    def _fixtures(self):
        self.desk = self._worker(DESK, kind="desk")
        self.seat = self._worker(SEAT, parent=self.desk)
        self.seat2 = self._worker(SEAT2, parent=self.desk)
        self.other_desk = self._worker(OTHER_DESK, kind="desk")
        self.other_seat = self._worker(OTHER_SEAT, parent=self.other_desk)
        self.main = self._worker(MAIN, kind="desk")

    # -- helpers ------------------------------------------

    def _flag(self, worker_id):
        return self.db.execute(
            "SELECT direction_relay_id FROM workers WHERE id = %s",
            (worker_id,),
        ).fetchone()[0]

    def _prepared(self):
        domainread.refresh_presentation(self.refresh_db, ["relay_entries"])
        return domainread.read_state(self.refresh_db)["state"]

    def _waiter(self, entry_id, asker=SEAT, timeout=30.0):
        """A waiter on its own two connections, as the
        ask call stands: a listening connection and an
        acting one, neither the desk's."""
        import psycopg

        box = {}

        def run():
            listen_db = psycopg.connect(self.dsn)
            act_db = psycopg.connect(self.dsn)
            try:
                box["entry"] = domainrelay.wait_for_answer(
                    listen_db, act_db, entry_id, asker, timeout=timeout)
            except Exception as exc:  # the box is the record
                box["error"] = exc
            finally:
                listen_db.close()
                act_db.close()

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread, box

    # -- the ask parks -------------------------------------

    def test_ask_parks_and_stands_in_the_prepared_document(self):
        entry = self.writer.ask(SEAT, DESK, "the door names no job I hold")
        self.assertTrue(entry.open)
        self.assertEqual(entry.from_worker_name, SEAT)
        self.assertEqual(entry.target_worker_name, DESK)
        self.assertEqual(self._flag(self.seat), entry.id)
        state = self._prepared()
        worker = next(w for w in state["workers"] if w["name"] == SEAT)
        self.assertTrue(worker["direction_requested"])
        self.assertEqual(worker["direction_relay_id"], entry.id)
        parked = next(
            e for e in state["relay_entries"] if e["id"] == entry.id)
        self.assertTrue(parked["open"])
        self.assertEqual(parked["message"], "the door names no job I hold")
        census = domainread.read_census(self.refresh_db)
        self.assertEqual(census["relay"], {"total": 1, "open": 1, "parked": 1})

    def test_ask_is_idempotent_by_flag_and_by_id(self):
        first = self.writer.ask(SEAT, DESK, "what does this error mean")
        again = self.writer.ask(SEAT, DESK, "what does this error mean")
        self.assertEqual(again.id, first.id)
        by_id = self.writer.ask(
            SEAT, DESK, "", relay_id=first.id)
        self.assertEqual(by_id.id, first.id)
        count = self.db.execute(
            "SELECT count(*) FROM relay_entries").fetchone()[0]
        self.assertEqual(count, 1)

    def test_reattach_to_another_workers_entry_refuses(self):
        entry = self.writer.ask(SEAT, DESK, "mine")
        with self.assertRaises(domainrelay.RelayRefusal):
            self.writer.ask(SEAT2, DESK, "", relay_id=entry.id)

    def test_resume_refuses_over_an_unanswered_entry(self):
        self.writer.ask(SEAT, DESK, "still waiting")
        with self.assertRaises(domainrelay.RelayRefusal):
            self.writer.resume(SEAT)
        self.assertIsNotNone(self._flag(self.seat))

    # -- the answer wakes ----------------------------------

    def test_answer_wakes_the_waiter_and_clears_its_flag(self):
        entry = self.writer.ask(SEAT, DESK, "which tree do I take")
        thread, box = self._waiter(entry.id)
        answered = self.writer.answer(
            entry.id, DESK, "the prepped one under your name")
        thread.join(timeout=35)
        self.assertFalse(thread.is_alive())
        self.assertNotIn("error", box)
        woken = box["entry"]
        self.assertEqual(woken.id, answered.id)
        self.assertEqual(woken.answer, "the prepped one under your name")
        self.assertEqual(woken.answered_by_name, DESK)
        self.assertIsNone(self._flag(self.seat))
        state = self._prepared()
        worker = next(w for w in state["workers"] if w["name"] == SEAT)
        self.assertFalse(worker["direction_requested"])

    def test_close_by_hand_is_read_as_the_answer(self):
        entry = self.writer.ask(SEAT, DESK, "may I land this as it stands")
        thread, box = self._waiter(entry.id)
        self.writer.close(entry.id, DESK, "closed by the desk: land it")
        thread.join(timeout=35)
        self.assertFalse(thread.is_alive())
        self.assertEqual(box["entry"].answer, "closed by the desk: land it")
        self.assertIsNone(self._flag(self.seat))

    def test_second_answer_refuses(self):
        entry = self.writer.ask(SEAT, DESK, "once only")
        self.writer.answer(entry.id, DESK, "the answer")
        with self.assertRaises(domainrelay.RelayRefusal):
            self.writer.answer(entry.id, DESK, "a second answer")

    # -- the authority --------------------------------------

    def test_authority_target_root_and_main_only(self):
        entry = self.writer.ask(SEAT, SEAT2, "a question for my sibling seat")
        with self.assertRaises(domainrelay.RelayRefusal):
            self.writer.answer(entry.id, OTHER_SEAT, "a stranger answers")
        with self.assertRaises(domainrelay.RelayRefusal):
            self.writer.answer(entry.id, OTHER_DESK, "another desk answers")
        by_target = self.writer.answer(entry.id, SEAT2, "the target answers")
        self.assertEqual(by_target.answered_by_name, SEAT2)
        domainrelay.settle_answered(self.writer, SEAT, by_target)

        entry = self.writer.ask(SEAT, SEAT2, "a second question")
        by_root = self.writer.answer(entry.id, DESK, "the desk root answers")
        self.assertEqual(by_root.answered_by_name, DESK)
        domainrelay.settle_answered(self.writer, SEAT, by_root)

        entry = self.writer.ask(SEAT, DESK, "a question for the desk")
        by_main = self.writer.answer(entry.id, MAIN, "main answers")
        self.assertEqual(by_main.answered_by_name, MAIN)

    # -- the rehearsed cases ---------------------------------

    def test_cut_call_reattaches_and_reads_the_answer(self):
        # The ask's first half lands; the call is cut
        # (no waiter ever stands). The answer lands
        # meanwhile. The re-attach returns it at once.
        entry = self.writer.ask(SEAT, DESK, "cut off mid-wait")
        self.writer.answer(entry.id, DESK, "the direction, after the fact")
        reattached = self.writer.ask(SEAT, DESK, "", relay_id=entry.id)
        self.assertFalse(reattached.open)
        self.assertEqual(reattached.answer, "the direction, after the fact")
        settled = domainrelay.settle_answered(self.writer, SEAT, reattached)
        self.assertEqual(settled.answer, "the direction, after the fact")
        self.assertIsNone(self._flag(self.seat))

    def test_restart_leaves_the_parked_state_standing(self):
        # The worker parks; every connection it held
        # dies with its process. The record alone is
        # read back: the flag, the prepared document,
        # the entry whole — and the re-attach resumes
        # the exchange where it stood.
        entry = self.writer.ask(SEAT, DESK, "the VM went down under me")
        self.db.close()
        self.refresh_db.close()
        import psycopg

        self.db = psycopg.connect(self.dsn)
        self.refresh_db = psycopg.connect(self.dsn, autocommit=True)
        self.writer = domainrelay.RelayWriter(self.db)
        state = self._prepared()
        worker = next(w for w in state["workers"] if w["name"] == SEAT)
        self.assertTrue(worker["direction_requested"])
        standing = next(
            e for e in state["relay_entries"] if e["id"] == entry.id)
        self.assertTrue(standing["open"])
        self.assertEqual(standing["message"], "the VM went down under me")
        reattached = self.writer.ask(SEAT, DESK, "", relay_id=entry.id)
        self.assertTrue(reattached.open)
        thread, box = self._waiter(entry.id)
        self.writer.answer(entry.id, DESK, "pick up at the second step")
        thread.join(timeout=35)
        self.assertFalse(thread.is_alive())
        self.assertEqual(box["entry"].answer, "pick up at the second step")

    def test_wait_cut_at_its_bound_leaves_everything_standing(self):
        entry = self.writer.ask(SEAT, DESK, "an unanswered question")
        thread, box = self._waiter(entry.id, timeout=1.0)
        thread.join(timeout=35)
        self.assertFalse(thread.is_alive())
        self.assertIsInstance(box.get("error"), domainrelay.RelayTimeout)
        standing = self.writer.entry(entry.id)
        self.assertTrue(standing.open)
        self.assertEqual(self._flag(self.seat), entry.id)

    # -- the desk's notice ------------------------------------

    def test_desk_consumer_names_the_standing_ask(self):
        import psycopg

        entry = self.writer.ask(SEAT, DESK, "desk, a question")
        listen_db = psycopg.connect(self.dsn)
        desk = domainrelay.RelayDesk(listen_db, self.db, DESK)
        desk.listen()
        # The ask fired before the LISTEN stood in this
        # ordering's mirror — fire a second ask under
        # the same desk so the wake itself is exercised.
        entry2 = self.writer.ask(SEAT2, DESK, "desk, another")
        desk.poll(timeout=10)
        result = desk.run_pending()
        self.assertIsNotNone(result)
        named = {e.id for e in result.entries}
        self.assertIn(entry2.id, named)
        self.assertIn(entry.id, named)  # standing state, re-read whole
        self.writer.answer(entry.id, DESK, "answered")
        self.writer.answer(entry2.id, DESK, "answered")
        desk.poll(timeout=10)
        result = desk.run_pending()
        self.assertEqual(result.entries, [])
        listen_db.close()

    # -- adoption on a standing database -----------------------

    def test_schema_applies_to_a_standing_database(self):
        # Rehearse the amendment's adoption: strike the
        # relay's shape from a standing schema (the
        # table, the flag's column on the live table and
        # its twin, the prepared panels the build
        # re-states), then apply the schema and the read
        # layer as the deployment update does, and read
        # the shape standing whole.
        db = self.db
        db.execute("DROP TABLE relay_entries CASCADE")
        db.execute(
            "ALTER TABLE workers DROP COLUMN direction_relay_id CASCADE")
        db.execute(
            "ALTER TABLE workers_history DROP COLUMN direction_relay_id")
        db.commit()
        domainschema.apply_schema(db)
        domainread.apply_read_layer(db)
        cols = {
            row[0]
            for row in db.execute(
                "SELECT column_name FROM information_schema.columns"
                " WHERE table_name = 'workers'").fetchall()
        }
        self.assertIn("direction_relay_id", cols)
        fk = db.execute(
            "SELECT count(*) FROM pg_constraint"
            " WHERE conname = 'workers_direction_relay_fk'").fetchone()[0]
        self.assertEqual(fk, 1)
        entry = self.writer.ask(SEAT, DESK, "the shape stands after adoption")
        state = self._prepared()
        worker = next(w for w in state["workers"] if w["name"] == SEAT)
        self.assertTrue(worker["direction_requested"])
        self.assertEqual(worker["direction_relay_id"], entry.id)

    # -- the two calls through the real CLI surface ------------

    def test_relay_calls_dispatch_through_the_cli(self):
        # The registered pair driven by its argv, end to
        # end: the ask hangs as its own second half, the
        # desk's answer call wakes it, and the answer
        # stands in the ask call's own output as its
        # return — the Author's refinement, proved at the
        # surface a worker actually fires.
        import io
        import tempfile

        from gameright.core import cli

        log_root = Path(tempfile.mkdtemp(prefix="relay-cli-"))

        def run(argv):
            stream = io.StringIO()
            code = cli.main(argv, stream=stream, log_root=log_root)
            return code, stream.getvalue()

        ask_out = {}

        def ask():
            ask_out["result"] = run(
                ["signal", "relay-ask", "--worker", SEAT,
                 "--target", DESK, "--message", "which door carries this?",
                 "--dsn", self.dsn])

        thread = threading.Thread(target=ask)
        thread.start()
        # The ask stands parked before the answer is
        # fired: poll the flag, briefly — the test's own
        # patience, not the relay's path.
        import time

        deadline = time.time() + 30
        entry_id = None
        while time.time() < deadline:
            row = self.db.execute(
                "SELECT direction_relay_id FROM workers WHERE id = %s",
                (self.seat,)).fetchone()
            self.db.rollback()
            if row and row[0]:
                entry_id = int(row[0])
                break
            time.sleep(0.1)
        self.assertIsNotNone(entry_id, "the CLI ask never stood parked")
        code, out = run(
            ["signal", "relay-answer", "--worker", DESK,
             "--entry", str(entry_id),
             "--answer", "the signal door — proceed",
             "--dsn", self.dsn])
        self.assertEqual(code, 0, out)
        thread.join(timeout=30)
        self.assertFalse(thread.is_alive(), "the CLI ask never woke")
        code, out = ask_out["result"]
        self.assertEqual(code, 0, out)
        self.assertIn("the signal door — proceed", out)
        self.assertIsNone(self._flag(self.seat))


if __name__ == "__main__":
    unittest.main()
