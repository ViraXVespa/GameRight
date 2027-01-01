"""Envelope properties: identity, dedupe, provenance, schema."""

from __future__ import annotations

import sys
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.envelope import Event, UnknownSchema, hash_record, make_event  # noqa: E402
import unittest

def sample(**overrides):
    fields = dict(
        type="pr.merged",
        occurred_at=1000.0,
        observed_at=1000.5,
        provenance="observed",
        source_key="github:R:pr:7:merged",
        source_record={"number": 7, "merged_at": 1000.0},
        repo="ViraXVespa/GameRight",
        refs={"pr": 7},
        summary="PR #7 merged",
    )
    fields.update(overrides)
    return make_event(**fields)


class EnvelopeTests(unittest.TestCase):
    """The suite in unittest form — CI's suites run unittest
    discovery in a plain interpreter, the house's standing form."""

    def test_same_source_movement_keys_identically_across_paths(self):
        # The same merge derived by the webhook path and by the polling
        # path carries the same source identity: one dedupe key, one id.
        via_webhook = sample()
        via_poll = sample(observed_at=1042.0)  # the fallback saw it later
        assert via_webhook.dedupe_key == via_poll.dedupe_key
        assert via_webhook.event_id == via_poll.event_id

    def test_source_hash_tracks_the_record(self):
        a = sample()
        b = sample(source_record={"number": 7, "merged_at": 1001.0})
        assert a.source_hash == hash_record({"number": 7, "merged_at": 1000.0})
        assert a.source_hash != b.source_hash

    def test_round_trip_and_provenance_vocabulary(self):
        event = sample(provenance="reported", ingress="main", worker="w-1")
        assert Event.from_dict(event.to_dict()) == event
        with self.assertRaises(ValueError):
            sample(provenance="rumoured")

    def test_unknown_schema_is_refused_not_half_parsed(self):
        data = sample().to_dict()
        data["schema"] = 99
        with self.assertRaises(UnknownSchema):
            Event.from_dict(data)

    def test_authored_line_round_trips_verbatim(self):
        line = "Fixing the download page so players can get the game again"
        event = sample(line=line)
        assert event.line == line
        assert Event.from_dict(event.to_dict()) == event

    def test_a_line_at_the_limit_stands(self):
        fifteen = " ".join(f"word{i}" for i in range(15))
        assert sample(line=fifteen).line == fifteen

    def test_a_line_over_the_limit_is_refused_never_trimmed(self):
        sixteen = " ".join(f"word{i}" for i in range(16))
        with self.assertRaises(ValueError):
            sample(line=sixteen)

    def test_an_event_without_a_line_canonicalizes_as_before(self):
        # Chain continuity: the canonical form of a line-less
        # event carries exactly the field set it carried before
        # the line existed, so a standing journal's history
        # verifies byte-identically.
        import json as _json

        keys = set(_json.loads(sample().canonical()))
        assert "line" not in keys
        assert keys == {
            "type", "occurred_at", "observed_at", "provenance",
            "source_key", "source_hash", "ingress", "sub_contact",
            "worker", "repo", "refs", "summary", "schema", "event_id",
        }

    def test_an_authored_line_is_part_of_the_chained_record(self):
        import json as _json

        keys = set(_json.loads(sample(line="A line the author wrote").canonical()))
        assert "line" in keys

    def test_a_work_label_round_trips_verbatim(self):
        label = "Watching the house's workers and relaying what they do"
        event = sample(label=label)
        assert event.label == label
        assert Event.from_dict(event.to_dict()) == event

    def test_an_event_without_a_label_canonicalizes_as_before(self):
        import json as _json

        keys = set(_json.loads(sample().canonical()))
        assert "label" not in keys

    def test_a_label_is_part_of_the_chained_record(self):
        import json as _json

        keys = set(_json.loads(sample(label="Relaying worker movement").canonical()))
        assert "label" in keys

    def test_a_stated_phase_round_trips_verbatim(self):
        for phase in ("gather", "understand", "implement", "prove"):
            event = sample(phase=phase)
            assert event.phase == phase
            assert Event.from_dict(event.to_dict()) == event

    def test_a_phase_outside_the_four_steps_is_refused(self):
        with self.assertRaises(ValueError):
            sample(phase="polish")

    def test_an_event_without_a_phase_canonicalizes_as_before(self):
        # Chain continuity, the phase's form of the line's and
        # label's rule: a phase-less event's canonical form
        # carries no phase key, so standing journals verify
        # byte-identically.
        import json as _json

        keys = set(_json.loads(sample().canonical()))
        assert "phase" not in keys

    def test_a_stated_phase_is_part_of_the_chained_record(self):
        import json as _json

        keys = set(_json.loads(sample(phase="prove").canonical()))
        assert "phase" in keys

    def test_a_stated_assignment_round_trips_verbatim(self):
        # The declared assignment (GR #3026): the step-set
        # in its canonical order, and the routing's name
        # beside it, ride the event whole. The routing's
        # label stands as it stands (GR #3057) — the
        # notation does not rename labels — while the set
        # it names spells in the ten-letter order.
        event = sample(assignment_steps="UPI",
                       assignment_routing="gather-uip-document")
        assert event.assignment_steps == "UPI"
        assert event.assignment_routing == "gather-uip-document"
        assert Event.from_dict(event.to_dict()) == event

    def test_every_canonical_step_set_stands(self):
        for steps in ("D", "U", "C", "T", "A", "P", "E", "R",
                      "I", "G", "DUPIG", "DUCTAPERIG", "DA", "CP"):
            assert sample(assignment_steps=steps).assignment_steps \
                == steps

    def test_the_seven_letter_spellings_are_refused(self):
        # The restated grammar (GR #3057): the old
        # canonical order's spellings of a standing set
        # are another order under the ten letters, and
        # the grammar refuses them rather than carrying
        # two spellings of one set.
        for steps in ("GUIPD", "ACGUIPD", "UIP"):
            with self.assertRaises(ValueError):
                sample(assignment_steps=steps)

    def test_an_assignment_out_of_order_is_refused(self):
        # The canonical order is the notation's one
        # spelling: the same set in another order is a
        # different string for the same fact, and the
        # grammar refuses it rather than carrying it.
        with self.assertRaises(ValueError):
            sample(assignment_steps="PIU")

    def test_an_assignment_repeating_a_step_is_refused(self):
        with self.assertRaises(ValueError):
            sample(assignment_steps="GG")

    def test_an_assignment_naming_no_step_is_refused(self):
        with self.assertRaises(ValueError):
            sample(assignment_steps="UX")

    def test_an_event_without_an_assignment_canonicalizes_as_before(self):
        # Chain continuity, in the phase's and door's
        # form: an assignment-less event's canonical form
        # carries neither key, so standing journals
        # verify byte-identically.
        import json as _json

        keys = set(_json.loads(sample().canonical()))
        assert "assignment_steps" not in keys
        assert "assignment_routing" not in keys

    def test_a_stated_assignment_is_part_of_the_chained_record(self):
        import json as _json

        keys = set(_json.loads(
            sample(assignment_steps="G").canonical()))
        assert "assignment_steps" in keys

    def test_a_stated_door_round_trips_verbatim(self):
        door = "the rename chain, door two"
        event = sample(door=door)
        assert event.door == door
        assert Event.from_dict(event.to_dict()) == event

    def test_a_door_over_the_cap_is_refused(self):
        # The grammar's cap (issue #1157): the batch's own name
        # stands in plain words at most DOOR_CHAR_LIMIT long,
        # and a name over it is refused, never trimmed.
        with self.assertRaises(ValueError):
            sample(door="d" * 121)

    def test_a_door_carrying_control_characters_is_refused(self):
        # A door is a single line of plain words: a name with a
        # line break in it is not one name but two lines.
        with self.assertRaises(ValueError):
            sample(door="door one\ndoor two")

    def test_an_event_without_a_door_canonicalizes_as_before(self):
        # Chain continuity, the door's form of the phase's rule:
        # a door-less event's canonical form carries no door
        # key, so standing journals verify byte-identically.
        import json as _json

        keys = set(_json.loads(sample().canonical()))
        assert "door" not in keys

    def test_a_phase_less_door_less_event_canonicalizes_as_before(self):
        # The combined specimen the supply's Done bar names:
        # an event carrying neither of the additive lifecycle
        # fields is byte-identical to the form that stood
        # before either existed.
        import json as _json

        keys = set(_json.loads(sample().canonical()))
        assert "phase" not in keys
        assert "door" not in keys

    def test_a_stated_door_is_part_of_the_chained_record(self):
        import json as _json

        keys = set(_json.loads(sample(door="the rename chain").canonical()))
        assert "door" in keys


class FlagFormTests(unittest.TestCase):
    """The flag events' form (issue #1693): the stop names
    the seat, the tree, the act blocked and the species —
    the notice's existence and species, never its text —
    and the clearance names the seat and its form. An
    event outside the form is refused in plain words."""

    def stop(self, **overrides):
        fields = dict(
            type="worker.flag_stopped",
            worker="seat-1",
            refs={"issue_ref": "GameRight#1693",
                  "species": "review-checkpoint",
                  "act_blocked": "the opening reads",
                  "tree": "seat-1693-flag-signal"},
        )
        fields.update(overrides)
        return sample(**fields)

    def test_a_well_formed_stop_stands(self):
        event = self.stop()
        assert event.type == "worker.flag_stopped"
        assert event.refs["species"] == "review-checkpoint"
        assert Event.from_dict(event.to_dict()) == event

    def test_each_species_stands(self):
        for species in ("review-checkpoint", "approval"):
            refs = {"issue_ref": "GameRight#1693", "species": species,
                    "act_blocked": "the push", "tree": "tree-1"}
            assert self.stop(refs=refs).refs["species"] == species

    def test_a_species_outside_the_pair_is_refused(self):
        refs = {"issue_ref": "GameRight#1693", "species": "mystery",
                "act_blocked": "the push", "tree": "tree-1"}
        with self.assertRaisesRegex(ValueError, "species"):
            self.stop(refs=refs)

    def test_a_stop_naming_no_act_is_refused(self):
        refs = {"issue_ref": "GameRight#1693",
                "species": "approval", "tree": "tree-1"}
        with self.assertRaisesRegex(ValueError, "act"):
            self.stop(refs=refs)

    def test_a_stop_naming_no_tree_is_refused(self):
        refs = {"issue_ref": "GameRight#1693", "species": "approval",
                "act_blocked": "the push"}
        with self.assertRaisesRegex(ValueError, "tree"):
            self.stop(refs=refs)

    def test_a_stop_over_no_seat_is_refused(self):
        with self.assertRaisesRegex(ValueError, "seat"):
            self.stop(worker="")

    def test_each_clearance_form_stands(self):
        for clearance in ("re-seat", "review-pass"):
            event = sample(
                type="worker.flag_cleared", worker="seat-1",
                refs={"issue_ref": "GameRight#1693",
                      "clearance": clearance})
            assert event.refs["clearance"] == clearance

    def test_a_clearance_outside_the_forms_is_refused(self):
        with self.assertRaisesRegex(ValueError, "clearance"):
            sample(type="worker.flag_cleared", worker="seat-1",
                   refs={"issue_ref": "GameRight#1693",
                         "clearance": "because"})

    def test_the_retired_value_is_refused_as_a_form(self):
        # GR #2277: her word is the authority the
        # clearance answers to, not a form beside the
        # others — the retired value names it as one,
        # and the envelope refuses it as one.
        with self.assertRaisesRegex(ValueError, "clearance"):
            sample(type="worker.flag_cleared", worker="seat-1",
                   refs={"issue_ref": "GameRight#1693",
                         "clearance": "author-word"})

    def test_the_given_word_record_stands_beside_the_form(self):
        event = sample(
            type="worker.flag_cleared", worker="seat-1",
            refs={"issue_ref": "GameRight#1693",
                  "clearance": "re-seat", "owner_word": "given"})
        assert event.refs["owner_word"] == "given"

    def test_the_word_record_states_only_the_given_fact(self):
        with self.assertRaisesRegex(ValueError, "owner's word"):
            sample(type="worker.flag_cleared", worker="seat-1",
                   refs={"issue_ref": "GameRight#1693",
                         "clearance": "re-seat",
                         "owner_word": "the word itself"})
