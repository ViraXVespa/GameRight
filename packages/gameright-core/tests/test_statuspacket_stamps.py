from statuspacketkit import *  # noqa: F401,F403
from statuspacketstampkit import StampReuseCases  # noqa: F401
import json
import unittest
from gameright.core.doclayout import tree_path
from gameright.core import definitions, found, mcp, statuspacket, statustool
from statuspacketkit import BLOB_SHA, DERIVE_BOARD_ISSUES, DERIVE_ROADMAP_SOURCE, LATER, LATER_ISO, NOW_ISO, StampGh, T0, THIRD, THIRD_ISO, WIDGET_ISSUES, WIDGET_PRS, github_api, issue, list_calls, make_tree, read_stamps, read_state, run_packet, seed_state, stamp_gh


class PacketStampTests(StampReuseCases, unittest.TestCase):
    """Issue #875: the packet run stamps its last run per
    repo — run time, head, citation fingerprint, per-item
    outcomes — and a later run reuses the stamp when light
    probes find every input unchanged, so a second
    consecutive run completes on probes alone and says so.
    A failure stamps like any other outcome."""

    def setUp(self):
        self.tmp, self.root = make_tree()
        self.addCleanup(self.tmp.cleanup)
        seed_state(self.root, {"default": {"acme/widgets": T0}})
        (tree_path(self.root, "design/status.yaml")).write_text(
            "read: github\n", encoding="utf-8"
        )

    def _summary(self, found):
        return next(
            line for line in found.lines if line.startswith("acme/widgets:")
        )

    def test_first_run_writes_the_stamp(self):
        found, packet = run_packet(
            self.root, stamp_gh(), repos_override=["acme/widgets"],
            dry_run=True,
        )
        self.assertEqual(found.status, "PASS")
        # A dry run stamps nothing, as it writes nothing.
        self.assertEqual(read_stamps(self.root), {})
        found, packet = run_packet(
            self.root, stamp_gh(), repos_override=["acme/widgets"]
        )
        self.assertEqual(found.status, "PASS")
        (section,) = packet["repos"]
        entry = section["roadmap"]["stamp"]
        self.assertEqual(entry["run_at"], NOW_ISO)
        self.assertFalse(entry["reused"])
        self.assertEqual(
            entry["head"],
            {"source": "github", "ref": "main", "sha": BLOB_SHA},
        )
        stamp = read_stamps(self.root)["default"]["acme/widgets"]
        self.assertEqual(stamp["run_at"], NOW_ISO)
        self.assertEqual(stamp["head"], entry["head"])
        self.assertEqual(
            stamp["citations"],
            {
                "11": "CLOSED", "12": "CLOSED", "13": "OPEN",
                "14": "OPEN", "15": "CLOSED",
            },
        )
        self.assertEqual(
            stamp["items"],
            {
                "landed-piece": "done",
                "half-piece": "in-progress",
                "open-piece": "planned",
                "pen-piece": "done",
            },
        )
        self.assertEqual(stamp["derivation"]["state"], "live")
        state = json.loads(
            (tree_path(self.root, "design/status-watermarks.json")).read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(state["version"], 3)

    def test_second_run_reuses_the_stamp_without_list_reads(self):
        run_packet(self.root, stamp_gh(), repos_override=["acme/widgets"])
        gh = stamp_gh()
        found, packet = run_packet(
            self.root, gh, repos_override=["acme/widgets"], now=LATER
        )
        self.assertEqual(found.status, "PASS")
        # The witness: no full read happened — the run stood
        # on probes alone, which is what "in seconds" means.
        self.assertEqual(list_calls(gh), [])
        self.assertEqual(found.fields["stamps_reused"], 1)
        (section,) = packet["repos"]
        self.assertEqual(
            section["window"],
            {"since": NOW_ISO, "until": LATER_ISO, "baseline": False},
        )
        self.assertEqual(section["issues"]["new_count"], 0)
        self.assertEqual(section["issues"]["closed_count"], 0)
        self.assertEqual(section["issues"]["remaining_open"], 2)
        roadmap = section["roadmap"]
        self.assertEqual(roadmap["done"], 1)
        self.assertEqual(roadmap["total"], 4)
        self.assertEqual(
            roadmap["derivation"]["reused_stamp"],
            {"run_at": NOW_ISO, "head": "github main@1a8e1eddb513"},
        )
        self.assertTrue(roadmap["stamp"]["reused"])
        self.assertEqual(roadmap["stamp"]["run_at"], NOW_ISO)
        summary = self._summary(found)
        self.assertIn("reused", summary)
        self.assertIn(NOW_ISO, summary)
        self.assertTrue(
            any(
                "the full read was not repeated" in line
                for line in found.lines
            ),
            found.lines,
        )
        # The watermark advanced on the probes' evidence; the
        # stamp itself still names its birth run.
        marks = read_state(self.root)
        self.assertEqual(marks["default"]["acme/widgets"], LATER_ISO)
        stamp = read_stamps(self.root)["default"]["acme/widgets"]
        self.assertEqual(stamp["run_at"], NOW_ISO)

    def test_activity_on_an_unrelated_record_reads_in_full_but_reuses_the_derivation(self):
        run_packet(self.root, stamp_gh(), repos_override=["acme/widgets"])
        gh = stamp_gh(activity=[issue(99)])
        found, packet = run_packet(
            self.root, gh, repos_override=["acme/widgets"], now=LATER
        )
        self.assertNotEqual(list_calls(gh), [])
        (section,) = packet["repos"]
        roadmap = section["roadmap"]
        # The full read happened, but the derivation's inputs
        # — head and cited states — are unchanged, so the
        # stamped derivation stands and names itself.
        self.assertEqual(
            roadmap["derivation"]["reused_stamp"]["run_at"], NOW_ISO
        )
        self.assertTrue(roadmap["stamp"]["reused"])
        self.assertEqual(found.fields["stamps_reused"], 1)
        self.assertEqual(roadmap["done"], 1)
        stamp = read_stamps(self.root)["default"]["acme/widgets"]
        self.assertEqual(stamp["run_at"], NOW_ISO)





