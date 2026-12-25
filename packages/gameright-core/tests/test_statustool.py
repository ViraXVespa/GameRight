"""``gameright.core.statustool`` tests (issue #566): the tool
section's states, its sentence on both surfaces, and the
degradation honesty — the published figure read through the
module's PyPI seam, patched in every test, so no test ever
touches the network.
"""
import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import found, statuspacket, statusreport, statustool
from gameright.core.statuspacket import build_packet

NOW = datetime(2026, 1, 16, 12, 0, 0, tzinfo=timezone.utc)


def published(latest, versions):
    return {"latest": latest, "versions": versions}


def section(running, read):
    with mock.patch.object(statustool, "_pypi_read", lambda dist: read):
        return statustool.section_for_packet(running=running)


class VersionKeyTests(unittest.TestCase):
    def test_strict_semver_orders(self):
        self.assertEqual(statustool._version_key("0.3.2"), (0, 3, 2))
        self.assertLess(
            statustool._version_key("0.2.0"), statustool._version_key("0.3.2")
        )
        self.assertLess(
            statustool._version_key("0.3.2"), statustool._version_key("0.3.10")
        )

    def test_anything_else_is_unorderable(self):
        for text in ("0.3", "0.3.2rc1", "v0.3.2", "", None, 32):
            self.assertIsNone(statustool._version_key(text), text)


class SectionTests(unittest.TestCase):
    def test_current_states_its_zero(self):
        result = section(
            "0.3.2", published("0.3.2", ["0.3.0", "0.3.1", "0.3.2"])
        )
        self.assertEqual(
            result,
            {
                "package": "gameright-core",
                "version": "0.3.2",
                "published": "0.3.2",
                "releases_behind": 0,
                "state": "current",
            },
        )

    def test_behind_counts_the_published_releases_between(self):
        result = section(
            "0.2.0",
            published(
                "0.3.2", ["0.1.0", "0.2.0", "0.2.1", "0.3.0", "0.3.1", "0.3.2"]
            ),
        )
        self.assertEqual(result["state"], "behind")
        self.assertEqual(result["published"], "0.3.2")
        self.assertEqual(result["releases_behind"], 4)

    def test_ahead_is_named_not_rounded_to_current(self):
        result = section("0.3.3", published("0.3.2", ["0.3.1", "0.3.2"]))
        self.assertEqual(result["state"], "ahead")
        self.assertEqual(result["releases_behind"], 0)
        self.assertEqual(result["published"], "0.3.2")

    def test_unread_published_figure_is_unknown_never_zero(self):
        result = section("0.2.0", None)
        self.assertEqual(result["state"], "unknown")
        self.assertIsNone(result["published"])
        self.assertIsNone(result["releases_behind"])
        self.assertEqual(result["version"], "0.2.0")

    def test_unorderable_running_version_is_unknown(self):
        result = section("0.3", published("0.3.2", ["0.3.2"]))
        self.assertEqual(result["state"], "unknown")
        self.assertIsNone(result["releases_behind"])

    def test_default_running_is_this_build(self):
        with mock.patch.object(
            statustool, "_pypi_read", lambda dist: None
        ):
            result = statustool.section_for_packet()
        self.assertEqual(result["version"], statustool.__version__)


class LineTests(unittest.TestCase):
    def test_current_line_states_the_zero(self):
        line = statustool.section_line(
            section("0.3.2", published("0.3.2", ["0.3.2"]))
        )
        self.assertEqual(
            line, "gameright 0.3.2 — the current published release; no lag."
        )

    def test_behind_line_names_the_lag_with_its_numbers(self):
        line = statustool.section_line(
            section(
                "0.2.0",
                published("0.3.2", ["0.2.0", "0.2.1", "0.3.0", "0.3.1", "0.3.2"]),
            )
        )
        self.assertEqual(
            line, "gameright 0.2.0 — 4 published releases behind current (0.3.2)."
        )

    def test_one_release_behind_is_singular(self):
        line = statustool.section_line(
            section("0.3.1", published("0.3.2", ["0.3.1", "0.3.2"]))
        )
        self.assertEqual(
            line, "gameright 0.3.1 — 1 published release behind current (0.3.2)."
        )

    def test_ahead_line(self):
        line = statustool.section_line(
            section("0.3.3", published("0.3.2", ["0.3.2"]))
        )
        self.assertEqual(
            line,
            "gameright 0.3.3 — ahead of the current published release "
            "(0.3.2); this build is not a published release.",
        )

    def test_unknown_line_names_the_absence(self):
        line = statustool.section_line(section("0.2.0", None))
        self.assertEqual(
            line,
            "gameright 0.2.0 — the current published release was not "
            "read this run, so the distance from current is unknown, "
            "not zero.",
        )


class FakeGh:
    """An empty board: every read answers an empty list."""

    def __call__(self, *args):
        return json.dumps([])


def run_packet(root, read, **kwargs):
    kwargs.setdefault("now", NOW)
    with mock.patch.object(found, "_gh", FakeGh()), mock.patch.object(
        statuspacket.ghseam, "_gh_on_path", lambda: True
    ), mock.patch.object(statustool, "_pypi_read", lambda dist: read):
        return build_packet(root, **kwargs)


class PacketSurfaceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def test_packet_carries_the_tool_section_and_its_line(self):
        found, packet = run_packet(
            self.root,
            published("0.3.2", ["0.2.0", "0.3.0", "0.3.2"]),
            repos_override=["acme/widgets"],
        )
        self.assertEqual(found.status, "PASS")
        tool = packet["tool"]
        self.assertEqual(tool["version"], statustool.__version__)
        self.assertEqual(tool["published"], "0.3.2")
        self.assertIn(statustool.section_line(tool), found.lines)

    def test_up_to_date_case_is_stated_not_omitted(self):
        running = statustool.__version__
        found, packet = run_packet(
            self.root,
            published(running, [running]),
            repos_override=["acme/widgets"],
        )
        self.assertEqual(packet["tool"]["state"], "current")
        self.assertEqual(packet["tool"]["releases_behind"], 0)
        self.assertIn(
            f"gameright {running} — the current published release; no lag.",
            found.lines,
        )


def render_packet(tool):
    packet = {
        "clocks": {
            "deadline": {"state": "live", "remaining": "10:00:00"},
            "since_last_report": {"state": "measured", "elapsed": "1:00:00"},
        },
        "repos": [
            {
                "repo": "acme/widgets",
                "read": "ok",
                "window": {"baseline": True},
                "roadmap": {"percent": 50, "done": 1, "total": 2},
                "issues": {"new_count": 0, "closed_count": 0, "remaining_open": 0},
                "prs": {"merged_count": 0, "open_count": 0},
            }
        ],
    }
    if tool is not None:
        packet["tool"] = tool
    return packet


class ReportSurfaceTests(unittest.TestCase):
    def test_report_prints_the_tool_line_under_the_clocks(self):
        tool = section("0.3.1", published("0.3.2", ["0.3.1", "0.3.2"]))
        lines, problem = statusreport._render(render_packet(tool), [], {}, {})
        self.assertEqual(problem, "")
        self.assertEqual(
            lines[2], "gameright 0.3.1 — 1 published release behind current (0.3.2)."
        )
        self.assertEqual(lines[3], "")

    def test_a_packet_without_the_section_prints_no_line(self):
        lines, problem = statusreport._render(render_packet(None), [], {}, {})
        self.assertEqual(problem, "")
        self.assertEqual(lines[2], "")
        self.assertEqual(lines[3], "Active Work:")


if __name__ == "__main__":
    unittest.main()
