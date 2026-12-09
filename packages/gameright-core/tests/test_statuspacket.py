"""``gameright status packet`` tests (issue #148): packet shape,
watermark discipline, requester profiles, output modes, the
roadmap summary read, and degradation honesty.

Every GitHub read is fixture output injected by patching the
module's gh seams (_gh / _gh_on_path) — the patch-the-seam
precedent from the roadmap drift read's tests — so no test ever
touches the network. Windows are pinned by passing build_packet
an explicit run instant.
"""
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

from gameright.core import definitions, mcp, statuspacket
from gameright.core.contract import DEFAULT_MAX_BYTES, DEFAULT_MAX_LINES, Reporter
from gameright.core.registry import Context, Registry
from gameright.core.statuspacket import build_packet, roadmap_summary

T0 = "2026-01-10T00:00:00Z"  # the seeded watermark
NOW = datetime(2026, 1, 16, 12, 0, 0, tzinfo=timezone.utc)
NOW_ISO = "2026-01-16T12:00:00Z"
LATER = datetime(2026, 1, 17, 12, 0, 0, tzinfo=timezone.utc)


def issue(number, state="OPEN", created="2026-01-01T00:00:00Z", closed=None):
    return {
        "number": number,
        "title": f"Issue {number}",
        "state": state,
        "createdAt": created,
        "closedAt": closed,
    }


def pr(number, state="OPEN", created="2026-01-01T00:00:00Z", merged=None):
    return {
        "number": number,
        "title": f"PR {number}",
        "state": state,
        "createdAt": created,
        "mergedAt": merged,
    }


WIDGET_ISSUES = [
    issue(1),
    issue(2, created="2026-01-12T00:00:00Z"),
    issue(3, state="CLOSED", created="2026-01-02T00:00:00Z",
          closed="2026-01-13T00:00:00Z"),
    issue(4, state="CLOSED", created="2025-12-01T00:00:00Z",
          closed="2026-01-05T00:00:00Z"),
    issue(5, created="2025-12-20T00:00:00Z"),
]
WIDGET_PRS = [
    pr(10, state="MERGED", merged="2026-01-14T00:00:00Z"),
    pr(11, created="2026-01-03T00:00:00Z"),
    pr(12, state="CLOSED", merged="2025-12-30T00:00:00Z"),
    pr(13, created="2026-01-15T00:00:00Z"),
]


class FakeGh:
    """Fixture `gh`: answers per (verb, repo); a repo in ``fail``
    answers None, as a failed gh call does. Any other verb raises."""

    def __init__(self, issues=None, prs=None, fail=()):
        self.issues = issues or {}
        self.prs = prs or {}
        self.fail = set(fail)
        self.calls = []

    def __call__(self, *args):
        self.calls.append(args)
        verb = args[0]
        repo = args[args.index("--repo") + 1]
        if (verb, repo) in self.fail:
            return None
        data = (self.issues if verb == "issue" else self.prs).get(repo, [])
        return json.dumps(data)


def clean_gh():
    return FakeGh(
        issues={"acme/widgets": WIDGET_ISSUES},
        prs={"acme/widgets": WIDGET_PRS},
    )


def make_tree(files=None):
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    for rel, text in (files or {}).items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp, root


def seed_state(root, marks):
    path = root / "design" / "status-watermarks.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"version": 1, "watermarks": marks}), encoding="utf-8")


def read_state(root):
    path = root / "design" / "status-watermarks.json"
    return json.loads(path.read_text(encoding="utf-8"))["watermarks"]


def run_packet(root, gh, **kwargs):
    kwargs.setdefault("now", NOW)
    with mock.patch.object(statuspacket, "_gh", gh), mock.patch.object(
        statuspacket, "_gh_on_path", lambda: True
    ):
        return build_packet(root, **kwargs)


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
        with mock.patch.object(statuspacket, "_gh_on_path", lambda: False):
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


ROADMAP_SOURCE = """\
mode: pillars
start: 2026-01-01
deadline: 2026-01-31

pillars:
  P1: The harness
  P2:
    title: Reach and discovery
    stretch: true

items:
  - id: a-piece
    title: A piece
    pillar: P1
    status: done
  - id: b-piece
    title: B piece
    pillar: P1
    status: in-progress
  - id: c-piece
    title: C piece
    pillar: P2
    status: planned
  - id: pen-piece
    title: Pen piece
    status: done
"""


class RoadmapSummaryTests(unittest.TestCase):
    def test_pillar_mode_counts_pen_stretch_and_pace(self):
        section, problem = roadmap_summary(
            ROADMAP_SOURCE, datetime(2026, 1, 16).date()
        )
        self.assertEqual(problem, "")
        self.assertEqual(section["mode"], "pillars")
        self.assertEqual(section["done"], 1)
        self.assertEqual(section["total"], 2)
        self.assertEqual(section["percent"], 50)
        self.assertEqual(section["holding_pen"], {"items": 1, "done": 1})
        self.assertEqual(
            section["stretch"], {"items": 1, "done": 0, "phase": False}
        )
        pace = section["pace"]
        self.assertEqual(pace["state"], "on-pace")
        self.assertEqual(pace["eta"], "2026-01-31")
        self.assertEqual(pace["deadline"], "2026-01-31")

    def test_stretch_joins_the_counts_in_the_stretch_phase(self):
        source = """\
milestones:
  M1: Core

items:
  - id: a
    title: A
    milestone: M1
    status: done
  - id: bonus
    title: Bonus
    milestone: M1
    stretch: true
    status: in-progress
"""
        section, problem = roadmap_summary(source, datetime(2026, 1, 16).date())
        self.assertEqual(problem, "")
        self.assertEqual(section["mode"], "milestones")
        self.assertTrue(section["stretch"]["phase"])
        self.assertEqual(section["done"], 1)
        self.assertEqual(section["total"], 2)

    def test_deadline_only_pace(self):
        source = """\
deadline: 2026-01-31

milestones:
  M1: Core

items:
  - id: a
    title: A
    milestone: M1
    status: planned
  - id: b
    title: B
    milestone: M1
    status: planned
"""
        section, problem = roadmap_summary(source, datetime(2026, 1, 16).date())
        self.assertEqual(problem, "")
        pace = section["pace"]
        self.assertEqual(pace["state"], "open")
        self.assertEqual(pace["days_remaining"], 15)
        self.assertEqual(pace["open_pieces"], 2)
        self.assertEqual(pace["needed_per_day"], 0.13)

    def test_out_of_subset_source_is_a_problem(self):
        section, problem = roadmap_summary(
            "surprise: true\n", datetime(2026, 1, 16).date()
        )
        self.assertIsNone(section)
        self.assertIn("line 1", problem)

    def test_bad_date_is_a_problem(self):
        section, problem = roadmap_summary(
            "deadline: soon\n", datetime(2026, 1, 16).date()
        )
        self.assertIsNone(section)
        self.assertIn("deadline", problem)


class RoadmapReadTests(unittest.TestCase):
    def setUp(self):
        self.tmp, self.root = make_tree()
        self.addCleanup(self.tmp.cleanup)
        self.checkout = self.root / "checkout"
        (self.checkout / "design").mkdir(parents=True)

    def _config_with_checkout(self, target):
        (self.root / "design").mkdir(exist_ok=True)
        (self.root / "design" / "status.yaml").write_text(
            "checkouts:\n  acme/widgets: " + target + "\n", encoding="utf-8"
        )

    def test_section_from_configured_checkout(self):
        (self.checkout / "design" / "roadmap.yaml").write_text(
            ROADMAP_SOURCE, encoding="utf-8"
        )
        self._config_with_checkout(str(self.checkout))
        _found, packet = run_packet(self.root, clean_gh(),
                                    repos_override=["acme/widgets"])
        (section,) = packet["repos"]
        self.assertIn("roadmap", section)
        self.assertEqual(section["roadmap"]["percent"], 50)
        self.assertNotIn("notes", section)

    def test_no_roadmap_file_omits_section_and_note(self):
        self._config_with_checkout(str(self.checkout))
        _found, packet = run_packet(self.root, clean_gh(),
                                    repos_override=["acme/widgets"])
        (section,) = packet["repos"]
        self.assertNotIn("roadmap", section)
        self.assertNotIn("notes", section)

    def test_no_checkout_configured_is_a_note(self):
        _found, packet = run_packet(self.root, clean_gh(),
                                    repos_override=["acme/widgets"])
        (section,) = packet["repos"]
        self.assertNotIn("roadmap", section)
        self.assertTrue(
            any("no local checkout" in n for n in section["notes"]),
            section,
        )

    def test_missing_checkout_directory_is_a_note(self):
        self._config_with_checkout(str(self.root / "not-there"))
        _found, packet = run_packet(self.root, clean_gh(),
                                    repos_override=["acme/widgets"])
        (section,) = packet["repos"]
        self.assertNotIn("roadmap", section)
        self.assertTrue(
            any("not a directory" in n for n in section["notes"]), section
        )


def _git(repo, *args):
    """One git command in a fixture repo, identity supplied per
    command (-c flags) so no global or repo config is touched."""
    return subprocess.run(
        [
            "git", "-C", str(repo),
            "-c", "user.name=Packet Tests",
            "-c", "user.email=packet-tests@example.invalid",
            *args,
        ],
        capture_output=True, text=True, check=True,
    ).stdout.strip()


def make_git_checkout(base, roadmap_text=ROADMAP_SOURCE):
    """A real git repo under ``base`` with the roadmap committed
    on branch main; returns (repo, head short sha)."""
    repo = base / "gitcheckout"
    (repo / "design").mkdir(parents=True)
    _git(repo, "init", "-b", "main")
    (repo / "design" / "roadmap.yaml").write_text(
        roadmap_text, encoding="utf-8"
    )
    _git(repo, "add", "design/roadmap.yaml")
    _git(repo, "commit", "-m", "roadmap")
    return repo, _git(repo, "rev-parse", "--short", "HEAD")


class CheckoutProvenanceTests(unittest.TestCase):
    """Issue #171: a roadmap section names the checkout copy it
    was read from — HEAD, branch, and whether the roadmap file
    itself has uncommitted changes — so a stale copy wired into
    checkouts: is visible in the packet, not hidden by a PASS."""

    def setUp(self):
        self.tmp, self.root = make_tree()
        self.addCleanup(self.tmp.cleanup)

    def _packet_for(self, checkout):
        (self.root / "design").mkdir(exist_ok=True)
        (self.root / "design" / "status.yaml").write_text(
            "checkouts:\n  acme/widgets: " + str(checkout) + "\n",
            encoding="utf-8",
        )
        found, packet = run_packet(
            self.root, clean_gh(), repos_override=["acme/widgets"]
        )
        (section,) = packet["repos"]
        summary = next(
            line for line in found.lines if line.startswith("acme/widgets:")
        )
        return section, summary

    def test_clean_git_checkout_reports_head_branch_and_clean(self):
        repo, head = make_git_checkout(self.root)
        prov = statuspacket._checkout_provenance(repo)
        self.assertEqual(
            prov,
            {
                "versioned": True, "head": head, "branch": "main",
                "roadmap_dirty": False,
            },
        )
        section, summary = self._packet_for(repo)
        self.assertEqual(section["roadmap"]["checkout"], prov)
        self.assertIn(f"— checkout main@{head}, clean", summary)

    def test_dirty_scope_is_the_roadmap_file_not_the_tree(self):
        repo, _head = make_git_checkout(self.root)
        # Unrelated work in progress does not stale the roadmap.
        (repo / "other.txt").write_text("wip\n", encoding="utf-8")
        prov = statuspacket._checkout_provenance(repo)
        self.assertFalse(prov["roadmap_dirty"])
        # The roadmap file itself carrying uncommitted changes does.
        source = repo / "design" / "roadmap.yaml"
        source.write_text(
            source.read_text(encoding="utf-8") + "\n# edited\n",
            encoding="utf-8",
        )
        prov = statuspacket._checkout_provenance(repo)
        self.assertTrue(prov["roadmap_dirty"])
        section, summary = self._packet_for(repo)
        self.assertTrue(section["roadmap"]["checkout"]["roadmap_dirty"])
        self.assertIn("roadmap file has uncommitted changes", summary)

    def test_detached_head_reports_no_branch(self):
        repo, head = make_git_checkout(self.root)
        _git(repo, "checkout", head)
        prov = statuspacket._checkout_provenance(repo)
        self.assertEqual(prov["head"], head)
        self.assertIsNone(prov["branch"])
        self.assertFalse(prov["roadmap_dirty"])
        _section, summary = self._packet_for(repo)
        self.assertIn(f"— checkout detached@{head}, clean", summary)

    def test_non_git_folder_is_unversioned_and_still_reads(self):
        checkout = self.root / "plain"
        (checkout / "design").mkdir(parents=True)
        (checkout / "design" / "roadmap.yaml").write_text(
            ROADMAP_SOURCE, encoding="utf-8"
        )
        self.assertEqual(
            statuspacket._checkout_provenance(checkout),
            {"versioned": False},
        )
        section, summary = self._packet_for(checkout)
        self.assertEqual(section["roadmap"]["percent"], 50)
        self.assertEqual(
            section["roadmap"]["checkout"], {"versioned": False}
        )
        self.assertIn("— checkout unversioned", summary)

    def test_failed_probe_degrades_to_unknown_not_a_failed_section(self):
        checkout = self.root / "broken-git"
        (checkout / "design").mkdir(parents=True)
        (checkout / ".git").mkdir()  # a .git that no probe can read
        (checkout / "design" / "roadmap.yaml").write_text(
            ROADMAP_SOURCE, encoding="utf-8"
        )
        prov = statuspacket._checkout_provenance(checkout)
        self.assertTrue(prov["versioned"])
        self.assertIsNone(prov["head"])
        self.assertIsNone(prov["branch"])
        self.assertIsNone(prov["roadmap_dirty"])
        section, summary = self._packet_for(checkout)
        self.assertEqual(section["roadmap"]["percent"], 50)
        self.assertEqual(section["roadmap"]["checkout"], prov)
        self.assertIn("— checkout provenance unknown", summary)


CONFIG = """\
mode: rolling
repos:
  - acme/default-pool

requesters:
  hub:
    mode: archive
    repos:
      - acme/widgets
"""


class ConfigTests(unittest.TestCase):
    def setUp(self):
        self.tmp, self.root = make_tree({"design/status.yaml": CONFIG})
        self.addCleanup(self.tmp.cleanup)

    def test_profile_selects_its_pool_and_mode(self):
        found, packet = run_packet(self.root, clean_gh(), requester="hub")
        self.assertEqual([s["repo"] for s in packet["repos"]], ["acme/widgets"])
        self.assertEqual(packet["mode"], "archive")
        self.assertTrue((self.root / "status-packets").is_dir())
        self.assertEqual(found.fields["mode"], "archive")

    def test_default_requester_uses_the_default_pool(self):
        _found, packet = run_packet(self.root, clean_gh())
        self.assertEqual(
            [s["repo"] for s in packet["repos"]], ["acme/default-pool"]
        )
        self.assertEqual(packet["mode"], "rolling")

    def test_unconfigured_requester_uses_default_pool_own_watermark(self):
        _found, packet = run_packet(self.root, clean_gh(), requester="newbie")
        self.assertEqual(
            [s["repo"] for s in packet["repos"]], ["acme/default-pool"]
        )
        marks = read_state(self.root)
        self.assertIn("acme/default-pool", marks["newbie"])

    def test_repo_override_beats_the_profile(self):
        gh = FakeGh(issues={"acme/other": []}, prs={"acme/other": []})
        _found, packet = run_packet(
            self.root, gh, requester="hub", repos_override=["acme/other"]
        )
        self.assertEqual([s["repo"] for s in packet["repos"]], ["acme/other"])

    def test_bad_config_refuses_before_any_write(self):
        tmp, root = make_tree({"design/status.yaml": "mode: banana\n"})
        self.addCleanup(tmp.cleanup)
        found, packet = run_packet(root, clean_gh(), repos_override=["acme/widgets"])
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "bad-config")
        self.assertIsNone(packet)
        self.assertFalse((root / "status-packet.json").exists())

    def test_empty_pool_refuses(self):
        tmp, root = make_tree()
        self.addCleanup(tmp.cleanup)
        found, packet = run_packet(root, clean_gh())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "no-repos")
        self.assertIsNone(packet)
        self.assertFalse((root / "status-packet.json").exists())

    def test_corrupt_state_refuses(self):
        tmp, root = make_tree()
        self.addCleanup(tmp.cleanup)
        (root / "design").mkdir()
        (root / "design" / "status-watermarks.json").write_text(
            "{not json", encoding="utf-8"
        )
        found, packet = run_packet(root, clean_gh(), repos_override=["acme/widgets"])
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "bad-state")
        self.assertIsNone(packet)


class ConfigExampleTests(unittest.TestCase):
    """Issue #170: the config schema must be discoverable from the
    shipped surface, and the worked example must never rot against
    the parser. One copy lives in statuspacket.CONFIG_EXAMPLE;
    `status about` prints it and docs/status.md carries it, and
    these tests pin all three to each other and to load_config."""

    def test_example_parses_to_the_documented_structure(self):
        tmp, root = make_tree(
            {"design/status.yaml": statuspacket.CONFIG_EXAMPLE}
        )
        self.addCleanup(tmp.cleanup)
        config, problems = statuspacket.load_config(root)
        self.assertEqual(problems, [])
        self.assertEqual(config.mode, "rolling")
        self.assertEqual(config.repos, ["acme/widgets", "acme/gadgets"])
        hub = config.requesters["hub"]
        self.assertEqual(hub.mode, "archive")
        self.assertEqual(
            hub.repos, ["acme/widgets", "acme/gadgets", "acme/sprockets"]
        )
        gadget = config.requesters["gadget-watch"]
        self.assertEqual(gadget.mode, "")
        self.assertEqual(gadget.repos, ["acme/gadgets"])
        self.assertEqual(
            config.checkouts,
            {
                "acme/widgets": "~/workspace/widgets",
                "acme/gadgets": "~/workspace/gadgets",
            },
        )
        watch = statuspacket.resolve_watch(config, "hub", None, "")
        self.assertEqual(watch.mode, "archive")
        self.assertEqual(watch.repos, hub.repos)
        watch = statuspacket.resolve_watch(config, "gadget-watch", None, "")
        self.assertEqual(watch.mode, "rolling")
        self.assertEqual(watch.repos, ["acme/gadgets"])

    def test_about_prints_the_example_and_the_key_lines(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "about")
        stream = io.StringIO()
        out = Reporter(stream)
        ctx = Context(command, SimpleNamespace(), out, registry)
        status, _fields = definitions.about(ctx)
        self.assertEqual(status, "INFO")
        text = "\n".join(out.buffered)
        self.assertIn(statuspacket.CONFIG_EXAMPLE.strip(), text)
        for key in ("mode", "repos", "requesters", "checkouts"):
            self.assertTrue(
                any(line.startswith(f"{key} —") for line in out.buffered),
                f"about output explains {key}",
            )
        # The whole about output must fit the contract's stdout
        # budget: a block that overflowed would be silently
        # truncated in the field, example and all.
        self.assertLessEqual(len(out.buffered), DEFAULT_MAX_LINES)
        self.assertLessEqual(
            sum(len(line.encode("utf-8")) + 1 for line in out.buffered),
            DEFAULT_MAX_BYTES,
        )

    def test_docs_carry_the_same_example(self):
        docs = (
            Path(__file__).resolve().parents[3] / "docs" / "status.md"
        ).read_text(encoding="utf-8")
        blocks = [
            part.split("```", 1)[0].strip()
            for part in docs.split("```yaml")[1:]
        ]
        self.assertIn(statuspacket.CONFIG_EXAMPLE.strip(), blocks)


class HandlerAndMcpTests(unittest.TestCase):
    def test_handler_dispatch(self):
        tmp, root = make_tree()
        self.addCleanup(tmp.cleanup)
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "packet")

        args = SimpleNamespace(
            root=str(root), requester="", repo=["acme/widgets"],
            mode="", dry_run=True,
        )
        stream = io.StringIO()
        out = Reporter(stream)
        ctx = Context(command, args, out, registry)
        with mock.patch.object(statuspacket, "_gh", clean_gh()), mock.patch.object(
            statuspacket, "_gh_on_path", lambda: True
        ):
            status, fields = statuspacket.packet(ctx)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["repos"], 1)
        self.assertTrue(any("acme/widgets" in line for line in out.buffered))

    def test_mcp_classification(self):
        registry = Registry()
        definitions.register(registry)
        packet_cmd = registry.get("status", "packet")
        about_cmd = registry.get("status", "about")
        self.assertTrue(mcp.command_writes(packet_cmd, {}))
        self.assertFalse(mcp.command_writes(packet_cmd, {"dry_run": True}))
        self.assertFalse(mcp.command_writes(about_cmd, {}))


if __name__ == "__main__":
    unittest.main()
