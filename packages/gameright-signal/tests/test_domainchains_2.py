from __future__ import annotations
from domainchainformkit import *  # noqa: F401,F403
import unittest
from gameright.signal import domainchains  # noqa: E402
from domainchainformkit import REPO


class DomainChainsPostgres_part2:
    def test_the_tables_and_their_twins_stand(self):
        names = {
            row[0] for row in self.db.execute(
                "SELECT table_name FROM information_schema.tables"
                " WHERE table_schema = 'public'").fetchall()
        }
        for table in ("chains", "chain_legs", "chain_joints",
                      "chains_history", "chain_legs_history",
                      "chain_joints_history"):
            self.assertIn(table, names)
        # The joint kinds' closed set stands at the
        # database, not only in the statement's judge.
        self._stand(self._composition(
            legs=[(1, "one course", "the only leg", [])]))
        with self.assertRaises(Exception):
            self.db.execute(
                "INSERT INTO chain_joints"
                " (chain_id, from_position, to_position, kind)"
                " SELECT id, 1, 1, 'sideways' FROM chains")
        self.db.rollback()
        # A leg's refs stand as an array or not at all.
        with self.assertRaises(Exception):
            self.db.execute(
                "INSERT INTO chain_legs"
                " (chain_id, position, name, refs)"
                " SELECT id, 9, 'bad refs', '{}'::jsonb FROM chains")
        self.db.rollback()

    def test_stand_is_idempotent_and_reads_back(self):
        comp = self._three_leg_world()
        first = self._stand(comp)
        self.assertEqual(first["chain_act"], "stood")
        self.assertEqual(
            [a["act"] for a in first["legs"]], ["stood"] * 3)
        self.assertEqual(
            [a["act"] for a in first["joints"]], ["stood"] * 2)
        standing = first["standing"]
        self.assertEqual(standing["name"], "the specimen chain")
        self.assertEqual(standing["state"], "in-course")
        again = self._stand(comp)
        self.assertEqual(again["chain_act"], "already-standing")
        self.assertEqual(
            [a["act"] for a in again["legs"]],
            ["already-standing"] * 3)
        self.assertEqual(
            [a["act"] for a in again["joints"]],
            ["already-standing"] * 2)
        count = self.db.execute(
            "SELECT count(*) FROM chains").fetchone()[0]
        self.assertEqual(count, 1)

    def test_an_amendment_updates_in_place_and_the_twin_carries_the_prior(self):
        comp = self._three_leg_world()
        self._stand(comp)
        amended = self._composition(
            legs=[
                (1, "the first course", "stands landed, restated",
                 [{"kind": "issue", "repo": REPO, "number": 101},
                  {"kind": "pull_request", "repo": REPO, "number": 201}]),
                (2, "the second course", "stands in course",
                 [{"kind": "issue", "repo": REPO, "number": 102}]),
            ],
            joints=[(1, 2, "sequence", "the first course's landing")],
            done="every leg landed, as amended")
        manifest = self._stand(amended)
        self.assertEqual(manifest["chain_act"], "updated")
        by_position = {a["position"]: a["act"] for a in manifest["legs"]}
        self.assertEqual(by_position[1], "updated")
        self.assertEqual(by_position[2], "already-standing")
        self.assertEqual(by_position[3], "removed")
        joint_acts = [a["act"] for a in manifest["joints"]]
        self.assertIn("removed", joint_acts)
        self.assertIn("already-standing", joint_acts)
        # The twins carry the prior versions: the
        # chain's first done condition and the dropped
        # leg stand in the history tables.
        prior_done = self.db.execute(
            "SELECT done_condition FROM chains_history").fetchall()
        self.assertIn(("every leg landed",),
                      [tuple(r) for r in prior_done])
        dropped = self.db.execute(
            "SELECT name FROM chain_legs_history"
            " WHERE position = 3").fetchall()
        self.assertEqual([r[0] for r in dropped], ["the third course"])
        standing = manifest["standing"]
        self.assertEqual(standing["legs_total"], 2)
        self.assertEqual(
            [leg["position"] for leg in standing["legs"]], [1, 2])

    def test_a_ref_to_a_repository_that_does_not_stand_refuses(self):
        comp = self._composition(legs=[
            (1, "a course elsewhere", "stands on another repo",
             [{"kind": "issue", "repo": "ViraXVespa/Nope",
               "number": 1}]),
        ])
        with self.assertRaises(domainchains.ChainRecordError) as caught:
            domainchains.stand_chain(self.db, comp)
        self.db.rollback()
        self.assertIn("ViraXVespa/Nope", str(caught.exception))
        count = self.db.execute(
            "SELECT count(*) FROM chains").fetchone()[0]
        self.assertEqual(count, 0)

    def test_the_statement_is_judged_before_it_is_written(self):
        base = {"name": "x", "desk": "GameRight",
                "done_condition": "done", "legs": [
                    {"position": 1, "name": "one", "refs": []}],
                "joints": []}
        bad_kind = dict(base, joints=[
            {"from_position": 1, "to_position": 1, "kind": "sideways"}])
        with self.assertRaises(domainchains.ChainRecordError):
            domainchains.composition_from(bad_kind)
        missing_leg = dict(base, joints=[
            {"from_position": 1, "to_position": 7, "kind": "sequence"}])
        with self.assertRaises(domainchains.ChainRecordError):
            domainchains.composition_from(missing_leg)
        doubled = dict(base, legs=[
            {"position": 1, "name": "one", "refs": []},
            {"position": 1, "name": "one again", "refs": []}])
        with self.assertRaises(domainchains.ChainRecordError):
            domainchains.composition_from(doubled)
        bad_ref = dict(base, legs=[
            {"position": 1, "name": "one", "refs": [
                {"kind": "card", "repo": REPO, "number": 1}]}])
        with self.assertRaises(domainchains.ChainRecordError):
            domainchains.composition_from(bad_ref)
        no_frame = dict(base, done_condition="")
        with self.assertRaises(domainchains.ChainRecordError):
            domainchains.composition_from(no_frame)
        with self.assertRaises(domainchains.ChainRecordError):
            domainchains.composition_from(["not", "an", "object"])
