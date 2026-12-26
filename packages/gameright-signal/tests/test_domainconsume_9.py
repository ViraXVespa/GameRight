from __future__ import annotations
from domainconsumekit import *  # noqa: F401,F403
import unittest


class DomainRefillPostgres_part5:
    def test_a_discharge_wake_stands_without_its_desks_occasion(self):
        # The discharged grouping stands in a
        # repository no relation of this desk names:
        # the cycle answers this desk's finish, and the
        # wake is not disposed against a read that did
        # not happen at its own desk.
        self._entry()
        worker = self._seat("gr-worker")
        done = self._issue(1875, state="closed")
        self._claimless_job(worker, done)
        self._seat("gr-waiting")
        self._grouping(1923, [1876])
        self._tree("wt-1")
        other_repo = self.db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'Elsewhere') RETURNING id"
        ).fetchone()[0]
        self.db.commit()
        umbrella, _members = self._grouping(
            1924, [1877], repo=other_repo)
        wake_id = self._discharge_wake(umbrella, 1924, repo=other_repo)
        consumer = self._consumer()
        self._finish("gr-worker")
        result = self._wake(consumer)
        self.assertEqual(len(result.refilled), 1)
        self.assertEqual(result.discharges, [])
        self.assertEqual(self._wake_row(wake_id), (None, ""))


if __name__ == "__main__":
    unittest.main()
