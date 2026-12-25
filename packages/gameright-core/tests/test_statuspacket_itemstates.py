from statuspacketkit import *  # noqa: F401,F403
import unittest
from gameright.core.doclayout import tree_path
from gameright.core import definitions, found, mcp, statuspacket, statustool
from gameright.core.statuspacket import (
    build_packet, roadmap_item_states, roadmap_summary,
)
from statuspacketkit import AXIS_CODEMAP, AXIS_ISSUES, AXIS_PRS, AXIS_ROUTES, DERIVE_ROADMAP_SOURCE, FakeGh, FakeGhApi, LATER, NOW_ISO, T0, axis_api, axis_issue, github_api, list_calls, make_tree, read_state, run_packet, seed_state, stamp_gh


class RoadmapItemStatesTests(unittest.TestCase):
    """The per-item derivation read (issue #1293): the cured
    reader's derivation stated per item — the same parse, the
    same citation collection, the same board rule and ahead
    discipline as the summary's, so a divergence it names is
    the divergence the packet's own derivation names."""

    TEXT = (
        "mode: milestones\n"
        "milestones:\n"
        "  M1: \"First\"\n"
        "items:\n"
        "  - id: alpha\n"
        "    title: Alpha work\n"
        "    milestone: M1\n"
        "    issue: 10\n"
        "    status: planned\n"
        "  - id: beta\n"
        "    title: Beta work (also cites #11)\n"
        "    milestone: M1\n"
        "    issue: 12\n"
        "    status: done\n"
        "  - id: gamma\n"
        "    title: Gamma ahead\n"
        "    milestone: M1\n"
        "    issue: 13\n"
        "    status: in-progress\n"
        "    ahead: shipped to the lab already\n"
        "  - id: delta\n"
        "    title: Delta manual\n"
        "    milestone: M1\n"
        "    manual: kept by hand\n"
    )
    STATES = {10: "CLOSED", 11: "CLOSED", 12: "OPEN", 13: "OPEN"}

    def read(self, states=STATES):
        read, problem = roadmap_item_states(self.TEXT, states)
        self.assertEqual(problem, "")
        return read

    def by_id(self, read):
        return {r["id"]: r for r in read["items"]}

    def test_per_item_derivation(self):
        items = self.by_id(self.read())
        alpha = items["alpha"]
        self.assertEqual(alpha["stored"], "planned")
        self.assertEqual(alpha["board"], "done")
        self.assertEqual(alpha["carried"], "done")
        self.assertFalse(alpha["ahead"])
        self.assertEqual(alpha["citations"], [10])
        beta = items["beta"]
        self.assertEqual(beta["citations"], [12, 11])
        self.assertEqual(beta["board"], "in-progress")
        self.assertEqual(beta["carried"], "in-progress")

    def test_ahead_item_carries_its_stored_status(self):
        gamma = self.by_id(self.read())["gamma"]
        self.assertTrue(gamma["ahead"])
        self.assertEqual(gamma["board"], "planned")
        self.assertEqual(gamma["carried"], "in-progress")

    def test_uncited_and_manual_items_have_nothing_to_derive(self):
        delta = self.by_id(self.read())["delta"]
        self.assertEqual(delta["citations"], [])
        self.assertIsNone(delta["board"])
        self.assertEqual(delta["carried"], "planned")

    def test_agrees_with_the_summarys_derivation(self):
        from datetime import date
        read = self.read()
        section, problem = roadmap_summary(
            self.TEXT, date(2026, 12, 19), self.STATES)
        self.assertEqual(problem, "")
        derivation = section["derivation"]
        changed = {
            r["id"] for r in read["items"]
            if r["board"] is not None and not r["ahead"]
            and r["carried"] != r["stored"]
        }
        self.assertEqual(changed, set(derivation["changed"]))
        ahead = {r["id"] for r in read["items"] if r["ahead"]}
        self.assertEqual(ahead, set(derivation["ahead"]))

    def test_no_board_read_degrades_whole(self):
        read, problem = roadmap_item_states(self.TEXT, None)
        self.assertEqual(problem, "")
        self.assertFalse(read["live"])
        self.assertTrue(read["reason"])
        for record in read["items"]:
            self.assertIsNone(record["board"])

    def test_uncovered_citation_degrades_whole(self):
        read, problem = roadmap_item_states(self.TEXT, {10: "CLOSED"})
        self.assertEqual(problem, "")
        self.assertFalse(read["live"])
        self.assertIn("beta", read["reason"])
        for record in read["items"]:
            self.assertIsNone(record["board"])

    def test_roadmap_citing_nothing_is_live_by_construction(self):
        text = (
            "mode: milestones\n"
            "milestones:\n"
            "  M1: \"First\"\n"
            "items:\n"
            "  - id: solo\n"
            "    title: Solo work\n"
            "    milestone: M1\n"
            "    manual: kept by hand\n"
        )
        read, problem = roadmap_item_states(text, None)
        self.assertEqual(problem, "")
        self.assertTrue(read["live"])

    def test_parse_problem_surfaces(self):
        read, problem = roadmap_item_states("bogus: true\n", {})
        self.assertIsNone(read)
        self.assertIn("top-level", problem)
