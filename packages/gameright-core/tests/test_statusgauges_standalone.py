from statusgaugeskit import *  # noqa: F401,F403
import io
import unittest
from types import SimpleNamespace
from gameright.core import definitions, found, mcp, statusgauges, statuspacket, statustool
from gameright.core.contract import DEFAULT_MAX_LINES, Reporter
from gameright.core.registry import Context, Registry
from gameright.core.statusgauges import (
    checkout_state,
    compute_section,
    gauge_entry,
    parse_badge,
    run_gauges_check,
    section_lines,
)
from statusgaugeskit import BADGE_DIVERGED, FakeGh, GITHUB_CONFIG, NOW, github_api, issue, make_tree, patched


class StandaloneTests(unittest.TestCase):
    def _run(self, root, gh, **kwargs):
        kwargs.setdefault("now", NOW)
        gh_patch, packet_path_patch, gauges_path_patch, pypi_patch = patched(gh)
        with gh_patch, packet_path_patch, gauges_path_patch, pypi_patch:
            return run_gauges_check(root, **kwargs)

    def test_a_diverged_badge_fails_and_names_both_figures(self):
        tmp, root = make_tree({"design/status.yaml": GITHUB_CONFIG})
        self.addCleanup(tmp.cleanup)
        gh = FakeGh(
            issues={"acme/widgets": [issue(1)]},
            prs={"acme/widgets": []},
            api=github_api(badge=BADGE_DIVERGED),
        )
        found, section = self._run(root, gh)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "diverged")
        self.assertEqual(found.fields["diverged"], 1)
        text = "\n".join(found.lines)
        self.assertIn("2 of 3 done (67%)", text)
        self.assertIn("1 of 3 done (33%)", text)
        # The standalone writes nothing: no state file appears.
        self.assertFalse(
            (root / "design" / "status-watermarks.json").exists()
        )

    def test_agreement_is_sound_and_passes(self):
        tmp, root = make_tree({"design/status.yaml": GITHUB_CONFIG})
        self.addCleanup(tmp.cleanup)
        gh = FakeGh(
            issues={"acme/widgets": [issue(1)]},
            prs={"acme/widgets": []},
            api=github_api(),
        )
        found, section = self._run(root, gh)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(section["state"], "sound")

    def test_an_absent_badge_is_unmeasured_not_a_failure(self):
        tmp, root = make_tree({"design/status.yaml": GITHUB_CONFIG})
        self.addCleanup(tmp.cleanup)
        gh = FakeGh(
            issues={"acme/widgets": [issue(1)]},
            prs={"acme/widgets": []},
            api=github_api(badge=None),
        )
        found, section = self._run(root, gh)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(section["state"], "flagged")
        self.assertEqual(found.fields["unmeasured"], 1)
        self.assertIn("UNMEASURED", "\n".join(found.lines))

    def test_a_missing_configured_checkout_is_named(self):
        config = (
            "read: github\nrepos:\n  - acme/widgets\n"
            "checkouts:\n  acme/widgets: /nonexistent/widgets\n"
        )
        tmp, root = make_tree({"design/status.yaml": config})
        self.addCleanup(tmp.cleanup)
        gh = FakeGh(
            issues={"acme/widgets": [issue(1)]},
            prs={"acme/widgets": []},
            api=github_api(),
        )
        found, section = self._run(root, gh)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(section["state"], "flagged")
        (entry,) = section["checkouts"]
        self.assertEqual(entry["state"], "missing")
        self.assertIn(
            "/nonexistent/widgets", "\n".join(found.lines)
        )

    def test_an_unread_board_fails_as_unverified(self):
        tmp, root = make_tree({"design/status.yaml": GITHUB_CONFIG})
        self.addCleanup(tmp.cleanup)
        gh = FakeGh(
            issues={"acme/widgets": None},
            prs={"acme/widgets": []},
            api=github_api(),
        )
        found, section = self._run(root, gh)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(section["state"], "partial")
        self.assertIn("unverified", "\n".join(found.lines))

    def test_a_seeded_watermark_file_is_untouched(self):
        tmp, root = make_tree({"design/status.yaml": GITHUB_CONFIG})
        self.addCleanup(tmp.cleanup)
        state = root / "design" / "status-watermarks.json"
        state.write_text('{"version": 1, "watermarks": {}}\n', encoding="utf-8")
        before = state.read_bytes()
        gh = FakeGh(
            issues={"acme/widgets": [issue(1)]},
            prs={"acme/widgets": []},
            api=github_api(),
        )
        self._run(root, gh)
        self.assertEqual(state.read_bytes(), before)

    def test_a_bad_config_refuses_before_any_read(self):
        tmp, root = make_tree(
            {"design/status.yaml": "nonsense: 1\n"}
        )
        self.addCleanup(tmp.cleanup)
        found, section = self._run(root, FakeGh())
        self.assertEqual(found.status, "FAIL")
        self.assertIsNone(section)
        self.assertEqual(found.fields["error"], "bad-config")

    def test_an_empty_pool_refuses(self):
        tmp, root = make_tree({"design/status.yaml": "mode: rolling\n"})
        self.addCleanup(tmp.cleanup)
        found, section = self._run(root, FakeGh())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "no-repos")


class RegistrationTests(unittest.TestCase):
    def test_the_command_is_registered_and_read_classified(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "gauges-check")
        self.assertEqual(mcp.ACCESS["status gauges-check"], "read")

    def test_the_about_output_still_fits_its_budget(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "about")
        stream = io.StringIO()
        out = Reporter(stream)
        ctx = Context(command, SimpleNamespace(), out, registry)
        definitions.about(ctx)
        self.assertLessEqual(len(out.buffered), DEFAULT_MAX_LINES)
        self.assertTrue(
            any("gauges-check" in line for line in out.buffered)
        )
