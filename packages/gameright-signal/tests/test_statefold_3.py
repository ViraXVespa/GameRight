from __future__ import annotations
from statefoldkit import *  # noqa: F401,F403
import unittest
from gameright.signal import statefold  # noqa: E402
from statefoldkit import NOW, ev, record


class PatchTests(unittest.TestCase):
    def test_a_patch_carries_the_changed_subject_and_the_removal(self):
        first = [
            ev("worker.started", NOW - 600, worker="w1",
               sub_contact="GameRight desk",
               refs={"issue_ref": "GameRight#1260"}),
            ev("worker.started", NOW - 500, worker="w2",
               sub_contact="GameRight desk",
               refs={"issue_ref": "GameRight#1261"}),
        ]
        second = first + [
            ev("worker.finished", NOW - 100, worker="w1",
               sub_contact="GameRight desk",
               refs={"issue_ref": "GameRight#1260"}),
        ]
        old = record(first)
        new = record(second)
        subjects, removals = statefold.diff_records(old, new)
        self.assertIn("GameRight desk|w1", subjects["workers"])
        self.assertFalse(subjects["workers"]["GameRight desk|w1"]["open"])
        self.assertNotIn("GameRight desk|w2",
                         subjects.get("workers", {}))
        self.assertEqual(removals, {})

    def test_an_unchanged_record_diffs_empty(self):
        events = [
            ev("worker.started", NOW - 600, worker="w1",
               sub_contact="GameRight desk",
               refs={"issue_ref": "GameRight#1260"}),
        ]
        subjects, removals = statefold.diff_records(
            record(events), record(events))
        self.assertEqual(subjects, {})
        self.assertEqual(removals, {})

    def test_a_patch_bounds_the_triggers_evidence_to_the_latest(self):
        # GR #1497: the patch's triggers leg carries the
        # latest tracked firing per trigger and repo — the
        # only firing the page's fold reads — never the
        # window's firing history. A delta of one firing over
        # a history of hundreds patches the bounded set, so
        # the answer's size is the movement's, not the
        # window's. The history stands in failed firings —
        # the tracked population (GR #1728).
        history = [
            ev("trigger.fired", NOW - 5000 + i * 10,
               repo="ViraXVespa/GameRight",
               refs={"trigger": "wiring-consumer",
                     "outcome": "failed", "detail": ""})
            for i in range(200)
        ] + [
            ev("trigger.fired", NOW - 4000 + i * 10,
               repo="ViraXVespa/DepthDriver",
               refs={"trigger": "wiring-consumer",
                     "outcome": "failed", "detail": ""})
            for i in range(50)
        ] + [
            ev("trigger.fired", NOW - 3000 + i * 10,
               repo="ViraXVespa/GameRight",
               refs={"trigger": "router-listen",
                     "outcome": "refused", "detail": ""})
            for i in range(50)
        ]
        old = record(history)
        self.assertEqual(len(old["triggers"]["fired"]), 300)
        new = record(history + [
            ev("trigger.fired", NOW - 100,
               repo="ViraXVespa/GameRight",
               refs={"trigger": "wiring-consumer",
                     "outcome": "failed", "detail": "the delta"}),
        ])
        subjects, removals = statefold.diff_records(old, new)
        self.assertEqual(removals, {})
        fired = subjects["triggers"]["fired"]
        # Three (trigger, repo) slots stand in the history;
        # the patch carries the latest of each, no more.
        self.assertEqual(len(fired), 3)
        latest = {f["key"]: f for f in fired
                  if f["repo"] == "ViraXVespa/GameRight"}
        self.assertEqual(latest["wiring-consumer"]["at"], NOW - 100)
        self.assertEqual(latest["wiring-consumer"]["detail"],
                         "the delta")
        self.assertEqual(latest["router-listen"]["at"],
                         NOW - 3000 + 49 * 10)
        # The bounded form is the full record's own latest
        # set: what the page reads after the patch is what
        # it would read from the record itself.
        self.assertEqual(
            fired, statefold.bounded_triggers(new["triggers"])
            ["fired"])


class AutomaticPresenceTests(unittest.TestCase):
    """GR #1323: presence is automatic — chain activity
    under a desk key no provisioning ever named stands
    present in the record whole: the desk in the desk set,
    its workers counted, the bounded first paint carrying
    both. The Isekai specimen: a desk that was never
    provisioned, present from its activity alone. GR #1436
    carries the standing further: the desk stands in the
    record before any activity, as one of the declared
    population, and the counts' desk figure is the
    population."""

    EVENTS = [
        ev("worker.started", NOW - 600, worker="w-isekai-1",
           sub_contact="Isekai", refs={}),
        ev("worker.activity", NOW - 300, worker="w-isekai-1",
           sub_contact="Isekai", refs={}),
        ev("worker.started", NOW - 500, worker="w-gr-1",
           sub_contact="GameRight desk",
           refs={"issue_ref": "GameRight#1323"}),
    ]

    def test_the_never_provisioned_desk_stands_present(self):
        rec = record(self.EVENTS)
        self.assertIn("Isekai", rec["desks"])
        self.assertEqual(rec["desks"]["Isekai"]["workers"],
                         ["Isekai|w-isekai-1"])
        worker = rec["workers"]["Isekai|w-isekai-1"]
        self.assertTrue(worker["open"])
        self.assertEqual(worker["desk"], "Isekai")
        # The population, plus this journal's second desk
        # standing on its worker's lifecycle: the fixture
        # stamp "GameRight desk" is a name outside the
        # population (GR #1436's composition with #1323).
        self.assertEqual(rec["counts"]["desks"],
                         len(statefold.HOUSE_DESKS) + 1)
        self.assertEqual(rec["counts"]["workers"], 2)

    def test_the_bounded_record_carries_the_new_desk(self):
        bounded = statefold.bounded_record(record(self.EVENTS))
        self.assertIn("Isekai", bounded["desks"])
        self.assertIn("Isekai|w-isekai-1", bounded["workers"])


class FacepalmFoldTests(unittest.TestCase):
    """GR #1377, retired by GR #1566: the facepalm kind is
    gone from the chain — no deriver builds it, no reader
    lands it, no page carries it — but the standing
    journal's record carries its past events, and they
    remain the principal's act, not movement of any item:
    the fold skips them whole, as it skips a direction —
    they name no desk into standing, hold no worker, and
    move no desk's last movement. These specimens judge
    the record's reading rule, the one facepalm form that
    stands after the retirement."""

    FACEPALM = None  # built per test (the helper keys on fields)

    def _facepalm(self, at):
        return ev("principal.facepalm", at, provenance="observed",
                  ingress="orchestrator", sub_contact="GameRight",
                  refs={"chat": "chat-1", "message": "msg-1",
                        "form": "reaction"},
                  summary="The Author 🤦 in GameRight")

    def test_a_facepalm_alone_stands_nowhere_in_the_record(self):
        rec = record([self._facepalm(NOW - 60)])
        self.assertEqual(rec["workers"], {})
        self.assertEqual(rec["items"], {})
        # The record's desks are the declared population
        # (GR #1436), standing by existence before any
        # event: the facepalm names none into standing,
        # holds no worker under any, and moves no desk's
        # last movement — every desk stands empty and
        # unmoved, and the counts' worker figures are 0.
        self.assertEqual(set(rec["desks"]),
                         set(statefold.HOUSE_DESKS))
        for desk in rec["desks"].values():
            self.assertEqual(desk["workers"], [])
            self.assertIsNone(desk["last"])
        self.assertEqual(rec["counts"],
                         {"desks": len(statefold.HOUSE_DESKS),
                          "workers": 0, "jobHolders": 0,
                          "workersFlagStopped": 0,
                          "workersStale": 0})

    def test_a_facepalm_moves_no_standing_desk(self):
        started = ev("worker.started", NOW - 600, worker="w1",
                     sub_contact="GameRight desk",
                     refs={"issue_ref": "GameRight#1260"})
        base = record([started])
        with_fp = record([started, self._facepalm(NOW - 60)])
        self.assertEqual(with_fp["desks"], base["desks"])
        self.assertEqual(with_fp["counts"], base["counts"])
