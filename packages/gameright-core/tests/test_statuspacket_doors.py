from statuspacketkit import *  # noqa: F401,F403
import unittest
from gameright.core.doclayout import tree_path
from gameright.core import definitions, found, mcp, statuspacket, statustool
from gameright.core.statuspacket import (
    build_packet, roadmap_item_states, roadmap_summary,
)
from statuspacketkit import AXIS_CODEMAP, AXIS_ISSUES, AXIS_PRS, AXIS_ROUTES, DERIVE_ROADMAP_SOURCE, FakeGh, FakeGhApi, LATER, NOW_ISO, T0, axis_api, axis_issue, github_api, list_calls, make_tree, read_state, run_packet, seed_state, stamp_gh


class DoorAxisTests(unittest.TestCase):
    """Issue #1228: the packet's door axis — each repo
    section's counts resolved by door from the repo's own
    map, the carried briefs stamped with their addresses,
    the summary line printing the axis, and the axis
    degrading honestly where no map stands."""

    def setUp(self):
        self.tmp, self.root = make_tree()
        self.addCleanup(self.tmp.cleanup)
        seed_state(self.root, {"default": {"acme/widgets": T0}})

    def _write_config(self, text):
        (self.root / "design").mkdir(exist_ok=True)
        (tree_path(self.root, "design/status.yaml")).write_text(
            text, encoding="utf-8"
        )

    def _summary(self, found):
        return next(
            line for line in found.lines if line.startswith("acme/widgets:")
        )

    def _github_gh(self, api=None):
        return FakeGhApi(
            issues={"acme/widgets": AXIS_ISSUES},
            prs={"acme/widgets": AXIS_PRS},
            api=axis_api() if api is None else api,
        )

    def test_github_axis_counts_and_stamps(self):
        self._write_config("read: github\n")
        found, packet = run_packet(
            self.root, self._github_gh(), repos_override=["acme/widgets"]
        )
        self.assertEqual(found.status, "PASS")
        (section,) = packet["repos"]
        axis = section["doors"]
        self.assertEqual(axis["map"]["source"], "github")
        self.assertEqual(axis["map"]["routes_sha"], "routes-sha")
        self.assertEqual(axis["map"]["codemap_sha"], "codemap-sha")
        self.assertEqual(
            axis["counts"]["core"],
            {"new_issues": 1, "closed_issues": 0, "open_issues": 1,
             "merged_prs": 1, "open_prs": 0},
        )
        self.assertEqual(
            axis["counts"]["status"],
            {"new_issues": 0, "closed_issues": 1, "open_issues": 0,
             "merged_prs": 0, "open_prs": 1},
        )
        self.assertEqual(
            axis["exceptions"]["programme"]["open_issues"], 1
        )
        self.assertEqual(axis["unaddressed"]["open_issues"], 2)
        self.assertEqual(axis["unaddressed"]["open_prs"], 1)
        self.assertEqual(
            axis["misses"],
            [{"issue": 6, "kind": "door", "names": "page"}],
        )
        # The partition sums to the section's own counts.
        buckets = list(axis["counts"].values()) + list(
            axis["exceptions"].values()
        ) + [axis["unaddressed"]]
        self.assertEqual(
            sum(b["open_issues"] for b in buckets),
            section["issues"]["remaining_open"],
        )
        self.assertEqual(
            sum(b["new_issues"] for b in buckets),
            section["issues"]["new_count"],
        )
        # The briefs carry their addresses.
        self.assertEqual(section["issues"]["new"][0]["address"], "core")
        self.assertEqual(
            section["issues"]["closed"][0]["address"], "status"
        )
        self.assertEqual(section["prs"]["merged"][0]["address"], "core")
        open_by_number = {
            e["number"]: e["address"] for e in section["prs"]["open"]
        }
        self.assertEqual(open_by_number, {11: "status", 13: ""})
        # The summary line prints the axis.
        self.assertIn(
            "by door: core (1 new, 1 open, 1 PR(s) merged), "
            "status (1 closed, 1 PR(s) open), programme (1 open), "
            "unaddressed (2 open, 1 PR(s) open)",
            self._summary(found),
        )

    def test_no_map_no_axis_no_note(self):
        self._write_config("read: github\n")
        api = github_api()
        api["repos/acme/widgets/contents/design"] = [
            {"name": "roadmap.yaml"}
        ]
        found, packet = run_packet(
            self.root, self._github_gh(api), repos_override=["acme/widgets"]
        )
        self.assertEqual(found.status, "PASS")
        (section,) = packet["repos"]
        self.assertNotIn("doors", section)
        self.assertNotIn("notes", section)
        self.assertNotIn("address", section["issues"]["new"][0])

    def test_failed_map_read_is_a_note_not_a_failure(self):
        self._write_config("read: github\n")
        # The roadmap answers; the routes read fails and no
        # listing answers — absence is unproven, so the axis
        # degrades to a note and the read still stands.
        api = github_api()
        del api["repos/acme/widgets/contents/design"]
        found, packet = run_packet(
            self.root, self._github_gh(api), repos_override=["acme/widgets"]
        )
        self.assertEqual(found.status, "PASS")
        (section,) = packet["repos"]
        self.assertNotIn("doors", section)
        self.assertTrue(
            any("door axis not read" in n for n in section["notes"])
        )
        marks = read_state(self.root)
        self.assertEqual(marks["default"]["acme/widgets"], NOW_ISO)

    def test_checkout_axis_from_the_configured_tree(self):
        checkout = self.root / "co"
        (checkout / "design").mkdir(parents=True)
        (tree_path(checkout, "design/routes.yaml")).write_text(
            AXIS_ROUTES, encoding="utf-8"
        )
        (tree_path(checkout, "design/code-map.md")).write_text(
            AXIS_CODEMAP, encoding="utf-8"
        )
        self._write_config(
            f"checkouts:\n  acme/widgets: {checkout}\n"
        )
        gh = FakeGh(
            issues={"acme/widgets": AXIS_ISSUES},
            prs={"acme/widgets": AXIS_PRS},
        )
        found, packet = run_packet(
            self.root, gh, repos_override=["acme/widgets"]
        )
        self.assertEqual(found.status, "PASS")
        (section,) = packet["repos"]
        axis = section["doors"]
        self.assertEqual(axis["map"]["source"], "checkout")
        self.assertEqual(axis["counts"]["core"]["new_issues"], 1)
        self.assertEqual(axis["counts"]["status"]["closed_issues"], 1)

    def test_stamp_reuse_carries_the_axis(self):
        self._write_config("read: github\n")
        board = [
            axis_issue(11, state="CLOSED", closed="2026-01-11T00:00:00Z",
                       body="Row: none — door:status\n"),
            axis_issue(12, state="CLOSED", closed="2026-01-12T00:00:00Z"),
            axis_issue(13, body="Row (predicted): acme-core\n"),
            axis_issue(14),
            axis_issue(15, state="CLOSED", closed="2026-01-13T00:00:00Z"),
        ]

        def gh():
            g = stamp_gh(issues=board)
            g.api.update(axis_api(roadmap=DERIVE_ROADMAP_SOURCE))
            return g

        _found, packet = run_packet(
            self.root, gh(), repos_override=["acme/widgets"]
        )
        (section,) = packet["repos"]
        first_axis = section["doors"]
        self.assertEqual(
            first_axis["counts"]["status"]["closed_issues"], 1
        )
        self.assertEqual(first_axis["counts"]["core"]["open_issues"], 1)
        second = gh()
        found, packet = run_packet(
            self.root, second, repos_override=["acme/widgets"], now=LATER
        )
        self.assertEqual(found.status, "PASS")
        self.assertEqual(list_calls(second), [])
        (section,) = packet["repos"]
        self.assertEqual(section["doors"], first_axis)
