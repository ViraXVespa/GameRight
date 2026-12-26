from __future__ import annotations
from statefoldkit import *  # noqa: F401,F403
import unittest
from gameright.signal import statefold  # noqa: E402
from statefoldkit import NOW, ev, record


class DeskPopulationTests(unittest.TestCase):
    """GR #1436: the record's desks are the house's
    declared population — every desk of the house stands,
    working or not; a name the population does not carry
    stands only on a lifecycle-carrying worker (GR #1323's
    automatic presence), and machinery and specimen names
    key no desk; the counts' desk figure is the record's
    desk set, and the series reads the population at
    every point."""

    def test_the_population_stands_before_any_activity(self):
        rec = record([])
        self.assertEqual(set(rec["desks"]),
                         set(statefold.HOUSE_DESKS))
        self.assertEqual(rec["counts"]["desks"],
                         len(statefold.HOUSE_DESKS))
        for desk in rec["desks"].values():
            self.assertEqual(desk["workers"], [])
            self.assertIsNone(desk["last"])
            self.assertEqual(desk["style"],
                             statefold.desk_style(desk["name"]))

    def test_a_name_carried_by_no_lifecycle_keys_no_desk(self):
        rec = record([
            # A specimen's name, carried by an item alone:
            # no worker, no lifecycle.
            ev("issue.opened", NOW - 600,
               sub_contact="Specimen Desk",
               refs={"issue_ref": "GameRight#1"}),
            # Machinery: a job holder's standing, the
            # queue adapter's form — a job item and no
            # lifecycle.
            ev("job.started", NOW - 500, worker="poller-actor",
               sub_contact="queue-poller",
               refs={"job_id": "job-1",
                     "job_title": "the sizes sweep",
                     "issue": "DepthDriver#2340"}),
        ])
        self.assertEqual(set(rec["desks"]),
                         set(statefold.HOUSE_DESKS))
        # The machinery worker stands in the record whole,
        # under its own name, in no desk's list — and the
        # holder figure still reads it.
        holder = rec["workers"]["queue-poller|poller-actor"]
        self.assertTrue(holder["open"])
        self.assertTrue(holder["jobHolder"])
        for desk in rec["desks"].values():
            self.assertNotIn("queue-poller|poller-actor",
                             desk["workers"])
        self.assertEqual(rec["counts"]["workers"], 0)
        self.assertEqual(rec["counts"]["jobHolders"], 1)
        self.assertEqual(rec["counts"]["desks"],
                         len(statefold.HOUSE_DESKS))

    def test_a_foreign_desk_stands_on_its_workers_lifecycles(self):
        # GR #1323's automatic presence, composed with the
        # population: a foreign desk present from its
        # activity — its worker carries a lifecycle, so
        # the desk stands beside the population.
        rec = record([
            ev("worker.started", NOW - 600, worker="grok-w1",
               sub_contact="Grok", refs={}),
        ])
        self.assertIn("Grok", rec["desks"])
        self.assertEqual(rec["desks"]["Grok"]["workers"],
                         ["Grok|grok-w1"])
        self.assertEqual(rec["counts"]["desks"],
                         len(statefold.HOUSE_DESKS) + 1)
        self.assertEqual(rec["counts"]["workers"], 1)

    def test_a_desk_whose_last_worker_finishes_stands(self):
        rec = record([
            ev("worker.started", NOW - 600, worker="w-cutter-1",
               sub_contact="Cutter", refs={}),
            ev("worker.finished", NOW - 300, worker="w-cutter-1",
               sub_contact="Cutter", refs={}),
        ])
        self.assertIn("Cutter", rec["desks"])
        self.assertEqual(rec["desks"]["Cutter"]["workers"],
                         ["Cutter|w-cutter-1"])
        self.assertFalse(rec["workers"]["Cutter|w-cutter-1"]["open"])
        self.assertEqual(rec["counts"]["desks"],
                         len(statefold.HOUSE_DESKS))
        self.assertEqual(rec["counts"]["workers"], 0)

    def test_the_series_reads_the_population_at_every_point(self):
        rec = record([
            ev("worker.started", NOW - 300, worker="w-gr-1",
               sub_contact="GameRight", refs={}),
        ])
        for pt in rec["series"]["pts"]:
            self.assertEqual(pt["desks"],
                             len(statefold.HOUSE_DESKS))

    def test_the_bounded_record_carries_the_population(self):
        bounded = statefold.bounded_record(record([]))
        self.assertEqual(set(bounded["desks"]),
                         set(statefold.HOUSE_DESKS))


class CountKindTests(unittest.TestCase):
    """GR #1365 (its count half, folded into GR #1354's
    build): the header's worker count is the desk-worker
    open set alone. A standing that comes only from queue
    jobs — the queue adapter carries the job's submitter
    as its worker: the feeder, a machinery job, a seat's
    spill — is a job holder's, kept distinct in the record
    so no consumer re-folds the two sets."""

    EVENTS = [
        ev("worker.started", NOW - 600, worker="w1",
           sub_contact="GameRight desk",
           refs={"issue_ref": "GameRight#1260"}),
        ev("job.started", NOW - 500, worker="gpu-feeder",
           sub_contact="DepthDriver HQ",
           refs={"job_id": "job-1", "job_title": "the harvest",
                 "issue": "DepthDriver#2340"}),
    ]

    def test_a_job_only_standing_is_a_job_holder_not_a_worker(self):
        full = record(self.EVENTS)
        feeder = full["workers"]["DepthDriver|gpu-feeder"]
        self.assertTrue(feeder["open"])
        self.assertTrue(feeder["jobHolder"])
        seat = full["workers"]["GameRight desk|w1"]
        self.assertTrue(seat["open"])
        self.assertFalse(seat["jobHolder"])
        self.assertEqual(full["counts"]["workers"], 1)
        self.assertEqual(full["counts"]["jobHolders"], 1)

    def test_a_finished_job_releases_the_holder(self):
        events = self.EVENTS + [
            ev("job.finished", NOW - 100, worker="gpu-feeder",
               sub_contact="DepthDriver HQ",
               refs={"job_id": "job-1"}),
        ]
        full = record(events)
        self.assertEqual(full["counts"]["workers"], 1)
        self.assertEqual(full["counts"]["jobHolders"], 0)

    def test_the_series_counts_desk_workers_alone(self):
        ordered = statefold.order_events(
            [(i + 1, e) for i, e in enumerate(self.EVENTS)])
        counts = statefold.point_counts(ordered, NOW * 1000)
        self.assertEqual(counts["workers"], 1)


class ServedShapeTests(unittest.TestCase):
    def test_the_served_event_derives_its_line(self):
        event = ev("worker.started", NOW - 60, worker="w1",
                   sub_contact="GameRight desk",
                   refs={"issue_ref": "GameRight#1260"},
                   line="Building the state feed")
        served = statefold.served_event(event, 3)
        self.assertEqual(served["line"], "Building the state feed")
        self.assertEqual(served["line_source"], "authored")
        self.assertEqual(served["seq"], 3)

    def test_a_lineless_event_carries_no_line_fields(self):
        event = ev("worker.started", NOW - 60, worker="w1",
                   sub_contact="GameRight desk",
                   refs={"issue_ref": "GameRight#1260"})
        served = statefold.served_event(event, 3)
        self.assertNotIn("line", served)
        self.assertNotIn("label", served)
