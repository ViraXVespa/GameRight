from __future__ import annotations
from domainruntimekit import *  # noqa: F401,F403
import unittest
from domainruntimekit import CHILD, REPO, ROOT, T0


class DomainRuntimeIntakePostgres_part2:
    def test_a_terminal_row_takes_no_second_write(self):
        self._stage_family()
        self._open_seat()
        # The seat's own emission lands its finish in
        # the ordinary course.
        self.writer.worker_event({
            "type": "worker.finished", "worker": CHILD,
            "sub_contact": "GameRight", "occurred_at": T0 + 400,
            "refs": {"issue_ref": f"{REPO}#1882", "proof_ref": "PR #1"},
        })
        intake = self._intake()
        missed = self._missed_event()
        self.assertEqual(intake._land_death(missed), [])
        self.assertEqual(self._worker(), ("finished", None))
        self.assertEqual(self._wakes(), 0)

    def test_a_parked_seat_is_not_a_dead_one(self):
        self._stage_family()
        self._open_seat()
        # The relay park: an entry standing, the seat's
        # flag set on its row — parked by its own act.
        self.db.execute(
            "INSERT INTO relay_entries (from_worker_id, target_worker_id,"
            " message) VALUES ((SELECT id FROM workers WHERE name = %s),"
            " (SELECT id FROM workers WHERE name = %s), 'which door?')",
            (CHILD, ROOT))
        self.db.execute(
            "UPDATE workers SET direction_relay_id = "
            "(SELECT max(id) FROM relay_entries) WHERE name = %s",
            (CHILD,))
        self.db.commit()
        intake = self._intake()
        self.assertEqual(intake._land_death(self._missed_event()), [])
        self.assertEqual(self._worker()[0], "open")

    def test_no_row_stands_no_death_is_minted(self):
        intake = self._intake()
        self.assertEqual(intake._land_death(self._missed_event()), [])
        self.assertIsNone(self.db.execute(
            "SELECT 1 FROM workers WHERE name = %s",
            (CHILD,)).fetchone())


if __name__ == "__main__":
    unittest.main()
