"""GR #2871's machinery proof: a desk root's last
movement derives from its tree's recorded activity —
the greatest of its own traces and its tree's
movements — so the desk's stamp moves when its
desks' recorded activity moves, automatically, with
no writer keeping it current; and a silent tree's
desk reads stale as itself, the assignment-root
exemption gone. Planted rows over the course's own
scratch database, read back through the view, in the
domain suites' form."""
from __future__ import annotations

import time
import unittest

from domainconditionskit import DSN
from domainscratchkit import create_scratch, drop_scratch, scratch_dsn


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class DeskMovementPostgresTests(unittest.TestCase):

    _scratch = "gr_2871_test_movements"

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

    def _worker(self, name, kind="seat", parent=None):
        worker = self.db.execute(
            "INSERT INTO workers (name, kind, parent_id)"
            " VALUES (%s, %s, %s) RETURNING id",
            (name, kind, parent)).fetchone()[0]
        self.db.commit()
        return worker

    def _desk(self, name):
        root = self._worker(name, kind="desk")
        self.db.execute(
            "INSERT INTO assignments (root_worker_id, name)"
            " VALUES (%s, %s)", (root, name))
        self.db.commit()
        return root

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

    def test_a_desk_root_reads_its_trees_movement(self):
        base = int(time.time())
        desk = self._desk("GameRight")
        seat = self._worker("gr-tree-seat", parent=desk)
        self._observation("gr-tree-seat", base + 400, 1)
        # The head: another desk's tree acting later,
        # inside the stale age of the first tree's act.
        other = self._desk("DepthDriver")
        other_seat = self._worker("gr-other-seat", parent=other)
        self._observation("gr-other-seat", base + 2000, 1)

        last, stale = self._movement(desk)
        self.assertEqual(int(last), base + 400)
        self.assertFalse(stale)
        # The seat's own movement stands unchanged by
        # the rollup: it reads its own act, not its
        # desk's or its tree's.
        seat_last, _seat_stale = self._movement(seat)
        self.assertEqual(int(seat_last), base + 400)
        other_last, _ = self._movement(other)
        self.assertEqual(int(other_last), base + 2000)

    def test_a_silent_trees_desk_reads_stale(self):
        base = int(time.time())
        desk = self._desk("WhatDwellsBelow")
        self._worker("gr-quiet-seat", parent=desk)
        # The head stands far past the stale age, in
        # another tree; the quiet desk's tree carries
        # no act newer than its creation.
        other = self._desk("DepthDriver")
        other_seat = self._worker("gr-loud-seat", parent=other)
        self._observation("gr-loud-seat", base + 200000, 1)

        _last, stale = self._movement(desk)
        self.assertTrue(stale)

    def test_the_rollup_takes_the_trees_greatest(self):
        base = int(time.time())
        desk = self._desk("GameRight")
        older = self._worker("gr-older-seat", parent=desk)
        newer = self._worker("gr-newer-seat", parent=desk)
        self._observation("gr-older-seat", base + 300, 1)
        self._observation("gr-newer-seat", base + 900, 1)

        last, _stale = self._movement(desk)
        self.assertEqual(int(last), base + 900)
        older_last, _ = self._movement(older)
        self.assertEqual(int(older_last), base + 300)


if __name__ == "__main__":
    unittest.main()
