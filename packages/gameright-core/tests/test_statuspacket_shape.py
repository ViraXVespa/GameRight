from statuspacketkit import *  # noqa: F401,F403
import json
import unittest
from unittest import mock
from gameright.core import definitions, found, mcp, statuspacket, statustool
from gameright.core.statuspacket import (
    build_packet, roadmap_item_states, roadmap_summary,
)
from statuspacketkit import FakeGh, LATER, NOW, NOW_ISO, T0, WIDGET_ISSUES, WIDGET_PRS, clean_gh, make_tree, read_state, run_packet, seed_state


class PacketShapeTests(unittest.TestCase):
    def setUp(self):
        self.tmp, self.root = make_tree()
        self.addCleanup(self.tmp.cleanup)
        seed_state(self.root, {"default": {"acme/widgets": T0}})

    def test_windowed_packet_shape(self):
        found, packet = run_packet(
            self.root, clean_gh(), repos_override=["acme/widgets"]
        )
        self.assertEqual(found.status, "PASS")
        self.assertEqual(packet["kind"], "gameright-status-packet")
        self.assertEqual(packet["requester"], "default")
        self.assertEqual(packet["mode"], "rolling")
        self.assertEqual(packet["generated_at"], NOW_ISO)
        (section,) = packet["repos"]
        self.assertEqual(section["read"], "ok")
        self.assertEqual(
            section["window"], {"since": T0, "until": NOW_ISO, "baseline": False}
        )
        issues = section["issues"]
        self.assertEqual([e["number"] for e in issues["new"]], [2])
        self.assertEqual([e["number"] for e in issues["closed"]], [3])
        self.assertEqual(issues["new_count"], 1)
        self.assertEqual(issues["closed_count"], 1)
        self.assertEqual(issues["remaining_open"], 3)
        prs = section["prs"]
        self.assertEqual([e["number"] for e in prs["merged"]], [10])
        self.assertEqual([e["number"] for e in prs["open"]], [11, 13])
        self.assertEqual(prs["merged_count"], 1)
        self.assertEqual(prs["open_count"], 2)
        self.assertNotIn("roadmap", section)

    def test_packet_written_and_watermark_advanced(self):
        found, _packet = run_packet(
            self.root, clean_gh(), repos_override=["acme/widgets"]
        )
        out = self.root / "status-packet.json"
        self.assertTrue(out.is_file())
        self.assertEqual(found.fields["packet"], str(out))
        self.assertEqual(found.fields["advanced"], 1)
        marks = read_state(self.root)
        self.assertEqual(marks["default"]["acme/widgets"], NOW_ISO)

    def test_second_run_window_is_empty(self):
        run_packet(self.root, clean_gh(), repos_override=["acme/widgets"])
        found, packet = run_packet(
            self.root, clean_gh(), repos_override=["acme/widgets"], now=LATER
        )
        (section,) = packet["repos"]
        self.assertEqual(section["issues"]["new_count"], 0)
        self.assertEqual(section["issues"]["closed_count"], 0)
        self.assertEqual(section["prs"]["merged_count"], 0)
        self.assertFalse(section["window"]["baseline"])


class BaselineTests(unittest.TestCase):
    def test_first_run_is_a_baseline(self):
        tmp, root = make_tree()
        self.addCleanup(tmp.cleanup)
        found, packet = run_packet(root, clean_gh(), repos_override=["acme/widgets"])
        self.assertEqual(found.status, "PASS")
        (section,) = packet["repos"]
        self.assertTrue(section["window"]["baseline"])
        self.assertIsNone(section["window"]["since"])
        self.assertEqual(section["issues"]["new"], [])
        self.assertEqual(section["issues"]["closed"], [])
        self.assertEqual(section["prs"]["merged"], [])
        # The snapshot is real even on a baseline: current opens count.
        self.assertEqual(section["issues"]["remaining_open"], 3)
        self.assertEqual(section["prs"]["open_count"], 2)
        self.assertTrue(
            any("baseline" in line for line in found.lines), found.lines
        )
        marks = read_state(root)
        self.assertEqual(marks["default"]["acme/widgets"], NOW_ISO)


class WatermarkRuleTests(unittest.TestCase):
    def setUp(self):
        self.tmp, self.root = make_tree()
        self.addCleanup(self.tmp.cleanup)
        seed_state(
            self.root,
            {"default": {"acme/widgets": T0, "acme/broken": T0}},
        )

    def test_failed_repo_does_not_advance(self):
        gh = FakeGh(
            issues={"acme/widgets": WIDGET_ISSUES},
            prs={"acme/widgets": WIDGET_PRS},
            fail={("issue", "acme/broken")},
        )
        found, packet = run_packet(
            self.root, gh, repos_override=["acme/widgets", "acme/broken"]
        )
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["read"], 1)
        self.assertEqual(found.fields["failed"], 1)
        sections = {s["repo"]: s for s in packet["repos"]}
        broken = sections["acme/broken"]
        self.assertEqual(broken["read"], "failed")
        self.assertIn("problem", broken)
        self.assertNotIn("issues", broken)  # never a fabricated zero
        marks = read_state(self.root)
        self.assertEqual(marks["default"]["acme/widgets"], NOW_ISO)
        self.assertEqual(marks["default"]["acme/broken"], T0)  # unmoved

    def test_all_failed_is_info_and_advances_nothing(self):
        gh = FakeGh(fail={("issue", "acme/widgets"), ("issue", "acme/broken")})
        found, packet = run_packet(
            self.root, gh, repos_override=["acme/widgets", "acme/broken"]
        )
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["advanced"], 0)
        marks = read_state(self.root)
        self.assertEqual(marks["default"]["acme/widgets"], T0)
        self.assertEqual(marks["default"]["acme/broken"], T0)

    def test_no_gh_on_path_degrades_every_repo(self):
        with mock.patch.object(statuspacket.ghseam, "_gh_on_path", lambda: False):
            found, packet = build_packet(
                self.root, repos_override=["acme/widgets"], now=NOW
            )
        self.assertEqual(found.status, "INFO")
        (section,) = packet["repos"]
        self.assertEqual(section["read"], "failed")
        self.assertIn("gh", section["problem"])

    def test_dry_run_writes_nothing(self):
        found, packet = run_packet(
            self.root, clean_gh(), repos_override=["acme/widgets"], dry_run=True
        )
        self.assertEqual(found.status, "PASS")
        self.assertIsNotNone(packet)
        self.assertFalse((self.root / "status-packet.json").exists())
        marks = read_state(self.root)
        self.assertEqual(marks["default"]["acme/widgets"], T0)

    def test_requesters_have_independent_windows(self):
        run_packet(self.root, clean_gh(), repos_override=["acme/widgets"])
        _found, packet = run_packet(
            self.root, clean_gh(),
            repos_override=["acme/widgets"], requester="other",
        )
        (section,) = packet["repos"]
        self.assertTrue(section["window"]["baseline"])
        marks = read_state(self.root)
        self.assertEqual(marks["default"]["acme/widgets"], NOW_ISO)
        self.assertEqual(marks["other"]["acme/widgets"], NOW_ISO)


class PersistenceModeTests(unittest.TestCase):
    def test_rolling_keeps_one_file(self):
        tmp, root = make_tree()
        self.addCleanup(tmp.cleanup)
        run_packet(root, clean_gh(), repos_override=["acme/widgets"])
        run_packet(root, clean_gh(), repos_override=["acme/widgets"], now=LATER)
        files = [p for p in root.rglob("*.json") if p.name != "status-watermarks.json"]
        self.assertEqual([p.name for p in files], ["status-packet.json"])
        packet = json.loads(files[0].read_text(encoding="utf-8"))
        self.assertEqual(packet["generated_at"], "2026-01-17T12:00:00Z")

    def test_archive_keeps_a_file_per_run(self):
        tmp, root = make_tree()
        self.addCleanup(tmp.cleanup)
        run_packet(
            root, clean_gh(), repos_override=["acme/widgets"], mode_override="archive"
        )
        run_packet(
            root, clean_gh(), repos_override=["acme/widgets"],
            mode_override="archive", now=LATER,
        )
        folder = root / "status-packets"
        names = sorted(p.name for p in folder.glob("*.json"))
        self.assertEqual(
            names,
            ["default-20260116-120000.json", "default-20260117-120000.json"],
        )
        self.assertFalse((root / "status-packet.json").exists())
