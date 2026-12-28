from __future__ import annotations
from gameright.signal.domainwrite import (  # noqa: E402,F401
    verification_crank, verification_pools)


class VerificationSweepsCrank:
    """GR #1579 slice 3's crank specimens, standing
    as a part of the suite in test_domainverify_3.py
    (the consume suites' part form): the pool's
    members grouped by the door their faces derive
    from the layer's held facts, each judged by its
    door's newest regression record since its entry.
    The part's methods run on the main class's
    standing fixtures and seeds."""

    # -- the crank --

    def test_clean_record_since_entry_passes_the_member(self):
        self._seed_map()
        self._seed_issue(
            labels=("verify:programmatic",),
            body="Row (predicted): signal-core\n")
        self._merge(body="Closes #1579")
        self._record(verdict="clean")
        self._declare({"programmatic": 60})
        row = verification_crank.crank_pool(self.db, "programmatic")
        self.db.commit()
        self.assertEqual(
            (row[4], row[5], row[6], row[7], row[8]),
            (1, 1, 0, 0, 0))
        self.assertEqual(row[9]["signal"]["passed"], 1)
        self.assertEqual(self._standing(1579), "verified")
        self.assertEqual(
            verification_pools.pools(self.db, self._repo_id()), [])

    def test_regressed_record_since_entry_returns_the_member(self):
        self._seed_map()
        self._seed_issue(body="Row (predicted): signal-core\n")
        self._merge(body="Closes #1579")
        self._record(verdict="regressed")
        self._declare({"unsorted": 60})
        row = verification_crank.crank_pool(self.db, "unsorted")
        self.db.commit()
        self.assertEqual((row[5], row[6]), (0, 1))
        self.assertEqual(self._standing(1579), "returned")
        entry = self._one(
            "SELECT outcome_by FROM issue_verifications"
            " WHERE outcome = 'failed'")
        self.assertEqual(entry[0], "verification-sweep")

    def test_silent_door_leaves_the_member_standing(self):
        self._seed_map()
        self._seed_issue(body="Row (predicted): signal-core\n")
        self._merge(body="Closes #1579")
        self._declare({"unsorted": 60})
        row = verification_crank.crank_pool(self.db, "unsorted")
        self.db.commit()
        self.assertEqual(
            (row[4], row[5], row[6], row[7]), (1, 0, 0, 1))
        self.assertEqual(self._standing(1579), "in-verification")

    def test_record_older_than_the_entry_does_not_judge(self):
        self._seed_map()
        self._seed_issue(body="Row (predicted): signal-core\n")
        self._record(verdict="regressed")
        self._merge(body="Closes #1579")
        self._declare({"unsorted": 60})
        row = verification_crank.crank_pool(self.db, "unsorted")
        self.db.commit()
        self.assertEqual((row[6], row[7]), (0, 1))
        self.assertEqual(self._standing(1579), "in-verification")

    def test_newest_record_since_entry_judges(self):
        self._seed_map()
        self._seed_issue(body="Row (predicted): signal-core\n")
        self._merge(body="Closes #1579")
        self._record(verdict="regressed")
        self._record(verdict="clean")
        self._declare({"unsorted": 60})
        row = verification_crank.crank_pool(self.db, "unsorted")
        self.db.commit()
        self.assertEqual((row[5], row[6]), (1, 0))
        self.assertEqual(self._standing(1579), "verified")

    def test_door_named_outright_on_the_face_resolves(self):
        self._seed_map()
        self._seed_issue(body="Row: none — door:signal\n")
        self._merge(body="Closes #1579")
        self._record(verdict="clean")
        self._declare({"unsorted": 60})
        row = verification_crank.crank_pool(self.db, "unsorted")
        self.db.commit()
        self.assertEqual((row[5], row[8]), (1, 0))
        self.assertEqual(self._standing(1579), "verified")

    def test_unread_doors_leave_members_standing_counted(self):
        # No map stands in the layer for the repo,
        # and the second member's face carries no
        # derivation record at all: both stand
        # unread, neither is judged.
        self._seed_issue(1579, body="Row (predicted): signal-core\n")
        self._seed_issue(1580, body="plain prose, no record\n")
        self._merge(body="Closes #1579\nCloses #1580")
        self._record(verdict="regressed")
        self._declare({"unsorted": 60})
        row = verification_crank.crank_pool(self.db, "unsorted")
        self.db.commit()
        self.assertEqual(
            (row[4], row[5], row[6], row[7], row[8]),
            (2, 0, 0, 0, 2))
        self.assertEqual(self._standing(1579), "in-verification")
        self.assertEqual(self._standing(1580), "in-verification")

    def test_partial_entry_passes_on_its_remainder(self):
        self._seed_map()
        self._seed_issue(
            labels=("verify:human",),
            body="Row (predicted): signal-core\n")
        self._merge(body="Partial: #1579 — the rest stands staged")
        self._record(verdict="clean")
        self._declare({"human": 60})
        verification_crank.crank_pool(self.db, "human")
        self.db.commit()
        self.assertEqual(
            self._standing(1579), "partially-verified")
