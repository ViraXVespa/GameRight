from __future__ import annotations
from domainchainformkit import *  # noqa: F401,F403
from gameright.signal import domainchains, domainread  # noqa: E402


class DomainChainsPostgres_part3:
    def test_leg_states_derive_from_the_legs_own_records(self):
        self._stand(self._three_leg_world())
        chain = domainchains.read_chain(self.db, "the specimen chain")
        self.assertEqual(chain["state"], "in-course")
        self.assertEqual(chain["legs_total"], 3)
        self.assertEqual(chain["legs_landed"], 1)
        self.assertEqual(
            chain["current_leg"],
            {"position": 2, "name": "the second course"})
        legs = {leg["position"]: leg for leg in chain["legs"]}
        self.assertEqual(legs[1]["state"], "landed")
        self.assertEqual(
            {r["number"]: (r["standing"], r["terminal"])
             for r in legs[1]["refs"]},
            {101: ("closed", True), 201: ("merged", True)})
        self.assertEqual(legs[2]["state"], "in-course")
        self.assertEqual(legs[2]["refs"][0]["standing"], "open")
        self.assertEqual(legs[3]["state"], "unstarted")
        joints = {(j["from_position"], j["to_position"], j["kind"])
                  for j in chain["joints"]}
        self.assertEqual(
            joints, {(1, 2, "sequence"), (1, 3, "proof")})

    def test_a_chain_reads_clear_when_every_leg_stands_landed(self):
        self._issue(101, state="closed")
        self._pr(201, state="closed")
        self.db.commit()
        comp = self._composition(
            legs=[
                (1, "the only course", "stands landed",
                 [self._ref("issue", 101),
                  self._ref("pull_request", 201)]),
            ], name="the finished chain")
        self._stand(comp)
        chain = domainchains.read_chain(self.db, "the finished chain")
        self.assertEqual(chain["state"], "clear")
        self.assertEqual(chain["legs_landed"], chain["legs_total"])
        self.assertIsNone(chain["current_leg"])

    def test_an_unresolved_ref_stands_named_never_landed(self):
        comp = self._composition(legs=[
            (1, "a course not yet in the layer", "its work stands elsewhere",
             [self._ref("issue", 999)]),
            (2, "a course with no records", "nothing stands yet", []),
        ], name="the unstarted chain")
        self._stand(comp)
        chain = domainchains.read_chain(self.db, "the unstarted chain")
        self.assertEqual(chain["state"], "unstarted")
        self.assertEqual(
            chain["current_leg"],
            {"position": 1, "name": "a course not yet in the layer"})
        legs = {leg["position"]: leg for leg in chain["legs"]}
        self.assertEqual(legs[1]["state"], "unstarted")
        self.assertEqual(legs[1]["refs"][0]["standing"], "unresolved")
        self.assertFalse(legs[1]["refs"][0]["terminal"])
        self.assertEqual(legs[2]["state"], "unstarted")
        self.assertEqual(legs[2]["refs"], [])

    def test_the_summaries_carry_every_chain(self):
        self._stand(self._three_leg_world())
        self._stand(self._composition(
            legs=[(1, "one course", "unstarted", [])],
            name="another chain"))
        summaries = domainchains.read_summaries(self.db)
        self.assertEqual(
            {s["name"]: s["state"] for s in summaries},
            {"another chain": "unstarted",
             "the specimen chain": "in-course"})
        self.assertIsNone(
            domainchains.read_chain(self.db, "no such chain"))

    def test_the_composed_document_carries_the_chain(self):
        import psycopg

        self._stand(self._three_leg_world())
        refresher = psycopg.connect(self.dsn, autocommit=True)
        try:
            record = domainread.refresh_presentation(
                refresher, ["chains", "chain_legs", "chain_joints"])
            self.assertEqual(record["deferred"], [])
        finally:
            refresher.close()
        panel = domainread.read_panel(self.db, "chains")
        self.assertEqual([c["name"] for c in panel],
                         ["the specimen chain"])
        drawn = domainread.read_state(self.db)
        chains = drawn["state"]["chains"]
        self.assertEqual(len(chains), 1)
        self.assertEqual(chains[0]["state"], "in-course")
        self.assertEqual(
            chains[0]["current_leg"],
            {"position": 2, "name": "the second course"})
        self.assertEqual(
            [leg["state"] for leg in chains[0]["legs"]],
            ["landed", "in-course", "unstarted"])
