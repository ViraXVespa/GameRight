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
from statusclaimskit import AGENT_A, AGENT_B, CONFIG, FakeGh, MODE_CONFIG, NOW, board, check_tree, claim_body, colliding_gh, comment, make_tree, patched, run_check


class ClaimsModeTests(unittest.TestCase):
    """The per-repo claims mode (issue #680): off skips the
    board entirely and names it off; read is today's
    behaviour, and an undeclared repo stands at read."""

    def test_an_off_board_is_not_read_and_not_judged(self):
        tmp, root = check_tree(config=MODE_CONFIG)
        self.addCleanup(tmp.cleanup)
        gh = colliding_gh()
        found, section = run_check(root, gh)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(section["state"], "clean")
        self.assertEqual(section["counts"]["collisions"], 0)
        gadgets = section["repos"][1]
        self.assertEqual(gadgets["verdict"], "off")
        self.assertEqual(gadgets["issues"], [])
        self.assertNotIn("acme/gadgets", gh.claim_reads)
        text = "\n".join(found.lines)
        self.assertIn("claims mode is off", text)
        self.assertIn("1 of them off", text)

    def test_the_same_board_at_read_collides_as_today(self):
        tmp, root = check_tree()
        self.addCleanup(tmp.cleanup)
        gh = colliding_gh()
        found, section = run_check(root, gh)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "collision")
        self.assertIn("acme/gadgets", gh.claim_reads)

    def test_an_off_board_is_named_off_in_the_packet(self):
        tmp, root = make_tree({"design/status.yaml": MODE_CONFIG})
        self.addCleanup(tmp.cleanup)
        gh = colliding_gh()
        gh_patch, path_patch, pypi_patch = patched(gh)
        with gh_patch, path_patch, pypi_patch:
            _found, packet = build_packet(
                root, requester="hub", now=NOW, claims_ledger=True
            )
        claims = packet["claims"]
        self.assertEqual(claims["state"], "clean")
        self.assertEqual(claims["repos"][1]["verdict"], "off")
        self.assertEqual(claims["counts"]["claims"], 0)
        self.assertNotIn("acme/gadgets", gh.claim_reads)
        # The packet's own repo sections are untouched by the
        # mode: the board still stands in the packet as read.
        self.assertEqual(
            [entry["repo"] for entry in packet["repos"]],
            ["acme/widgets", "acme/gadgets"],
        )

    def test_a_profile_scalar_replaces_the_top_level_map(self):
        config = MODE_CONFIG.replace(
            "  hub:\n    repos:",
            "  hub:\n    claims_mode: read\n    repos:",
        )
        tmp, root = check_tree(config=config)
        self.addCleanup(tmp.cleanup)
        found, section = run_check(root, colliding_gh())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "collision")
        self.assertEqual(section["repos"][1]["verdict"], "read")

    def test_a_profile_scalar_off_turns_the_whole_pool_off(self):
        config = CONFIG.replace(
            "  hub:\n    repos:",
            "  hub:\n    claims_mode: off\n    repos:",
        )
        tmp, root = check_tree(config=config)
        self.addCleanup(tmp.cleanup)
        gh = colliding_gh()
        found, section = run_check(root, gh)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(section["state"], "clean")
        self.assertEqual(
            [entry["verdict"] for entry in section["repos"]],
            ["off", "off"],
        )
        self.assertEqual(gh.claim_reads, [])
        self.assertIn("2 of them off", "\n".join(found.lines))

    def test_the_top_level_scalar_names_the_whole_pool(self):
        config = CONFIG + "claims_mode: off\n"
        tmp, root = check_tree(config=config)
        self.addCleanup(tmp.cleanup)
        config_obj, problems = statuspacket.load_config(root)
        self.assertEqual(problems, [])
        watch = statuspacket.resolve_watch(config_obj, "hub", None, "")
        self.assertEqual(watch.claims_mode_for("acme/widgets"), "off")
        self.assertEqual(watch.claims_mode_for("acme/gadgets"), "off")

    def test_an_undeclared_repo_stands_at_read(self):
        tmp, root = check_tree()
        self.addCleanup(tmp.cleanup)
        config, problems = statuspacket.load_config(root)
        self.assertEqual(problems, [])
        watch = statuspacket.resolve_watch(config, "hub", None, "")
        self.assertEqual(watch.claims_mode_for("acme/widgets"), "read")
        self.assertEqual(watch.claims_mode_for("acme/elsewhere"), "read")

    def test_a_bad_mode_is_a_config_problem(self):
        config = CONFIG + "claims_mode: sideways\n"
        tmp, root = check_tree(config=config)
        self.addCleanup(tmp.cleanup)
        found, section = run_check(root, FakeGh())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "bad-config")
        self.assertIsNone(section)
        self.assertTrue(
            any("claims modes are read and off" in line
                for line in found.lines)
        )

    def test_a_bad_map_key_is_a_config_problem(self):
        config = CONFIG + "claims_mode:\n  gadgets: off\n"
        tmp, root = check_tree(config=config)
        self.addCleanup(tmp.cleanup)
        _config, problems = statuspacket.load_config(root)
        self.assertTrue(
            any("claims_mode names 'gadgets'" in problem
                for problem in problems)
        )

    def test_a_profile_map_is_refused(self):
        config = CONFIG.replace(
            "  hub:\n    repos:",
            "  hub:\n    claims_mode:\n      acme/gadgets: off\n    repos:",
        )
        tmp, root = check_tree(config=config)
        self.addCleanup(tmp.cleanup)
        _config, problems = statuspacket.load_config(root)
        self.assertTrue(
            any("claims_mode is a mapping" in problem
                for problem in problems)
        )

    def test_an_off_board_beside_a_collision_stays_out_of_it(self):
        entry = issue_ledger(
            5,
            [
                comment(claim_body(AGENT_A), "2026-01-16T10:00:00Z"),
                comment(claim_body(AGENT_B), "2026-01-16T11:00:00Z"),
            ],
            [],
            NOW,
        )
        section = compute_section(
            [
                board("acme/widgets", [entry]),
                {"repo": "acme/gadgets", "issues": [],
                 "problem": "", "mode": "off"},
            ],
            NOW,
        )
        self.assertEqual(section["state"], "collision")
        self.assertEqual(section["counts"]["collisions"], 1)
        self.assertEqual(section["repos"][1]["verdict"], "off")
        json.dumps(section)


if __name__ == "__main__":
    unittest.main()
