"""The worktree pool's release and cycle on the domain
layer (GR #1958): a release resets a dirtied tree and
drops the seat's branch; the cycle reaps a take whose
Job stands finished; a tree that cannot be reset is
quarantined and the pool stands back up. The scratch
world is test_domainpool's.
"""

from __future__ import annotations

import shutil
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import domainassign  # noqa: E402
from gameright.signal.worktreepool import PoolRefusal  # noqa: E402
from test_domainpool import (  # noqa: E402
    DomainPoolWorld, REPO, _git,
)


class DomainPoolReleaseCycleTests(DomainPoolWorld):

    def test_release_resets_a_dirtied_tree_and_drops_its_branch(self):
        seat, _repo, _issue = self._seat_world()
        self.pool.prepare(REPO, self.now)
        got = domainassign.assign_next(self.db, seat)
        tree = Path(got.worktree_path)
        _git("checkout", "-b", "seat/a", cwd=tree)
        (tree / "README.md").write_text("dirtied\n")
        (tree / "scratch.txt").write_text("untracked\n")
        self._finish_job(got.job_id)
        result = self.pool.release(REPO, self.now + 2,
                                   worker="seat-a")
        self.assertEqual(result["path"], str(tree))
        self.assertEqual(
            (tree / "README.md").read_text(), "specimen\n")
        self.assertFalse((tree / "scratch.txt").exists())
        out = _git("branch", "--list", "seat/a", cwd=self.clone)
        self.assertEqual(out.stdout.strip(), "")
        states = [r[2] for r in self._queue_rows()
                  if r[1] == str(tree)]
        self.assertEqual(states, ["spent", "prepped"])
        standing = self.pool.state(REPO)
        self.assertTrue(
            all(r["state"] == "prepped" for r in standing))

    def test_release_returns_a_slot_whole(self):
        # The slot form (GR #2361): a release returns
        # the slot whole — tree reset in the slot, the
        # slot's scratch cleaned in place, its install
        # left standing for the next occupant.
        seat, _repo, _issue = self._seat_world()
        self.pool.prepare(REPO, self.now)
        got = domainassign.assign_next(self.db, seat)
        tree = Path(got.worktree_path)
        slot = tree.parent
        (slot / "scratch" / "work.bin").write_text("scratch\n")
        (slot / "venv" / "installed.marker").write_text("kept\n")
        self._finish_job(got.job_id)
        result = self.pool.release(REPO, self.now + 2,
                                   worker="seat-a")
        self.assertEqual(result["path"], str(tree))
        self.assertEqual(result["slot"], str(slot))
        self.assertEqual(list((slot / "scratch").iterdir()), [])
        self.assertTrue((slot / "venv" / "installed.marker").exists())
        self.assertTrue((slot / "venv").is_dir())

    def test_a_release_by_a_non_holder_refuses(self):
        seat, _repo, _issue = self._seat_world()
        self.pool.prepare(REPO, self.now)
        domainassign.assign_next(self.db, seat)
        with self.assertRaises(PoolRefusal):
            self.pool.release(REPO, self.now + 1,
                              worker="seat-b")

    def test_the_cycle_reaps_a_take_whose_job_stands_finished(self):
        seat, _repo, _issue = self._seat_world()
        self.pool.prepare(REPO, self.now)
        got = domainassign.assign_next(self.db, seat)
        tree = Path(got.worktree_path)
        (tree / "README.md").write_text("dirtied\n")
        self._finish_job(got.job_id)
        result = self.pool.cycle(REPO, self.now + 5)
        self.assertEqual(len(result["reaped"]), 1)
        self.assertEqual(result["refused"], [])
        self.assertEqual(
            (tree / "README.md").read_text(), "specimen\n")
        standing = self.pool.state(REPO)
        self.assertEqual(len(standing), 2)
        self.assertTrue(
            all(r["state"] == "prepped" for r in standing))

    def test_a_tree_that_cannot_be_reset_is_quarantined(self):
        seat, _repo, _issue = self._seat_world()
        self.pool.prepare(REPO, self.now)
        got = domainassign.assign_next(self.db, seat)
        tree = Path(got.worktree_path)
        shutil.rmtree(tree)
        self._finish_job(got.job_id)
        result = self.pool.cycle(REPO, self.now + 5)
        self.assertEqual(result["reaped"], [])
        self.assertEqual(len(result["refused"]), 1)
        self.assertEqual(result["refused"][0]["path"], str(tree))
        # The quarantine's record stands: the taken row
        # spent. And the cycle's prepare stands the pool
        # back up — a fresh verified tree at the freed path,
        # its prepped row beside the spent one.
        states = [r[2] for r in self._queue_rows()
                  if r[1] == str(tree)]
        self.assertEqual(states, ["spent", "prepped"])
        self.assertTrue(tree.is_dir())
        out = _git("status", "--porcelain", cwd=tree)
        self.assertEqual(out.stdout.strip(), "")
        standing = self.pool.state(REPO)
        self.assertEqual(
            len([r for r in standing
                 if r["state"] == "prepped"]), 2)

if __name__ == "__main__":
    unittest.main()


class DomainPoolCycleBoundaryTests(DomainPoolWorld):
    """The cycle's transaction boundary (GR #2048): the
    commit at the cycle's end closes the transaction
    its tail read leaves standing."""

    def test_a_cycle_closes_the_transaction_it_leaves_standing(self):
        # The fill's session, after a cycle, stands in
        # no transaction — so an exclusive ask on the
        # queue (the schema adoption's form) is granted
        # while the pool idles between cycles, instead
        # of starving behind the tail read for the
        # runner's whole interval, the standing holder
        # of the 2026-12-28 adoption lock train.
        import psycopg
        from psycopg.pq import TransactionStatus

        self.pool.cycle(REPO, self.now)
        self.assertEqual(
            self.db.info.transaction_status,
            TransactionStatus.IDLE)
        probe = psycopg.connect(self.dsn)
        try:
            probe.execute("SET lock_timeout = '1500ms'")
            probe.execute(
                "LOCK TABLE worktree_queue"
                " IN ACCESS EXCLUSIVE MODE")
            probe.rollback()
        finally:
            probe.close()
