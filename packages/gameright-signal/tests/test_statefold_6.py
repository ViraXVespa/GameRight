from __future__ import annotations
from statefoldkit import *  # noqa: F401,F403
import unittest
from statefoldkit import NOW, ev, record


class ReconciliationFoldTests(unittest.TestCase):
    """The chain-derivation census's cures in the fold
    (GR #1539–#1542): the figures derive from their
    primaries, not from event residue."""

    def test_a_holder_falls_the_act_its_job_closes(self):
        # GR #1540: the holder's standing reads the channel's
        # jobs map — a job the queue's events hold finished
        # confers no holder, however its item's latest reads.
        refs = {"job_id": "job-1", "feeder_entry": "entry-1",
                "job_title": "Job One"}
        standing = record([
            ev("gpu.job_queued", NOW - 600, worker="queue-actor",
               sub_contact="DepthDriver", refs=dict(refs)),
            ev("gpu.job_started", NOW - 500, worker="queue-actor",
               sub_contact="DepthDriver", refs=dict(refs)),
        ])
        self.assertEqual(standing["counts"]["jobHolders"], 1)
        closed = record([
            ev("gpu.job_queued", NOW - 600, worker="queue-actor",
               sub_contact="DepthDriver", refs=dict(refs)),
            ev("gpu.job_started", NOW - 500, worker="queue-actor",
               sub_contact="DepthDriver", refs=dict(refs)),
            ev("gpu.job_finished", NOW - 400, worker="queue-actor",
               sub_contact="DepthDriver", refs=dict(refs)),
        ])
        self.assertEqual(closed["counts"]["jobHolders"], 0)
        holder = closed["workers"]["DepthDriver|queue-actor"]
        self.assertFalse(holder["open"])
        self.assertFalse(holder["jobHolder"])

    def test_a_board_closed_item_confers_no_standing(self):
        # GR #1539: a lifecycle standing on an item the board
        # has closed is residue, not work in hand.
        rec = record([
            ev("worker.started", NOW - 600, worker="w1",
               sub_contact="GameRight desk",
               refs={"issue_ref": "GameRight#1539"}),
            ev("issue.closed", NOW - 500,
               repo="ViraXVespa/GameRight", refs={"issue": 1539}),
        ])
        worker = rec["workers"]["GameRight desk|w1"]
        self.assertFalse(worker["open"])
        self.assertEqual(rec["counts"]["workers"], 0)

    def test_stale_follows_the_runtime_record(self):
        # GR #1539: the stale figure derives from the
        # runtime's standing — a seat the runtime still holds
        # (its record seen, no death derived) does not age
        # out on silence; a seat the runtime has pronounced
        # dead ages at once.
        def build(extra):
            return record([
                ev("worker.started", NOW - 10000, worker="w1",
                   sub_contact="GameRight desk",
                   refs={"issue_ref": "GameRight#1539"}),
                *extra,
                ev("worker.started", NOW - 10, worker="w2",
                   sub_contact="GameRight desk",
                   refs={"issue_ref": "GameRight#1540"}),
            ])

        seen = build([
            ev("worker.activity", NOW - 9000, worker="w1",
               sub_contact="GameRight desk", ingress="runtime"),
        ])
        w1 = seen["workers"]["GameRight desk|w1"]
        self.assertTrue(w1["runtimeSeen"])
        self.assertFalse(w1["stale"])
        dead = build([
            ev("worker.heartbeat_missed", NOW - 8900, worker="w1",
               sub_contact="GameRight desk", ingress="runtime"),
        ])
        w1 = dead["workers"]["GameRight desk|w1"]
        self.assertTrue(w1["runtimeDead"])
        self.assertTrue(w1["stale"])
        self.assertEqual(dead["counts"]["workersStale"], 1)

    def test_the_tenant_reads_the_queue_reads_standing(self):
        # GR #1541: a retracted job holds no tenancy, and
        # while the latest queue read stands unreadable the
        # channel's tenant is unknown — no tenant, no staged
        # set, and neither rest nor held claimed.
        refs = {"job_id": "job-1", "feeder_entry": "entry-1",
                "job_title": "Job One"}
        retracted = record([
            ev("gpu.job_queued", NOW - 600, refs=dict(refs)),
            ev("gpu.job_started", NOW - 500, refs=dict(refs)),
            ev("gpu.job_retracted", NOW - 400, refs=dict(refs)),
        ])
        self.assertIsNone(retracted["gpu"]["tenant"])
        self.assertEqual(
            retracted["gpu"]["jobs"]["entry-1"]["status"], "retracted")
        unreadable = record([
            ev("gpu.job_queued", NOW - 600, refs=dict(refs)),
            ev("gpu.job_started", NOW - 500, refs=dict(refs)),
            ev("gpu.queue_unreadable", NOW - 400,
               summary="GPU queue unreadable: ssh failed"),
        ])
        gpu = unreadable["gpu"]
        self.assertIsNone(gpu["tenant"])
        self.assertEqual(gpu["staged"], [])
        self.assertFalse(gpu["rest"])
        self.assertFalse(gpu["held"])
        self.assertEqual(gpu["queueRead"]["state"], "unreadable")
        recovered = record([
            ev("gpu.job_queued", NOW - 600, refs=dict(refs)),
            ev("gpu.job_started", NOW - 500, refs=dict(refs)),
            ev("gpu.queue_unreadable", NOW - 400,
               summary="GPU queue unreadable: ssh failed"),
            ev("gpu.queue_readable", NOW - 300,
               summary="GPU queue readable: the read recovered"),
        ])
        self.assertEqual(recovered["gpu"]["tenant"], "entry-1")
        self.assertEqual(
            recovered["gpu"]["queueRead"]["state"], "readable")
