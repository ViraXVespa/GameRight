"""GR #2857's machinery proof: the standing movement
derivation reads the session record's acts — a worker
whose session acts stand newer than every record act
reads its last movement at the session act's moment
and does not read stale inside the stale age, while a
worker no observation stands under derives exactly as
it always has, from its record acts alone. Planted
rows over the seat's own scratch database, read back
through the view and against a hand read of the same
rows, in the domain suites' form."""
from __future__ import annotations

import time
import unittest

from domainconditionskit import DSN
from domainscratchkit import create_scratch, drop_scratch, scratch_dsn


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class MovementDerivationPostgresTests(unittest.TestCase):

    _scratch = "gr_2857_test_movements"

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

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        domainread.apply_read_layer(self.db)
        self.addCleanup(self.db.close)

    def _worker(self, name):
        worker = self.db.execute(
            "INSERT INTO workers (name, kind)"
            " VALUES (%s, 'seat') RETURNING id",
            (name,)).fetchone()[0]
        self.db.commit()
        return worker

    def _job(self, worker, started):
        # An open Job at its start moment: the record
        # act the view's standing terms read, in the
        # work record's own form (an issue worked, the
        # finish and its outcome standing together or
        # not at all).
        if not hasattr(self, "_issue"):
            repo = self.db.execute(
                "INSERT INTO repositories (owner, name)"
                " VALUES ('ViraXVespa', 'GameRight')"
                " RETURNING id").fetchone()[0]
            self._issue = self.db.execute(
                "INSERT INTO issues"
                " (repository_id, number, title, milestone)"
                " VALUES (%s, 2857, 'The movement read',"
                " 'Signaling') RETURNING id",
                (repo,)).fetchone()[0]
        self.db.execute(
            "INSERT INTO work_records"
            " (worker_id, issue_id, desk, started_at)"
            " VALUES (%s, %s, 'GameRight', to_timestamp(%s))",
            (worker, self._issue, started))
        self.db.commit()

    def _observation(self, name, at, seq):
        self.db.execute(
            "INSERT INTO surface_observations"
            " (worker, kind, summary, label, desk, issue_ref,"
            " occurred_at, source_key)"
            " VALUES (%s, 'activity', 'a session act', '',"
            " 'GameRight', '', to_timestamp(%s), %s)",
            (name, at, f"runtime:{name}:activity:{seq}"))
        self.db.commit()

    def _movement(self, worker):
        return self.db.execute(
            "SELECT extract(epoch FROM last_movement), stale"
            " FROM standing_worker_movements"
            " WHERE worker_id = %s", (worker,)).fetchone()

    def test_the_session_record_states_the_last_movement(self):
        base = int(time.time())
        # Seat A: a record act early, its session acting
        # on long past it — the build span's shape.
        seat_a = self._worker("seat-a")
        self._job(seat_a, base + 100)
        self._observation("seat-a", base + 400, 1)
        self._observation("seat-a", base + 19500, 2)
        # Seat B: record acts only, nothing observed —
        # the derivation as it always stood.
        seat_b = self._worker("seat-b")
        self._job(seat_b, base + 300)
        # Seat C: the head — the record's own latest
        # movement, a record act like any other.
        seat_c = self._worker("seat-c")
        self._job(seat_c, base + 20000)

        # The hand read: A's newest trace anywhere is
        # its session's latest act.
        hand = self.db.execute(
            "SELECT extract(epoch FROM max(occurred_at))"
            " FROM surface_observations"
            " WHERE worker = 'seat-a'").fetchone()[0]
        self.assertEqual(int(hand), base + 19500)

        last_a, stale_a = self._movement(seat_a)
        self.assertEqual(int(last_a), base + 19500)
        self.assertFalse(stale_a)
        last_b, stale_b = self._movement(seat_b)
        self.assertEqual(int(last_b), base + 300)
        self.assertTrue(stale_b)
        last_c, _stale_c = self._movement(seat_c)
        self.assertEqual(int(last_c), base + 20000)


if __name__ == "__main__":
    unittest.main()
