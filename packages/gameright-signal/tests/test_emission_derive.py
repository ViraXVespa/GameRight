"""The intake's single conversion point (issue #1577):
``derive_emission`` — every standing shape of an emission
record deriving through the shipped derivers, and every
record in no standing shape refused in plain words.

The seam this cures: the deployment poller's intake read
only the flat contract (the deployment-local emit form's
shape), so every record the shipped wrapper wrote — the
nested shape, ``act`` over the worker's own record dict —
died at the intake on a missing ``kind``, silently, the
cursor saved past it. The two verbatim records below are
the filing's own specimens, read from the deployment's
emissions file: the nested one dropped, the flat one
carried. Both derive here; the nested one's derived event
is the same event the adapter's own file intake derives
from the same record — one conversion, two doors, one key.
"""

from __future__ import annotations

import json
import unittest

from gameright.signal.envelope import DIRECTED_TYPE
from gameright.signal.runtimeadapter import (
    EmissionRefused,
    RuntimeAdapter,
    derive_emission,
)

NOW = 1797790000.0

# The filing's verbatim nested specimen (the deployment's
# emissions file, byte offset 110385): a DepthDriver seat's
# started record, dropped at the intake as it stood.
NESTED_STARTED = {
    "act": "started",
    "proof_ref": "",
    "worker": {
        "door": "",
        "finished_at": None,
        "heartbeat_interval": 900.0,
        "issue_ref": "DepthDriver#2599",
        "label": "DD #2599 detachment re-home build",
        "last_heartbeat": 1797750937.4028566,
        "line": "Building the deterministic detachment check, "
                "retiring the VL pass to advisory.",
        "parent": "",
        "phase": "implement",
        "readonly": False,
        "started_at": 1797750937.4028566,
        "state": "running",
        "sub_contact": "DepthDriver",
        "worker_id": "dd-2599-detachment-rehome",
    },
}

# The filing's verbatim flat specimen (byte offset 100376):
# a GameRight seat's started record in the deployment-local
# emit form's contract, carried as it stood.
FLAT_STARTED = {
    "actor": "gameright",
    "desk": "GameRight",
    "door": "",
    "emitted_at": 1797730980.256024,
    "finished_at": None,
    "issue_ref": "GameRight#1309",
    "kind": "started",
    "label": "",
    "line": "Building the staffing consumer: failure and "
            "divergence wakes first",
    "phase": "",
    "proof_ref": "",
    "readonly": False,
    "started_at": 1797730980.256024,
    "worker": "6909ffe0",
}


class NestedConversionTests(unittest.TestCase):
    """The nested shape converts at the boundary."""

    def test_nested_started_derives_the_wrappers_event(self):
        desk, event = derive_emission(NESTED_STARTED, NOW)
        self.assertEqual(desk, "DepthDriver")
        self.assertEqual(event.type, "worker.started")
        self.assertEqual(event.worker, "dd-2599-detachment-rehome")
        self.assertEqual(event.sub_contact, "DepthDriver")
        self.assertEqual(
            event.dedupe_key,
            "worker.started|runtime:dd-2599-detachment-rehome"
            ":started:1797750937.403")
        self.assertEqual(event.line, NESTED_STARTED["worker"]["line"])
        self.assertEqual(event.label, "DD #2599 detachment re-home build")
        self.assertEqual(event.phase, "implement")
        self.assertEqual(event.refs["issue_ref"], "DepthDriver#2599")

    def test_nested_conversion_keys_identically_to_the_file_intake(self):
        """The poller's door and the adapter's own file intake
        derive the same movement from the same nested record —
        the journal's dedupe fires it once, however it arrived."""
        _, via_point = derive_emission(NESTED_STARTED, NOW)
        via_file = RuntimeAdapter()._event_from_emission(
            json.dumps(NESTED_STARTED), NOW)
        self.assertIsNotNone(via_file)
        self.assertEqual(via_point.dedupe_key, via_file.dedupe_key)

    def test_nested_finished_derives_with_its_proof(self):
        record = {
            "act": "finished",
            "proof_ref": "PR #1505",
            "worker": {
                **NESTED_STARTED["worker"],
                "state": "finished",
                "finished_at": 1797750763.7401059,
                "worker_id": "4ba34fdb",
                "issue_ref": "GameRight#1505",
            },
        }
        desk, event = derive_emission(record, NOW)
        self.assertEqual(desk, "DepthDriver")
        self.assertEqual(event.type, "worker.finished")
        self.assertEqual(
            event.dedupe_key,
            "worker.finished|runtime:4ba34fdb:finished:1797750763.740")
        self.assertEqual(event.refs["proof_ref"], "PR #1505")

    def test_nested_readonly_standing_rides_the_started_refs(self):
        record = {"act": "started", "proof_ref": "",
                  "worker": {**NESTED_STARTED["worker"], "readonly": True}}
        _, event = derive_emission(record, NOW)
        self.assertIs(event.refs["readonly"], True)


class FlatPassageTests(unittest.TestCase):
    """The flat shape passes as it stood."""

    def test_flat_started_derives_as_it_stood(self):
        desk, event = derive_emission(FLAT_STARTED, NOW)
        self.assertEqual(desk, "GameRight")
        self.assertEqual(event.type, "worker.started")
        self.assertEqual(event.worker, "6909ffe0")
        self.assertEqual(
            event.dedupe_key,
            "worker.started|runtime:6909ffe0:started:1797730980.256")
        self.assertEqual(event.line, FLAT_STARTED["line"])

    def test_flat_finished_stamps_from_its_finished_at(self):
        record = {**FLAT_STARTED, "kind": "finished",
                  "finished_at": 1797731000.5, "proof_ref": "PR #9"}
        desk, event = derive_emission(record, NOW)
        self.assertEqual(desk, "GameRight")
        self.assertEqual(event.type, "worker.finished")
        self.assertTrue(event.dedupe_key.endswith("finished:1797731000.500"))
        self.assertEqual(event.refs["proof_ref"], "PR #9")

    def test_flat_started_falls_back_to_the_emitted_stamp(self):
        record = {k: v for k, v in FLAT_STARTED.items() if k != "started_at"}
        _, event = derive_emission(record, NOW)
        self.assertTrue(event.dedupe_key.endswith("started:1797730980.256"))


class DirectedPassageTests(unittest.TestCase):
    """The directed shape still derives through its builder."""

    def test_directed_record_derives_through_the_direction_builder(self):
        record = {
            "actor": "gameright", "desk": "GameRight", "worker": "",
            "kind": "directed", "issue_ref": "GameRight#1082",
            "line": "Take the rename chain next",
            "emitted_at": 1797730980.256024,
        }
        desk, event = derive_emission(record, NOW)
        self.assertEqual(desk, "GameRight")
        self.assertEqual(event.type, DIRECTED_TYPE)
        self.assertEqual(
            event.dedupe_key,
            f"{DIRECTED_TYPE}|principal:directed:GameRight:1797730980.256")


class FlagPassageTests(unittest.TestCase):
    """The flag acts (issue #1693) derive through the same
    conversion point, in both shapes: the stop's species,
    act and tree ride the event's refs, the clearance's
    form rides its own, and each keys by its moment — the
    same event whichever door carries the record."""

    def nested_stop(self):
        return {"act": "flag-stopped", "proof_ref": "",
                "worker": dict(NESTED_STARTED["worker"]),
                "flag": {"species": "approval",
                         "act_blocked": "the push to origin",
                         "tree": "seat-1693-flag-signal"},
                "at": NOW - 60.0}

    def test_a_nested_stop_derives_the_flag_event(self):
        desk, event = derive_emission(self.nested_stop(), NOW)
        self.assertEqual(desk, "DepthDriver")
        self.assertEqual(event.type, "worker.flag_stopped")
        self.assertEqual(event.worker, "dd-2599-detachment-rehome")
        self.assertEqual(event.occurred_at, NOW - 60.0)
        self.assertEqual(event.refs["species"], "approval")
        self.assertEqual(event.refs["act_blocked"], "the push to origin")
        self.assertEqual(event.refs["tree"], "seat-1693-flag-signal")
        self.assertEqual(event.refs["issue_ref"], "DepthDriver#2599")
        self.assertEqual(
            event.source_key,
            "runtime:dd-2599-detachment-rehome:flag_stopped:"
            f"{NOW - 60.0:.3f}")

    def test_a_nested_clearance_derives_the_closing_event(self):
        record = {"act": "flag-cleared", "proof_ref": "",
                  "worker": dict(NESTED_STARTED["worker"]),
                  "flag": {"clearance": "author-word"},
                  "at": NOW - 30.0}
        desk, event = derive_emission(record, NOW)
        self.assertEqual(event.type, "worker.flag_cleared")
        self.assertEqual(event.refs["clearance"], "author-word")
        self.assertEqual(event.occurred_at, NOW - 30.0)

    def test_a_flat_stop_derives_as_it_stood(self):
        record = {"kind": "flag-stopped", "worker": "seat-1",
                  "desk": "GameRight", "issue_ref": "GameRight#1693",
                  "line": "Seat stopped on a review checkpoint",
                  "species": "review-checkpoint",
                  "act_blocked": "the opening reads",
                  "tree": "seat-1693-flag-signal",
                  "emitted_at": NOW - 45.0}
        desk, event = derive_emission(record, NOW)
        self.assertEqual(desk, "GameRight")
        self.assertEqual(event.type, "worker.flag_stopped")
        self.assertEqual(event.worker, "seat-1")
        self.assertEqual(event.occurred_at, NOW - 45.0)
        self.assertEqual(event.refs["species"], "review-checkpoint")
        self.assertEqual(event.refs["tree"], "seat-1693-flag-signal")

    def test_a_flat_clearance_derives_as_it_stood(self):
        record = {"kind": "flag-cleared", "worker": "seat-1",
                  "desk": "GameRight", "issue_ref": "GameRight#1693",
                  "line": "Cleared by a re-seating",
                  "clearance": "re-seat", "emitted_at": NOW - 15.0}
        _desk, event = derive_emission(record, NOW)
        self.assertEqual(event.type, "worker.flag_cleared")
        self.assertEqual(event.refs["clearance"], "re-seat")

    def test_a_stop_without_its_moment_is_refused(self):
        record = self.nested_stop()
        del record["at"]
        with self.assertRaisesRegex(EmissionRefused, "no moment"):
            derive_emission(record, NOW)

    def test_a_stop_without_its_flag_record_is_refused(self):
        record = self.nested_stop()
        del record["flag"]
        with self.assertRaisesRegex(EmissionRefused, "no flag record"):
            derive_emission(record, NOW)

    def test_a_stop_with_a_species_outside_the_pair_is_refused(self):
        record = self.nested_stop()
        record["flag"] = dict(record["flag"], species="mystery")
        with self.assertRaisesRegex(EmissionRefused, "species"):
            derive_emission(record, NOW)

    def test_a_clearance_outside_the_forms_is_refused(self):
        record = {"kind": "flag-cleared", "worker": "seat-1",
                  "desk": "GameRight", "clearance": "because",
                  "emitted_at": NOW - 15.0}
        with self.assertRaisesRegex(EmissionRefused, "clearance"):
            derive_emission(record, NOW)


class RefusalTests(unittest.TestCase):
    """Records in no standing shape are refused, in plain words."""

    def test_a_record_in_no_standing_shape_is_refused(self):
        with self.assertRaisesRegex(EmissionRefused, "neither"):
            derive_emission({"kind": "teleported"}, NOW)
        with self.assertRaisesRegex(EmissionRefused, "neither"):
            derive_emission({}, NOW)

    def test_a_non_object_record_is_refused(self):
        with self.assertRaisesRegex(EmissionRefused, "not an object"):
            derive_emission(["act", "started"], NOW)

    def test_a_nested_record_without_a_worker_id_is_refused(self):
        record = {"act": "started", "worker": {"sub_contact": "DepthDriver"}}
        with self.assertRaisesRegex(EmissionRefused, "no worker record"):
            derive_emission(record, NOW)

    def test_a_nested_act_outside_the_two_is_refused(self):
        record = {"act": "heartbeat",
                  "worker": dict(NESTED_STARTED["worker"])}
        with self.assertRaisesRegex(EmissionRefused, "the two flag acts"):
            derive_emission(record, NOW)

    def test_a_nested_finish_without_finished_at_is_refused(self):
        record = {"act": "finished", "proof_ref": "",
                  "worker": dict(NESTED_STARTED["worker"])}
        with self.assertRaisesRegex(EmissionRefused, "no finished_at"):
            derive_emission(record, NOW)

    def test_a_flat_record_without_a_worker_id_is_refused(self):
        record = {k: v for k, v in FLAT_STARTED.items() if k != "worker"}
        with self.assertRaisesRegex(EmissionRefused, "no worker id"):
            derive_emission(record, NOW)


if __name__ == "__main__":
    unittest.main()
