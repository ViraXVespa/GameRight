from statusstopcheckkit import *  # noqa: F401,F403
import unittest
from gameright.core.statusstopcheck import parse_record
from gameright.core.statusstopcheck.record import _has_citation


class CitationTests(unittest.TestCase):
    def test_a_date_and_a_source_cite(self):
        self.assertTrue(
            _has_citation("her direction, 2026-12-21, on GR #1751")
        )
        self.assertTrue(
            _has_citation("2026-12-21 — https://example.invalid/x")
        )

    def test_either_half_alone_does_not_cite(self):
        self.assertFalse(_has_citation("her direction, 2026-12-21"))
        self.assertFalse(_has_citation("recorded on GR #1751"))
        self.assertFalse(_has_citation("in the chat"))


class ParseTests(unittest.TestCase):
    def test_a_well_formed_record_parses_whole(self):
        entries = parse_record(gates_record())
        self.assertEqual(len(entries), 1)
        entry = entries[0]
        self.assertEqual(entry["subject"], "The size gates stand down")
        self.assertTrue(entry["act_cited"])
        self.assertEqual(entry["defects"], [])
        self.assertEqual(entry["claims"][0]["defects"], [])

    def test_the_mapping_form_carries_the_entries(self):
        entries = parse_record({"stand_downs": []})
        self.assertEqual(entries, [])

    def test_an_uncited_act_is_read_as_uncited(self):
        data = gates_record()
        data["stand_downs"][0]["act"] = "in the chat, at some point"
        entries = parse_record(data)
        self.assertFalse(entries[0]["act_cited"])

    def test_a_missing_subject_and_act_are_defects(self):
        entries = parse_record({"stand_downs": [{"claims": []}]})
        details = " ".join(entries[0]["defects"])
        self.assertIn("no subject", details)
        self.assertIn("no act", details)
        self.assertIn("no claims", details)

    def test_a_claim_outside_the_five_classes_is_a_defect(self):
        data = gates_record()
        data["stand_downs"][0]["claims"] = [{"class": "weather"}]
        entries = parse_record(data)
        self.assertIn(
            "not one of the five", entries[0]["claims"][0]["defects"][0]
        )

    def test_a_route_claim_naming_no_invocations_is_a_defect(self):
        data = {
            "stand_downs": [
                {
                    "subject": "A retirement",
                    "act": "GR #2212, 2026-12-22",
                    "claims": [
                        {"class": "route", "derivation": "the journal read"}
                    ],
                }
            ]
        }
        entries = parse_record(data)
        self.assertIn(
            "no invocation strings",
            entries[0]["claims"][0]["defects"][0],
        )

    def test_a_queues_claim_naming_no_form_is_a_defect(self):
        data = {
            "stand_downs": [
                {
                    "subject": "A park",
                    "act": "GR #1405, 2026-12-22",
                    "claims": [{"class": "queues", "desk": "GameRight"}],
                }
            ]
        }
        entries = parse_record(data)
        self.assertIn(
            "neither its parked item ids",
            entries[0]["claims"][0]["defects"][0],
        )


if __name__ == "__main__":
    unittest.main()
