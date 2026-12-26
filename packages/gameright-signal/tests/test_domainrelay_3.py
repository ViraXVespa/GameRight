from __future__ import annotations
from domainrelaykit import *  # noqa: F401,F403
from gameright.signal import domainread, domainrelay, domainschema  # noqa: E402
from domainrelaykit import DESK, MAIN, OTHER_DESK, OTHER_SEAT, SEAT, SEAT2


class DomainRelayPostgres_part2:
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
