from statusgaugeskit import *  # noqa: F401,F403
import json
import unittest
from gameright.core import definitions, found, mcp, statusgauges, statuspacket, statustool
from gameright.core.statuspacket import build_packet
from gameright.core.statusreport import build_report
from statusgaugeskit import BADGE_AGREE, BADGE_DIVERGED, FakeGh, NOW, REMOTE_SHA, REPORT_CHECKPOINT, REPORT_CONFIG, ROADMAP, T0, github_api, issue, make_tree, patched, pr


class PacketPathTests(unittest.TestCase):
    def setUp(self):
        self.tmp, self.root = make_tree()
        self.addCleanup(self.tmp.cleanup)
        state = {
            "version": 1,
            "watermarks": {"default": {"acme/widgets": T0}},
        }
        path = self.root / "design" / "status-watermarks.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(state), encoding="utf-8")
        (self.root / "design" / "status.yaml").write_text(
            "read: github\n", encoding="utf-8"
        )

    def _packet(self, gh, **kwargs):
        kwargs.setdefault("now", NOW)
        kwargs.setdefault("repos_override", ["acme/widgets"])
        gh_patch, packet_path_patch, gauges_path_patch, pypi_patch = patched(gh)
        with gh_patch, packet_path_patch, gauges_path_patch, pypi_patch:
            return build_packet(self.root, **kwargs)

    def test_a_plain_packet_carries_no_gauges_section(self):
        gh = FakeGh(
            issues={"acme/widgets": [issue(1)]},
            prs={"acme/widgets": []},
            api=github_api(),
        )
        _found, packet = self._packet(gh)
        self.assertNotIn("gauges", packet)

    def test_the_packet_path_names_a_divergence(self):
        gh = FakeGh(
            issues={"acme/widgets": [issue(1)]},
            prs={"acme/widgets": []},
            api=github_api(badge=BADGE_DIVERGED),
        )
        _found, packet = self._packet(gh, gauges=True)
        gauges = packet["gauges"]
        self.assertEqual(gauges["state"], "diverged")
        (entry,) = gauges["repos"]
        self.assertEqual(entry["packet"]["done"], 2)
        self.assertEqual(entry["badge"]["done"], 1)

    def test_the_packet_path_states_agreement(self):
        gh = FakeGh(
            issues={"acme/widgets": [issue(1)]},
            prs={"acme/widgets": []},
            api=github_api(),
        )
        _found, packet = self._packet(gh, gauges=True)
        self.assertEqual(packet["gauges"]["state"], "sound")


class ReportPathTests(unittest.TestCase):
    def _tree(self, badge):
        files = {
            "design/status.yaml": REPORT_CONFIG,
            "checkout/design/roadmap.yaml": ROADMAP,
            "checkpoint.md": REPORT_CHECKPOINT,
        }
        if badge is not None:
            files["checkout/roadmap-badge.json"] = badge
        tmp, root = make_tree(files)
        state = {
            "version": 2,
            "watermarks": {"hub": {"acme/widgets": "2026-01-15T12:00:00Z"}},
            "roadmaps": {
                "hub": {
                    "acme/widgets": {"done": 1, "total": 3, "percent": 33}
                }
            },
        }
        (root / "design" / "status-watermarks.json").write_text(
            json.dumps(state), encoding="utf-8"
        )
        return tmp, root

    def _report(self, root, gh):
        gh_patch, packet_path_patch, gauges_path_patch, pypi_patch = patched(gh)
        with gh_patch, packet_path_patch, gauges_path_patch, pypi_patch:
            return build_report(root, requester="hub", now=NOW)

    def test_the_report_renders_the_gauges_and_carries_fields(self):
        tmp, root = self._tree(BADGE_DIVERGED)
        self.addCleanup(tmp.cleanup)
        gh = FakeGh(
            issues={"acme/widgets": [issue(1)]},
            prs={"acme/widgets": [pr(10)]},
            api={
                "repos/acme/widgets": {"default_branch": "main"},
                "repos/acme/widgets/commits/main": {"sha": REMOTE_SHA},
            },
        )
        found, text = self._report(root, gh)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["gauges_check"], "diverged")
        self.assertEqual(found.fields["gauges_diverged"], 1)
        self.assertEqual(found.fields["gauges_unmeasured"], 0)
        self.assertIn("Gauges check:", text)
        self.assertIn("1 of 3 done (33%)", text)
        # The plain (non-git) checkout is named unversioned.
        self.assertIn("Read paths:", text)
        self.assertIn("not a git checkout", text)

    def test_the_report_states_sound_gauges(self):
        tmp, root = self._tree(BADGE_AGREE)
        self.addCleanup(tmp.cleanup)
        gh = FakeGh(
            issues={"acme/widgets": [issue(1)]},
            prs={"acme/widgets": [pr(10)]},
            api={
                "repos/acme/widgets": {"default_branch": "main"},
                "repos/acme/widgets/commits/main": {"sha": REMOTE_SHA},
            },
        )
        found, text = self._report(root, gh)
        self.assertEqual(found.status, "PASS")
        # The badge agrees; the unversioned checkout still
        # flags the section — named, not silent.
        self.assertEqual(found.fields["gauges_check"], "flagged")
        self.assertEqual(found.fields["gauges_diverged"], 0)
        self.assertIn("Gauges check:", text)


if __name__ == "__main__":
    unittest.main()
