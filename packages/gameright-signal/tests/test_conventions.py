"""The convention parsers (§4): the house's prose forms, read
tolerantly — bolded keys with the colon inside or outside the
bold, bulleted or bare — and incompleteness reported as findings,
never parse failures."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.conventions import (  # noqa: E402
    POSTURE_LABELS,
    WAIT_LABELS,
    parse_claim,
    parse_decision_packet,
    parse_fields,
    parse_proof,
    parse_successor,
    parse_time,
)


class PostureLabelTests(unittest.TestCase):
    """The posture family (issues #1603, #1607): the
    canonical spec the derivations read — each label
    with its colour and one-line meaning, standing
    beside the wait family and never inside it."""

    def test_the_family_is_audit_and_blind(self):
        self.assertEqual(sorted(POSTURE_LABELS), ["audit", "blind"])

    def test_each_spec_is_a_colour_and_a_meaning(self):
        for name, (colour, meaning) in POSTURE_LABELS.items():
            self.assertRegex(colour, r"^[0-9a-f]{6}$", name)
            self.assertTrue(meaning.strip(), name)

    def test_the_families_are_disjoint(self):
        self.assertFalse(set(POSTURE_LABELS) & set(WAIT_LABELS))


class ConventionsTests(unittest.TestCase):
    """The suite in unittest form — CI's suites run unittest
    discovery in a plain interpreter, the house's standing form."""

    def test_parse_fields_all_house_forms(self):
        fields = parse_fields(
            "- **Claimant:** GameRight desk\n"
            "- **By when**: 2026-12-17 09:00 CST\n"
            "- Expected: plain form\n"
            "**PR:** #20\n"
            "Owner: HQ desk"
        )
        assert fields["claimant"] == "GameRight desk"
        assert fields["by when"] == "2026-12-17 09:00 CST"
        assert fields["expected"] == "plain form"
        assert fields["pr"] == "#20"
        assert fields["owner"] == "HQ desk"

    def test_parse_claim_complete_and_incomplete(self):
        claim = parse_claim(
            "- **Claimant:** GameRight desk\n"
            "- **Expected next movement:** PR opened\n"
            "- **By when:** 2026-12-17 09:00 CST\n"
            "- **GUIP step:** Implement"
        )
        assert claim is not None and claim.complete
        assert claim.claimant == "GameRight desk"
        assert claim.deadline is not None
        thin = parse_claim("- **Claimant:** GameRight desk")
        assert thin is not None and not thin.complete
        assert "expected next movement" in thin.missing and "by-when" in thin.missing
        assert parse_claim("an ordinary comment with no record in it") is None

    def test_parse_successor_forms(self):
        successor = parse_successor(
            "## Successor declaration\n- **Successor:** open GR #11 (owner: HQ desk) on-merge"
        )
        assert successor is not None and successor.complete
        assert successor.owner == "HQ desk" and successor.trigger == "on-merge"
        terminal = parse_successor("- **Successor:** none (terminal)")
        assert terminal is not None and terminal.terminal
        bare = parse_successor("- **Successor:** file the follow-up issue")
        assert bare is not None and not bare.complete  # no trigger, no owner: a finding
        assert parse_successor("nothing declared here") is None
        # The word in prose is not a declaration (#971): a claim
        # whose expected movement merely mentions a successor
        # carries no successor record.
        assert parse_successor(
            "- **Expected next movement:** the successor seat's staging readied"
        ) is None
        # The keyed form — the declaration as its own field's
        # value, the house's written form on real faces — parses,
        # its trigger read from the declaration text.
        keyed = parse_successor(
            "- **Successor declaration (§4.2):** on-finish → the follow-up issue opens"
        )
        assert keyed is not None and not keyed.terminal
        assert keyed.trigger == "on-finish" and "follow-up issue" in keyed.target
        assert not keyed.complete  # no owner named: a finding

    def test_parse_proof_completeness(self):
        proof = parse_proof(
            "## Proof packet\n- **PR:** #20\n- **CI:** success\n- **Verification:** suite green"
        )
        assert proof is not None and proof.complete
        thin = parse_proof("## Proof packet\n- **PR:** #20")
        assert thin is not None and not thin.complete
        assert any("CI" in item for item in thin.missing)
        assert parse_proof("no packet in this text") is None

    def test_parse_decision_packet_default_and_reserved(self):
        packet = parse_decision_packet(
            "## Decision packet\n- **Question:** Which store?\n- **Options:** SQLite; JSONL\n"
            "- **Recommendation:** SQLite\n- **Default:** SQLite\n- **Deadline:** 2026-12-17 07:00 CST"
        )
        assert packet is not None and packet.complete and not packet.reserved
        assert packet.deadline_ts is not None
        reserved = parse_decision_packet(
            "## Decision packet\n- **Question:** Publish?\n- **Recommendation:** no\n"
            "- **Reserved:** yes\n- **Deadline:** 2026-12-17 07:00 CST"
        )
        assert reserved is not None and reserved.complete and reserved.reserved
        undecidable = parse_decision_packet(
            "## Decision packet\n- **Question:** Publish?\n- **Recommendation:** no\n"
            "- **Deadline:** 2026-12-17 07:00 CST"
        )
        assert undecidable is not None and not undecidable.complete  # no default, not reserved

    def test_parse_time_forms(self):
        assert parse_time("2026-12-17T12:00:00Z") is not None
        assert parse_time("2026-12-17 07:00 CST") is not None
        assert parse_time("2026-12-17 07:00 CST") < parse_time("2026-12-17 08:00 CST")
        assert parse_time("next Tuesday-ish") is None
        assert parse_time("") is None
