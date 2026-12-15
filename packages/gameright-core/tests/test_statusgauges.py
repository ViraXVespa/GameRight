"""The roadmap gauges (issue #511): the badge parse and its
defects, the per-repo gauge verdicts, the configured
checkouts' measured states (missing, unversioned, current,
behind, ahead, diverged, unmeasured), the section's states,
the standalone run's refusals and its untouched watermarks,
the packet path's structured section, and the report path's
rendered lines and fields.

Every GitHub read is fixture output injected by patching the
gh seams, as in test_statuspacket; the checkout states stand
on real git repositories built in the test tree. Windows are
pinned by passing an explicit run instant. No test touches
the network or the live hub state.
"""
import base64
import io
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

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
from gameright.core.statuspacket import build_packet
from gameright.core.statusreport import build_report

NOW = datetime(2026, 1, 16, 12, 0, 0, tzinfo=timezone.utc)
T0 = "2026-01-10T00:00:00Z"
REMOTE_SHA = "f" * 40

ROADMAP = """\
milestones:
  M1: Core

items:
  - id: a
    title: A
    milestone: M1
    status: done
  - id: b
    title: B
    milestone: M1
    status: done
  - id: c
    title: C
    milestone: M1
    status: planned
"""

BADGE_AGREE = json.dumps(
    {
        "schemaVersion": 1, "label": "roadmap",
        "message": "2 of 3 done · 67%", "color": "orange",
    }
)
BADGE_DIVERGED = json.dumps(
    {
        "schemaVersion": 1, "label": "roadmap",
        "message": "1 of 3 done · 33%", "color": "red",
    }
)
BLOB_SHA = "1a8e1eddb5137ffb4aaf0c8d5918e7e929dc82c1"
BADGE_SHA = "2b8e1eddb5137ffb4aaf0c8d5918e7e929dc82c2"


def issue(number, state="OPEN", created="2026-01-01T00:00:00Z", closed=None):
    return {
        "number": number, "title": f"Issue {number}", "state": state,
        "createdAt": created, "closedAt": closed,
    }


def pr(number, state="OPEN", created="2026-01-01T00:00:00Z", merged=None):
    return {
        "number": number, "title": f"PR {number}", "state": state,
        "createdAt": created, "mergedAt": merged,
    }


def blob(text, sha):
    raw = text.encode("utf-8")
    return {
        "sha": sha, "size": len(raw),
        "content": base64.b64encode(raw).decode("ascii"),
    }


class FakeGh:
    """The seams' fixture: list reads by repo (a repo mapped
    to None answers None, as a failed read does) plus the
    `gh api` calls the roadmap, badge and remote-head reads
    make — answers per URL path from ``api``; a path outside
    the map answers None, as a failed gh call does."""

    def __init__(self, issues=None, prs=None, api=None):
        self.issues = issues or {}
        self.prs = prs or {}
        self.api = api or {}

    def __call__(self, *args):
        if args[0] == "api":
            if args[1] not in self.api:
                return None
            return json.dumps(self.api[args[1]])
        verb = args[0]
        repo = args[args.index("--repo") + 1]
        data = (self.issues if verb == "issue" else self.prs).get(repo, [])
        if data is None:
            return None
        return json.dumps(data)


def github_api(badge=BADGE_AGREE, repo="acme/widgets", remote=REMOTE_SHA):
    """The api fixture map for one repo: its roadmap and
    badge on the default branch, and the branch's head."""
    api = {
        f"repos/{repo}": {"default_branch": "main"},
        f"repos/{repo}/contents/design/roadmap.yaml": blob(ROADMAP, BLOB_SHA),
        f"repos/{repo}/commits/main": {"sha": remote},
    }
    if badge is not None:
        api[f"repos/{repo}/contents/roadmap-badge.json"] = blob(
            badge, BADGE_SHA
        )
        api[f"repos/{repo}/contents"] = [
            {"name": "roadmap-badge.json", "type": "file"},
            {"name": "design", "type": "dir"},
        ]
    else:
        api[f"repos/{repo}/contents"] = [
            {"name": "design", "type": "dir"},
        ]
    return api


def _current_published(dist):
    """The PyPI seam's fixture (issue #566): the running build
    is the current published release, so packet builds in this
    suite never touch the network and the tool section's state
    is deterministic."""
    return {
        "latest": statustool.__version__,
        "versions": [statustool.__version__],
    }

def patched(gh):
    return (
        mock.patch.object(found, "_gh", gh),
        mock.patch.object(statuspacket, "_gh_on_path", lambda: True),
        mock.patch.object(statusgauges, "_gh_on_path", lambda: True),
        mock.patch.object(statustool, "_pypi_read", _current_published),
    )


def make_tree(files=None):
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    for rel, text in (files or {}).items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp, root


def make_git_checkout(root, name="co"):
    """A real one-commit git checkout under the tree; its
    HEAD sha is the test's local head."""
    path = root / name
    path.mkdir(parents=True)

    def git(*args):
        return subprocess.run(
            ["git", "-C", str(path), *args],
            check=True, capture_output=True, text=True,
        )

    git("init", "-q")
    git("config", "user.email", "test@example.com")
    git("config", "user.name", "Test")
    (path / "file.txt").write_text("x\n", encoding="utf-8")
    git("add", ".")
    git("commit", "-q", "-m", "one")
    return path, git("rev-parse", "HEAD").stdout.strip()


class BadgeParseTests(unittest.TestCase):
    def test_the_render_shape_parses(self):
        badge, defect = parse_badge(BADGE_AGREE)
        self.assertEqual(defect, "")
        self.assertEqual(
            badge, {"done": 2, "total": 3, "percent": 67}
        )

    def test_non_json_is_a_defect(self):
        badge, defect = parse_badge("not json")
        self.assertIsNone(badge)
        self.assertIn("not JSON", defect)

    def test_a_missing_message_is_a_defect(self):
        badge, defect = parse_badge(json.dumps({"label": "roadmap"}))
        self.assertIsNone(badge)
        self.assertIn("no message", defect)

    def test_an_off_shape_message_is_a_defect(self):
        badge, defect = parse_badge(
            json.dumps({"message": "halfway there"})
        )
        self.assertIsNone(badge)
        self.assertIn("not the render's", defect)


class GaugeEntryTests(unittest.TestCase):
    ROADMAP_SECTION = {
        "done": 2, "total": 3, "percent": 67,
        "github": {"ref": "main", "sha": BLOB_SHA},
    }

    def test_agreement(self):
        entry = gauge_entry(
            "acme/widgets", self.ROADMAP_SECTION,
            {"done": 2, "total": 3, "percent": 67, "sha": BADGE_SHA},
            "read", "",
        )
        self.assertEqual(entry["verdict"], "agree")
        self.assertEqual(entry["badge"]["sha"], BADGE_SHA)
        self.assertEqual(
            entry["packet_source"], "github main@1a8e1eddb513"
        )

    def test_a_forced_divergence_names_both_figures(self):
        entry = gauge_entry(
            "acme/widgets", self.ROADMAP_SECTION,
            {"done": 1, "total": 3, "percent": 33},
            "read", "",
        )
        self.assertEqual(entry["verdict"], "diverged")
        (line,) = [
            line for line in section_lines(
                compute_section([entry], [], NOW)
            )
            if "figures disagree" in line
        ]
        self.assertIn("2 of 3 done (67%)", line)
        self.assertIn("1 of 3 done (33%)", line)
        self.assertIn("github main@1a8e1eddb513", line)

    def test_an_absent_badge_is_unmeasured_with_its_reason(self):
        entry = gauge_entry(
            "acme/widgets", self.ROADMAP_SECTION, None, "absent", ""
        )
        self.assertEqual(entry["verdict"], "unmeasured")
        self.assertIn("no committed roadmap-badge.json", entry["reason"])
        self.assertNotIn("badge", entry)

    def test_a_failed_badge_read_is_unmeasured_with_its_reason(self):
        entry = gauge_entry(
            "acme/widgets", self.ROADMAP_SECTION, None, "failed",
            "the GitHub read of roadmap-badge.json failed",
        )
        self.assertEqual(entry["verdict"], "unmeasured")
        self.assertIn("failed", entry["reason"])


class CheckoutStateTests(unittest.TestCase):
    def setUp(self):
        self.tmp, self.root = make_tree()
        self.addCleanup(self.tmp.cleanup)

    def test_a_missing_path_is_named_missing(self):
        entry = checkout_state(
            self.root, "acme/widgets", "nope", ("main", REMOTE_SHA, "")
        )
        self.assertEqual(entry["state"], "missing")
        self.assertTrue(entry["path"].endswith("nope"))

    def test_a_plain_folder_is_unversioned(self):
        (self.root / "plain").mkdir()
        entry = checkout_state(
            self.root, "acme/widgets", "plain", ("main", REMOTE_SHA, "")
        )
        self.assertEqual(entry["state"], "unversioned")

    def test_a_current_checkout(self):
        path, head = make_git_checkout(self.root)
        entry = checkout_state(
            self.root, "acme/widgets", str(path), ("main", head, "")
        )
        self.assertEqual(entry["state"], "current")
        self.assertEqual(entry["head"], head)

    def test_a_behind_checkout_is_measured(self):
        path, head = make_git_checkout(self.root)
        api = {
            f"repos/acme/widgets/compare/{head}...{REMOTE_SHA}": {
                "ahead_by": 0, "behind_by": 3,
            }
        }
        gh = FakeGh(api=api)
        with mock.patch.object(found, "_gh", gh):
            entry = checkout_state(
                self.root, "acme/widgets", str(path),
                ("main", REMOTE_SHA, ""),
            )
        self.assertEqual(entry["state"], "behind")
        self.assertEqual(entry["behind"], 3)
        (line,) = [
            line for line in section_lines(
                compute_section([], [entry], NOW)
            )
            if "behind" in line
        ]
        self.assertIn("3 commit(s) behind main@", line)
        self.assertIn(str(path), line)

    def test_ahead_and_diverged(self):
        path, head = make_git_checkout(self.root)
        for counts, state in (
            ({"ahead_by": 2, "behind_by": 0}, "ahead"),
            ({"ahead_by": 2, "behind_by": 5}, "diverged"),
        ):
            api = {
                f"repos/acme/widgets/compare/{head}...{REMOTE_SHA}": counts
            }
            with mock.patch.object(found, "_gh", FakeGh(api=api)):
                entry = checkout_state(
                    self.root, "acme/widgets", str(path),
                    ("main", REMOTE_SHA, ""),
                )
            self.assertEqual(entry["state"], state, counts)

    def test_an_unread_remote_leaves_the_state_unmeasured(self):
        path, _head = make_git_checkout(self.root)
        entry = checkout_state(
            self.root, "acme/widgets", str(path),
            (None, None, "GitHub did not name the default branch"),
        )
        self.assertEqual(entry["state"], "unmeasured")
        self.assertIn("default branch", entry["reason"])

    def test_an_unanswered_compare_leaves_the_state_unmeasured(self):
        path, _head = make_git_checkout(self.root)
        with mock.patch.object(found, "_gh", FakeGh(api={})):
            entry = checkout_state(
                self.root, "acme/widgets", str(path),
                ("main", REMOTE_SHA, ""),
            )
        self.assertEqual(entry["state"], "unmeasured")
        self.assertIn("compare", entry["reason"])


class SectionStateTests(unittest.TestCase):
    def test_the_sound_state(self):
        section = compute_section(
            [{"repo": "acme/widgets", "verdict": "agree"}], [], NOW
        )
        self.assertEqual(section["state"], "sound")
        self.assertIn("sound", section_lines(section)[-1])

    def test_divergence_outranks_the_rest(self):
        section = compute_section(
            [
                {"repo": "acme/widgets", "verdict": "diverged",
                 "packet": {"done": 2, "total": 3, "percent": 67},
                 "badge": {"done": 1, "total": 3, "percent": 33}},
                {"repo": "acme/gadgets", "verdict": "unverified",
                 "problem": "no read"},
            ],
            [{"repo": "acme/widgets", "path": "/x", "state": "missing"}],
            NOW,
        )
        self.assertEqual(section["state"], "diverged")

    def test_an_unread_board_is_partial(self):
        section = compute_section(
            [{"repo": "acme/widgets", "verdict": "unverified",
              "problem": "no read"}],
            [], NOW,
        )
        self.assertEqual(section["state"], "partial")

    def test_a_missing_checkout_flags(self):
        section = compute_section(
            [{"repo": "acme/widgets", "verdict": "agree"}],
            [{"repo": "acme/widgets", "path": "/x", "state": "missing"}],
            NOW,
        )
        self.assertEqual(section["state"], "flagged")
        self.assertEqual(section["counts"]["checkouts_flagged"], 1)
        self.assertTrue(
            any("does not exist" in line for line in section_lines(section))
        )


GITHUB_CONFIG = "read: github\nrepos:\n  - acme/widgets\n"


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


REPORT_CONFIG = """\
mode: rolling
read: checkout
repos:
  - acme/widgets
requesters:
  hub:
    repos:
      - acme/widgets
    deadlines:
      game release: 2026-01-20T00:00:00Z
    checkpoint: checkpoint.md
checkouts:
  acme/widgets: checkout
"""

REPORT_CHECKPOINT = """\
# Driver checkpoint

## Active Work (machine-lifted — gameright status report)
- widgets - Wiring the status report
"""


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


class RegistrationTests(unittest.TestCase):
    def test_the_command_is_registered_and_read_classified(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "gauges-check")
        self.assertEqual(
            command.handler, "gameright.core.statusgauges:gauges_check"
        )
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


if __name__ == "__main__":
    unittest.main()
