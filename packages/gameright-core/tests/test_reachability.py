"""Reachability (issue #948): offline as a named posture.

The pins: the probe is taken once per process and memoised;
a degrading surface names the posture only when the probe
says unreachable — the packet's tool section carries
``posture: offline`` and its sentence names the posture as
the cause, setup install's no-source verdict names it, and
a board gauge's unanswered problem names it — while a read
that fails with the network answering keeps its standing
words and carries no posture anywhere.
"""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import reachability, setupinstall, statusgauges, statustool


class ProbeCase(unittest.TestCase):
    """A case with the probe seam in its hand: ``self.up``
    decides the probe's answer, and the memo is reset
    around every test so no answer leaks between them."""

    up = True

    def setUp(self):
        reachability.reset()
        patcher = mock.patch.object(
            reachability, "_probe_read", lambda: self.up
        )
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(reachability.reset)


class ProbeTests(ProbeCase):
    up = False

    def test_probe_is_taken_once(self):
        calls = []
        with mock.patch.object(
            reachability, "_probe_read",
            lambda: calls.append(1) or False,
        ):
            reachability.reset()
            self.assertFalse(reachability.reachable())
            self.assertTrue(reachability.offline())
            self.assertFalse(reachability.reachable())
        self.assertEqual(len(calls), 1)

    def test_posture_line_names_the_posture(self):
        self.assertTrue(
            reachability.posture_line().startswith("offline:")
        )


class ToolSectionOfflineTests(ProbeCase):
    up = False

    def test_unknown_read_names_the_posture(self):
        with mock.patch.object(statustool, "_pypi_read", return_value=None):
            section = statustool.section_for_packet("0.3.4")
        self.assertEqual(section["state"], "unknown")
        self.assertEqual(section["posture"], "offline")
        line = statustool.section_line(section)
        self.assertIn("offline: the network is unreachable", line)
        self.assertIn("unknown, not zero", line)


class ToolSectionReachableTests(ProbeCase):
    up = True

    def test_failed_read_names_no_posture(self):
        with mock.patch.object(statustool, "_pypi_read", return_value=None):
            section = statustool.section_for_packet("0.3.4")
        self.assertEqual(section["state"], "unknown")
        self.assertNotIn("posture", section)
        line = statustool.section_line(section)
        self.assertNotIn("offline", line)
        self.assertIn("was not read this run", line)


class InstallCheckOfflineTests(ProbeCase):
    up = False

    def test_no_source_verdict_names_the_posture(self):
        with mock.patch.object(
            setupinstall, "_checkout_version", return_value=None
        ), mock.patch.object(
            setupinstall, "_published_latest", return_value=None
        ), mock.patch.object(
            setupinstall, "_installed_versions",
            return_value={"gameright-core": "0.3.4"},
        ):
            found = setupinstall.build_install_check(Path("/nonexistent"))
        self.assertEqual(found.fields.get("posture"), "offline")
        self.assertIn(
            "offline: the network is unreachable",
            "\n".join(found.lines),
        )


class InstallCheckReachableTests(ProbeCase):
    up = True

    def test_no_source_verdict_names_no_posture(self):
        with mock.patch.object(
            setupinstall, "_checkout_version", return_value=None
        ), mock.patch.object(
            setupinstall, "_published_latest", return_value=None
        ), mock.patch.object(
            setupinstall, "_installed_versions",
            return_value={"gameright-core": "0.3.4"},
        ):
            found = setupinstall.build_install_check(Path("/nonexistent"))
        self.assertNotIn("posture", found.fields)
        self.assertNotIn("offline", "\n".join(found.lines))


class RemoteHeadOfflineTests(ProbeCase):
    up = False

    def test_unanswered_read_names_the_posture(self):
        with mock.patch.object(
            statusgauges.ghseam, "_gh_on_path", return_value=True
        ), mock.patch.object(
            statusgauges.ghseam, "_gh_json", return_value=None
        ):
            _ref, _sha, problem = statusgauges._remote_head("owner/repo")
        self.assertIn("GitHub did not name", problem)
        self.assertTrue(
            problem.endswith("— offline: the network is unreachable")
        )


class RemoteHeadReachableTests(ProbeCase):
    up = True

    def test_unanswered_read_keeps_its_words(self):
        with mock.patch.object(
            statusgauges.ghseam, "_gh_on_path", return_value=True
        ), mock.patch.object(
            statusgauges.ghseam, "_gh_json", return_value=None
        ):
            _ref, _sha, problem = statusgauges._remote_head("owner/repo")
        self.assertEqual(
            problem, "GitHub did not name owner/repo's default branch"
        )


if __name__ == "__main__":
    unittest.main()
