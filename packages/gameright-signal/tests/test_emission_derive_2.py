from __future__ import annotations
from emissionderivekit import *  # noqa: F401,F403
import unittest
from gameright.signal.runtimeadapter import (
    EmissionRefused,
    RuntimeAdapter,
    derive_emission,
)
from emissionderivekit import NESTED_STARTED, NOW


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
                  "flag": {"clearance": "re-seat",
                           "owner_word": "given"},
                  "at": NOW - 30.0}
        desk, event = derive_emission(record, NOW)
        self.assertEqual(event.type, "worker.flag_cleared")
        self.assertEqual(event.refs["clearance"], "re-seat")
        self.assertEqual(event.refs["owner_word"], "given")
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
                  "clearance": "re-seat", "owner_word": "given",
                  "emitted_at": NOW - 15.0}
        _desk, event = derive_emission(record, NOW)
        self.assertEqual(event.type, "worker.flag_cleared")
        self.assertEqual(event.refs["clearance"], "re-seat")
        self.assertEqual(event.refs["owner_word"], "given")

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


if __name__ == "__main__":
    unittest.main()
