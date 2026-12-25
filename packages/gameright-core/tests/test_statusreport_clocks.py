from statusreportkit import *  # noqa: F401,F403
import unittest
from datetime import datetime, timezone
from gameright.core import definitions, found, mcp, statuspacket, statusreport, statustool
from statusreportkit import NOW_ISO, T0, clean_gh, make_tree, read_state, report_tree, run_packet, seed_state


class DeadlineParseTests(unittest.TestCase):
    def test_offset_and_z_shapes(self):
        self.assertEqual(
            statuspacket._parse_deadline("2027-01-01T00:00:00-06:00"),
            datetime(2027, 1, 1, 6, 0, tzinfo=timezone.utc),
        )
        self.assertEqual(
            statuspacket._parse_deadline("2027-01-01T00:00:00Z"),
            datetime(2027, 1, 1, 0, 0, tzinfo=timezone.utc),
        )

    def test_iana_zone_shape(self):
        self.assertEqual(
            statuspacket._parse_deadline("2027-01-01 00:00 America/Chicago"),
            datetime(2027, 1, 1, 6, 0, tzinfo=timezone.utc),
        )

    def test_unambiguous_only(self):
        for text in (
            "2027-01-01 00:00",  # a bare local time names no instant
            "2027-01-01",
            "next Friday",
            "",
            None,
            20270101,
        ):
            self.assertIsNone(statuspacket._parse_deadline(text), text)

    def test_hhmmss_shape(self):
        self.assertEqual(statuspacket._hhmmss(0), "00:00:00")
        self.assertEqual(statuspacket._hhmmss(59), "00:00:59")
        self.assertEqual(statuspacket._hhmmss(3600), "01:00:00")
        self.assertEqual(statuspacket._hhmmss(448 * 3600), "448:00:00")
        self.assertEqual(statuspacket._hhmmss(-61), "-00:01:01")


class ClockTests(unittest.TestCase):
    def packet_with_config(self, config_text, marks=None):
        tmp, root = make_tree({"design/status.yaml": config_text})
        self.addCleanup(tmp.cleanup)
        if marks is not None:
            seed_state(root, marks)
        return run_packet(root, clean_gh(), requester="hub")

    def test_nearest_of_several_deadlines(self):
        _found, packet = self.packet_with_config(
            "requesters:\n  hub:\n    repos: [acme/widgets]\n"
            "    deadlines:\n"
            "      later: 2026-02-01T00:00:00Z\n"
            "      sooner: 2026-01-20T00:00:00Z\n"
        )
        clock = packet["clocks"]["deadline"]
        self.assertEqual(clock["state"], "live")
        self.assertEqual(clock["name"], "sooner")
        self.assertEqual(clock["at"], "2026-01-20T00:00:00Z")
        self.assertEqual(clock["remaining_seconds"], 302400)
        self.assertEqual(clock["remaining"], "84:00:00")

    def test_iana_deadline_counts_from_the_zone(self):
        _found, packet = self.packet_with_config(
            "requesters:\n  hub:\n    repos: [acme/widgets]\n"
            "    deadlines:\n"
            "      release: 2026-01-20 00:00 America/Chicago\n"
        )
        clock = packet["clocks"]["deadline"]
        self.assertEqual(clock["at"], "2026-01-20T06:00:00Z")

    def test_all_deadlines_passed_is_a_named_absence(self):
        _found, packet = self.packet_with_config(
            "requesters:\n  hub:\n    repos: [acme/widgets]\n"
            "    deadlines:\n"
            "      gone: 2026-01-01T00:00:00Z\n"
        )
        clock = packet["clocks"]["deadline"]
        self.assertEqual(clock["state"], "all-passed")
        self.assertEqual(
            clock["nearest_past"],
            {"name": "gone", "at": "2026-01-01T00:00:00Z"},
        )

    def test_no_deadlines_declared_is_a_named_absence(self):
        _found, packet = self.packet_with_config(
            "repos: [acme/widgets]\n", marks={"hub": {"acme/widgets": T0}}
        )
        self.assertEqual(
            packet["clocks"]["deadline"], {"state": "none-declared"}
        )

    def test_profile_deadlines_replace_the_top_level_map(self):
        _found, packet = self.packet_with_config(
            "deadlines:\n  stale: 2026-01-01T00:00:00Z\n"
            "requesters:\n  hub:\n    repos: [acme/widgets]\n"
            "    deadlines:\n"
            "      live one: 2026-01-20T00:00:00Z\n"
        )
        clock = packet["clocks"]["deadline"]
        self.assertEqual(clock["state"], "live")
        self.assertEqual(clock["name"], "live one")

    def test_bad_deadline_is_a_config_refusal(self):
        found, packet = self.packet_with_config(
            "requesters:\n  hub:\n    repos: [acme/widgets]\n"
            "    deadlines:\n"
            "      vague: next Friday\n"
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "bad-config")
        self.assertIsNone(packet)

    def test_since_last_report_measures_the_pre_advance_watermark(self):
        _found, packet = self.packet_with_config(
            "repos: [acme/widgets]\n",
            marks={"hub": {"acme/widgets": T0}},
        )
        clock = packet["clocks"]["since_last_report"]
        self.assertEqual(clock["state"], "measured")
        self.assertEqual(clock["seconds"], 561600)
        self.assertEqual(clock["elapsed"], "156:00:00")
        self.assertEqual(clock["previous_run_at"], T0)
        self.assertIn("status-watermarks.json", clock["source"])

    def test_first_run_carries_the_absence(self):
        _found, packet = self.packet_with_config("repos: [acme/widgets]\n")
        clock = packet["clocks"]["since_last_report"]
        self.assertEqual(clock["state"], "first-run")


class StateMemoryTests(unittest.TestCase):
    def test_run_records_the_roadmap_memory_beside_the_watermarks(self):
        tmp, root = report_tree()
        self.addCleanup(tmp.cleanup)
        seed_state(root, {"hub": {"acme/widgets": T0}})
        found, _packet = run_packet(root, clean_gh(), requester="hub")
        self.assertEqual(found.status, "PASS")
        state = read_state(root)
        self.assertEqual(state["version"], 3)
        self.assertEqual(
            state["roadmaps"]["hub"]["acme/widgets"],
            {"done": 1, "total": 2, "percent": 50},
        )
        self.assertEqual(
            state["watermarks"]["hub"]["acme/widgets"],
            "2026-01-16T12:00:00Z",
        )

    def test_version_1_state_reads_as_an_empty_memory(self):
        tmp, root = make_tree()
        self.addCleanup(tmp.cleanup)
        seed_state(root, {"hub": {"acme/widgets": T0}}, version=1)
        marks, memory, problem = statuspacket.load_state(root)
        self.assertEqual(problem, "")
        self.assertEqual(marks, {"hub": {"acme/widgets": T0}})
        self.assertEqual(memory, {})

    def test_save_watermarks_preserves_the_memory(self):
        tmp, root = make_tree()
        self.addCleanup(tmp.cleanup)
        memory = {"hub": {"acme/widgets": {"done": 1, "total": 2, "percent": 50}}}
        seed_state(root, {"hub": {"acme/widgets": T0}}, roadmaps=memory)
        statuspacket.save_watermarks(root, {"hub": {"acme/widgets": NOW_ISO}})
        _marks, loaded, problem = statuspacket.load_state(root)
        self.assertEqual(problem, "")
        self.assertEqual(loaded, memory)
