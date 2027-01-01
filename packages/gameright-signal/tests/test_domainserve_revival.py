"""GR #3040 leg 7's machinery proof: the revival
cycle seated as a serve-estate cycle — the revival
consumer's cycle (GR #2253) standing beside the
database in the serve's composition, the landed
consumer class deleted on the Author's ruling. The
specimens are the consumer suite's (_14), re-pinned
at the estate grain behaviour for behaviour: the
cycle derives one revival candidate per cleared,
unresumed hold standing on an open worker — the
candidate a worker-stopped wake, form flag-revival,
carrying the hold's whole record, its notice fired
inside the derivation's own transaction, routed to
the owning desk by the standing derivation — and
the standing disposal consumer retires the estate's
candidate on the release ground, as it retired the
consumer's. Against the seat's own scratch
database, in the domain suites' form."""
from __future__ import annotations

import os
import threading
import time
import unittest

from domainconditionskit import DSN
from domainscratchkit import create_scratch, drop_scratch, scratch_dsn


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class RevivalCyclePostgresTests(unittest.TestCase):

    _scratch = "gr_3040_test_revival_cycle"

    @classmethod
    def setUpClass(cls):
        cls.dsn = scratch_dsn(DSN, cls._scratch)
        create_scratch(DSN, cls._scratch)

    @classmethod
    def tearDownClass(cls):
        drop_scratch(DSN, cls._scratch)

    def setUp(self):
        import psycopg

        from gameright.signal import domainread, domainschema
        from gameright.signal.publish.domain_serve import DomainServe

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        domainread.apply_read_layer(self.db)
        self._fixtures()
        self.serve = DomainServe(self.dsn)
        self.addCleanup(self.serve.close)
        self.addCleanup(self.db.close)

    def _fixtures(self):
        db = self.db
        self.repo = db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'GameRight') RETURNING id"
        ).fetchone()[0]
        self.desk = db.execute(
            "INSERT INTO workers (name, kind)"
            " VALUES ('GameRight', 'desk') RETURNING id"
        ).fetchone()[0]
        db.execute(
            "INSERT INTO assignments (root_worker_id, name,"
            " repository_id, door, seat_cap) VALUES"
            " (%s, 'GameRight', %s, 'signal.domain-consume', 2)",
            (self.desk, self.repo),
        )
        self.seat = db.execute(
            "INSERT INTO workers (name, kind, parent_id)"
            " VALUES ('gr-held-seat', 'seat', %s) RETURNING id",
            (self.desk,),
        ).fetchone()[0]
        db.commit()

    # -- seeding --

    def _stop(self, *, cleared=True, clearance="author-word",
              owner_word=None):
        stop = self.db.execute(
            "INSERT INTO flag_stops (worker_id, species, act,"
            " tree, stopped_at, cleared_at, clearance,"
            " owner_word) VALUES"
            " (%s, 'approval', 'the push', 'seat/held-tree',"
            " now() - interval '2 hours',"
            " CASE WHEN %s THEN now() - interval '1 hour'"
            " END,"
            " CASE WHEN %s THEN %s END,"
            " CASE WHEN %s THEN %s END) RETURNING id",
            (self.seat, cleared, cleared, clearance,
             cleared, owner_word),
        ).fetchone()[0]
        self.db.commit()
        return stop

    def _candidates(self):
        return self.db.execute(
            "SELECT id, subject, worker_id, refs, disposition"
            " FROM wake_entries"
            " WHERE kind = 'worker-stopped'"
            " AND refs ->> 'form' = 'flag-revival'"
            " ORDER BY id"
        ).fetchall()

    def _consumer_of(self, wake_id):
        row = self.db.execute(
            "SELECT consumer FROM standing_wake_entries"
            " WHERE id = %s", (wake_id,)).fetchone()
        return row[0] if row else None

    def _cycle(self):
        return self.serve.derive_revival_cycle()

    # -- specimens --

    def test_a_cleared_hold_derives_its_candidate(self):
        stop = self._stop()
        result = self._cycle()
        self.assertEqual(len(result.derived), 1)
        rows = self._candidates()
        self.assertEqual(len(rows), 1)
        wake_id, subject, worker_id, refs, disposition = rows[0]
        self.assertEqual(worker_id, self.seat)
        self.assertIsNone(disposition)
        self.assertIn("gr-held-seat", subject)
        self.assertIn("the owner's word given", subject)
        self.assertNotIn("author-word", subject)
        # The hold's whole record rides the refs.
        self.assertEqual(refs["flag_stop_id"], stop)
        self.assertEqual(refs["species"], "approval")
        self.assertEqual(refs["act"], "the push")
        self.assertEqual(refs["tree"], "seat/held-tree")
        self.assertEqual(refs["clearance"], "")
        self.assertEqual(refs["owner_word"], "given")
        self.assertTrue(refs["stopped_at"])
        self.assertTrue(refs["cleared_at"])
        # Routed to the owning desk by the standing
        # derivation, no amendment.
        self.assertEqual(self._consumer_of(wake_id), "GameRight")

    def test_a_hold_cleared_in_the_new_form_derives_whole(self):
        self._stop(clearance="re-seat", owner_word="given")
        result = self._cycle()
        self.assertEqual(len(result.derived), 1)
        _wake_id, subject, _worker_id, refs, _disp = (
            self._candidates()[0])
        self.assertIn(
            "(re-seat; the owner's word given)", subject)
        self.assertEqual(refs["clearance"], "re-seat")
        self.assertEqual(refs["owner_word"], "given")

    def test_the_candidate_notice_fires_inside_the_derivation(self):
        # Derivation and notice, one transaction: a
        # listener standing on the wake channel before
        # the cycle receives the candidate's notice as
        # the cycle's commit lands it — the payload the
        # write side's key form, naming the wake row
        # the cycle wrote.
        import json

        import psycopg

        listener = psycopg.connect(self.dsn, autocommit=True)
        self.addCleanup(listener.close)
        listener.execute("LISTEN gameright_wake")
        self._stop()
        self._cycle()
        wake_id = self._candidates()[0][0]
        notices = list(listener.notifies(timeout=5))
        payloads = [json.loads(n.payload) for n in notices
                    if n.channel == "gameright_wake"]
        self.assertIn(
            wake_id, [p["id"] for p in payloads])

    def test_a_second_cycle_writes_no_second_candidate(self):
        self._stop()
        self._cycle()
        again = self._cycle()
        self.assertEqual(again.derived, [])
        self.assertEqual(again.deduped, 1)
        self.assertEqual(len(self._candidates()), 1)

    def test_an_uncleared_hold_derives_nothing(self):
        self._stop(cleared=False)
        result = self._cycle()
        self.assertEqual(result.derived, [])
        self.assertEqual(self._candidates(), [])

    def test_a_released_hold_derives_nothing(self):
        self._stop()
        self.db.execute(
            "INSERT INTO surface_observations (worker, kind,"
            " summary, occurred_at, source_key) VALUES"
            " ('gr-held-seat', 'started', '', now(),"
            " 'held:resume')")
        self.db.commit()
        result = self._cycle()
        self.assertEqual(result.derived, [])
        self.assertEqual(self._candidates(), [])

    def test_a_finished_workers_cleared_hold_derives_nothing(self):
        self.db.execute(
            "UPDATE workers SET standing = 'finished'"
            " WHERE id = %s", (self.seat,))
        self.db.commit()
        self._stop()
        result = self._cycle()
        self.assertEqual(result.derived, [])
        self.assertEqual(self._candidates(), [])

    def test_disposal_retires_the_candidate_on_the_release(self):
        # The standing disposal consumer reads the
        # estate cycle's candidate as it read the
        # consumer's: the same outbox row, retired on
        # the release ground when the seat is observed
        # acting since its clearance.
        from gameright.signal import domainconsume

        import psycopg

        self._stop()
        self._cycle()
        wake_id = self._candidates()[0][0]
        listener = psycopg.connect(self.dsn)
        self.addCleanup(listener.close)
        disposal = domainconsume.WakeDisposalConsumer(
            listener, self.db)
        standing = disposal._act([], [])
        self.assertEqual(standing.disposed, [])
        self.db.execute(
            "INSERT INTO surface_observations (worker, kind,"
            " summary, occurred_at, source_key) VALUES"
            " ('gr-held-seat', 'started', '', now(),"
            " 'held:resume')")
        self.db.commit()
        disposal._act([], [])
        row = self.db.execute(
            "SELECT disposition, disposition_reason"
            " FROM wake_entries WHERE id = %s",
            (wake_id,)).fetchone()
        self.assertEqual(row[0], "no-act")
        self.assertIn("stands released", row[1])

    def test_the_cycle_leaves_no_transaction_standing(self):
        from psycopg.pq import TransactionStatus

        self._stop()
        self._cycle()
        self.assertEqual(
            self.serve._write_db.info.transaction_status,
            TransactionStatus.IDLE)

    def test_the_cycle_stands_under_the_serve_lifecycle(self):
        # The ear's stand-up cycle derives the hold
        # that stood while no serve stood; a second
        # hold landing after the stand, its write-side
        # notice fired in the domain payload's form,
        # wakes the ear and derives without a cycle
        # called by hand.
        import json

        from gameright.signal.domainwrite import domain_payload

        self._stop()
        stop_event = threading.Event()
        self.addCleanup(stop_event.set)
        self.serve.start_revival_cycle(stop_event)
        deadline = time.time() + 15
        rows = []
        while time.time() < deadline:
            self.db.rollback()
            rows = self._candidates()
            if rows:
                break
            time.sleep(0.1)
        self.assertEqual(len(rows), 1)
        second = self._stop()
        self.db.execute(
            "SELECT pg_notify('gameright_domain', %s)",
            (domain_payload("flag_stops", second,
                            "gr-held-seat"),))
        self.db.commit()
        deadline = time.time() + 15
        while time.time() < deadline:
            self.db.rollback()
            rows = self._candidates()
            if len(rows) == 2:
                break
            time.sleep(0.1)
        self.assertEqual(len(rows), 2)
        self.assertEqual(
            json.loads(json.dumps(rows[1][3]))["flag_stop_id"],
            second)


if __name__ == "__main__":
    unittest.main()
