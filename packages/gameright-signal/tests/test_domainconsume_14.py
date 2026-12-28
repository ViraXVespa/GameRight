from __future__ import annotations
from domainconsumekit import *  # noqa: F401,F403
import os
import unittest
from urllib.parse import urlsplit, urlunsplit
from gameright.signal import domainconsume, domainread, domainschema


DSN = os.environ.get("GAMERIGHT_TEST_POSTGRES_DSN", "")


def _scratch_dsn() -> str:
    parts = urlsplit(DSN)
    return urlunsplit(parts._replace(path="/gr_consume_test14"))


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class RevivalConsumerPostgresTests(unittest.TestCase):
    """GR #2253's specimens: the revival consumer
    derives one revival candidate per cleared,
    unresumed hold standing on an open worker — the
    candidate a worker-stopped wake, form
    flag-revival, carrying the hold's whole record,
    routed to the owning desk — and disposal retires
    it on the release ground. Against one scratch
    database, in the domain suites' form."""

    _scratch = "gr_consume_test14"

    @classmethod
    def setUpClass(cls):
        import psycopg
        from psycopg import sql

        cls.dsn = _scratch_dsn()
        maint = psycopg.connect(DSN, autocommit=True)
        drop = sql.SQL("DROP DATABASE IF EXISTS {}")
        create = sql.SQL("CREATE DATABASE {}")
        maint.execute(drop.format(sql.Identifier(cls._scratch)))
        maint.execute(create.format(sql.Identifier(cls._scratch)))
        maint.close()

    @classmethod
    def tearDownClass(cls):
        import psycopg
        from psycopg import sql

        maint = psycopg.connect(DSN, autocommit=True)
        drop = sql.SQL("DROP DATABASE IF EXISTS {}")
        maint.execute(drop.format(sql.Identifier(cls._scratch)))
        maint.close()

    def setUp(self):
        import psycopg

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        domainread.apply_read_layer(self.db)
        self._fixtures()
        listener = psycopg.connect(self.dsn)
        self.consumer = domainconsume.RevivalConsumer(
            listener, self.db)
        self.addCleanup(listener.close)
        disposal_listener = psycopg.connect(self.dsn)
        self.disposal = domainconsume.WakeDisposalConsumer(
            disposal_listener, self.db)
        self.addCleanup(disposal_listener.close)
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
        return self.consumer._act([], [])

    # -- specimens --

    def test_a_cleared_hold_derives_its_candidate(self):
        # The seeded row stands stamped in the retired
        # value (the _stop default): a standing row is
        # evidence, and the derivation reads it under
        # the clearance's current form (GR #2277) — no
        # form presented, the fact the value carried
        # presented as the given-word record.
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
        # GR #2277's form as written since the cure: the
        # form and the given-word record ride the row
        # as separate facts, and the candidate carries
        # both — the form in its place, the record as
        # the authority the clearance answers to.
        self._stop(clearance="re-seat", owner_word="given")
        result = self._cycle()
        self.assertEqual(len(result.derived), 1)
        _wake_id, subject, _worker_id, refs, _disp = (
            self._candidates()[0])
        self.assertIn(
            "(re-seat; the owner's word given)", subject)
        self.assertEqual(refs["clearance"], "re-seat")
        self.assertEqual(refs["owner_word"], "given")

    def test_a_second_cycle_writes_no_second_candidate(self):
        self._stop()
        self._cycle()
        again = self._cycle()
        self.assertEqual(again.derived, [])
        self.assertEqual(again.deduped, 1)
        self.assertEqual(len(self._candidates()), 1)

    def test_an_uncleared_hold_derives_nothing(self):
        # Its standing carriers already stand: the
        # stop's wake to main and the seat-held firing.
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
        self._stop()
        self._cycle()
        wake_id = self._candidates()[0][0]
        standing = self.disposal._act([], [])
        self.assertEqual(standing.disposed, [])
        self.db.execute(
            "INSERT INTO surface_observations (worker, kind,"
            " summary, occurred_at, source_key) VALUES"
            " ('gr-held-seat', 'started', '', now(),"
            " 'held:resume')")
        self.db.commit()
        self.disposal._act([], [])
        row = self.db.execute(
            "SELECT disposition, disposition_reason"
            " FROM wake_entries WHERE id = %s",
            (wake_id,)).fetchone()
        self.assertEqual(row[0], "no-act")
        self.assertIn("stands released", row[1])

    def test_the_cycle_leaves_no_transaction_standing(self):
        # GR #2210's form: the cycle's reads and writes
        # close at the framework's boundary — nothing
        # the derivation read holds a lock across the
        # consumer's idle.
        from psycopg.pq import TransactionStatus

        self._stop()
        self._cycle()
        self.assertEqual(
            self.db.info.transaction_status,
            TransactionStatus.IDLE)


if __name__ == "__main__":
    unittest.main()
