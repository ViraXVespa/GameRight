from statusclaimskit import *  # noqa: F401,F403
import json
import unittest
from gameright.core import definitions, found, mcp, statusclaims, statuspacket, statustool
from gameright.core.statusclaims import (
    compute_section,
    issue_ledger,
    parse_claim_record,
    run_claims_check,
)
from gameright.core.statuspacket import build_packet
from gameright.core.statusreport import build_report
from statusclaimskit import AGENT_A, AGENT_B, CONFIG, FakeGh, NOW, board, claim_body, comment, issue, make_tree, patched, pr, report_tree


class SectionTests(unittest.TestCase):
    def test_collision_state_and_counts(self):
        entry = issue_ledger(
            5,
            [
                comment(claim_body(AGENT_A), "2026-01-16T10:00:00Z"),
                comment(claim_body(AGENT_B), "2026-01-16T11:00:00Z"),
            ],
            [],
            NOW,
        )
        section = compute_section([board("acme/widgets", [entry])], NOW)
        self.assertEqual(section["state"], "collision")
        self.assertEqual(section["counts"]["collisions"], 1)
        self.assertEqual(section["counts"]["claims"], 2)
        lines = statusclaims.section_lines(section)
        self.assertTrue(any(AGENT_A in line for line in lines))
        self.assertTrue(any(AGENT_B in line for line in lines))

    def test_an_unread_board_is_unverified_never_zero(self):
        entry = issue_ledger(
            5,
            [comment(claim_body(), "2026-01-16T11:00:00Z")],
            [],
            NOW,
        )
        section = compute_section(
            [
                board("acme/widgets", [entry]),
                board("acme/gadgets", problem="could not read"),
            ],
            NOW,
        )
        self.assertEqual(section["state"], "partial")
        gadgets = section["repos"][1]
        self.assertEqual(gadgets["verdict"], "unverified")
        self.assertEqual(gadgets["issues"], [])
        self.assertEqual(section["counts"]["claims"], 1)

    def test_a_lapse_alone_flags(self):
        entry = issue_ledger(
            5,
            [comment(claim_body(), "2026-01-10T12:00:00Z")],
            [],
            NOW,
        )
        section = compute_section([board("acme/widgets", [entry])], NOW)
        self.assertEqual(section["state"], "flagged")
        self.assertEqual(section["counts"]["lapsed"], 1)

    def test_clean_and_empty_states(self):
        section = compute_section([board("acme/widgets")], NOW)
        self.assertEqual(section["state"], "clean")
        self.assertEqual(section["counts"]["claims"], 0)
        lines = statusclaims.section_lines(section)
        self.assertTrue(any("no claims stand" in line for line in lines))
        json.dumps(section)  # the section is packet-shaped: JSON-safe


class PacketSectionTests(unittest.TestCase):
    def test_plain_packet_carries_no_claims_section(self):
        tmp, root = make_tree({"design/status.yaml": CONFIG})
        self.addCleanup(tmp.cleanup)
        gh_patch, path_patch, pypi_patch = patched(FakeGh())
        with gh_patch, path_patch, pypi_patch:
            _found, packet = build_packet(root, requester="hub", now=NOW)
        self.assertNotIn("claims", packet)

    def test_report_renders_the_ledger_and_carries_its_fields(self):
        tmp, root = report_tree()
        self.addCleanup(tmp.cleanup)
        gh = FakeGh(
            issues={"acme/widgets": [issue(3)]},
            prs={"acme/widgets": [pr(10)]},
            comments={
                "acme/widgets": [
                    {
                        "number": 3,
                        "comments": [
                            comment(claim_body(), "2026-01-16T11:00:00Z")
                        ],
                    }
                ]
            },
        )
        gh_patch, path_patch, pypi_patch = patched(gh)
        with gh_patch, path_patch, pypi_patch:
            found, text = build_report(root, requester="hub", now=NOW)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["claims_check"], "clean")
        self.assertEqual(found.fields["claims_collisions"], 0)
        self.assertIn("Claims check:", text)

    def test_report_names_a_collision_and_still_renders(self):
        tmp, root = report_tree()
        self.addCleanup(tmp.cleanup)
        gh = FakeGh(
            issues={"acme/widgets": [issue(3)]},
            prs={"acme/widgets": [pr(10)]},
            comments={
                "acme/widgets": [
                    {
                        "number": 3,
                        "comments": [
                            comment(claim_body(AGENT_A),
                                    "2026-01-16T10:00:00Z"),
                            comment(claim_body(AGENT_B),
                                    "2026-01-16T11:00:00Z"),
                        ],
                    }
                ]
            },
        )
        gh_patch, path_patch, pypi_patch = patched(gh)
        with gh_patch, path_patch, pypi_patch:
            found, text = build_report(root, requester="hub", now=NOW)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["claims_check"], "collision")
        self.assertEqual(found.fields["claims_collisions"], 1)
        self.assertIn(AGENT_A, text)
        self.assertIn(AGENT_B, text)
