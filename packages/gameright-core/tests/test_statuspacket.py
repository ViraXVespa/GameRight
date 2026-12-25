"""``gameright status packet`` tests (issue #148): packet shape,
watermark discipline, requester profiles, output modes, the
roadmap summary read, and degradation honesty.

Every GitHub read is fixture output injected by patching the
module's gh seams (_gh / _gh_on_path) — the patch-the-seam
precedent from the roadmap drift read's tests — so no test ever
touches the network. Windows are pinned by passing build_packet
an explicit run instant.
"""
import base64
import io
import json
import re
import subprocess
import sys
import tempfile
import unittest

from gameright.core.doclayout import tree_path
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import definitions, found, mcp, statuspacket, statustool
from gameright.core.contract import DEFAULT_MAX_BYTES, DEFAULT_MAX_LINES, Reporter
from gameright.core.registry import Context, Registry
from gameright.core.statuspacket import (
    build_packet, roadmap_item_states, roadmap_summary,
)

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
    path = tree_path(root, "design/status-watermarks.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"version": 1, "watermarks": marks}), encoding="utf-8")


def read_state(root):
    path = tree_path(root, "design/status-watermarks.json")
    return json.loads(path.read_text(encoding="utf-8"))["watermarks"]


def _current_published(dist):
    """The PyPI seam's fixture (issue #566): the running build
    is the current published release, so packet builds in this
    suite never touch the network and the tool section's state
    is deterministic."""
    return {
        "latest": statustool.__version__,
        "versions": [statustool.__version__],
    }

def run_packet(root, gh, **kwargs):
    kwargs.setdefault("now", NOW)
    with mock.patch.object(found, "_gh", gh), mock.patch.object(
        statuspacket, "_gh_on_path", lambda: True
    ), mock.patch.object(statustool, "_pypi_read", _current_published):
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


DERIVE_ROADMAP_SOURCE = """\
milestones:
  M1: Core

items:
  - id: landed-piece
    title: Landed piece
    milestone: M1
    issue: 11
    status: planned
  - id: half-piece
    title: Half piece
    milestone: M1
    issue: 12, 13
    status: planned
  - id: open-piece
    title: Open piece
    milestone: M1
    issue: 14
    status: done
  - id: hand-piece
    title: Hand piece
    milestone: M1
    manual: kept by hand — this fixture's board does not track it
    status: in-progress
  - id: pen-piece
    title: Pen piece
    issue: 15
    status: planned
"""

DERIVE_STATES = {
    11: "CLOSED", 12: "CLOSED", 13: "OPEN", 14: "OPEN", 15: "CLOSED",
}


class RoadmapDerivationTests(unittest.TestCase):
    """Issue #264: the summary derives cited items' states from
    the run's live issue read, like gameright.doc.roadmap does
    (#260) — all-closed done, mixed not-done, manual honoured —
    and degrades to a named source-state when no whole board
    read stands behind it. The doc-side pin over these same
    shapes lives in gameright-doc's parity tests."""

    TODAY = datetime(2026, 1, 16).date()

    def test_all_closed_derives_done(self):
        source = """\
milestones:
  M1: Core

items:
  - id: only-piece
    title: Only piece
    milestone: M1
    issue: 31
    status: planned
"""
        section, problem = roadmap_summary(
            source, self.TODAY, {31: "CLOSED"}
        )
        self.assertEqual(problem, "")
        self.assertEqual(section["done"], 1)
        self.assertEqual(section["total"], 1)
        self.assertEqual(
            section["derivation"],
            {"state": "live", "changed": ["only-piece"]},
        )

    def test_mixed_board_derives_each_item_from_its_citations(self):
        # landed: #11 closed → done (stored planned). half: #12
        # closed + #13 open → in-progress, not done. open: #14
        # open → planned (stored done does not survive). hand:
        # manual, keeps in-progress. pen: #15 closed → done.
        section, problem = roadmap_summary(
            DERIVE_ROADMAP_SOURCE, self.TODAY, DERIVE_STATES
        )
        self.assertEqual(problem, "")
        self.assertEqual(section["done"], 1)
        self.assertEqual(section["total"], 4)
        self.assertEqual(section["holding_pen"], {"items": 1, "done": 1})
        self.assertEqual(
            section["derivation"],
            {
                "state": "live",
                "changed": [
                    "landed-piece", "half-piece", "open-piece",
                    "pen-piece",
                ],
            },
        )

    def test_manual_items_keep_their_declared_state(self):
        source = """\
milestones:
  M1: Core

items:
  - id: hand-done
    title: Hand done
    milestone: M1
    manual: certified by the shipped packages, not by an issue
    status: done
  - id: hand-open
    title: Hand open
    milestone: M1
    manual: kept by hand — no board tracks it
    status: planned
"""
        section, problem = roadmap_summary(
            source, self.TODAY, {99: "CLOSED"}
        )
        self.assertEqual(problem, "")
        self.assertEqual(section["done"], 1)
        self.assertEqual(section["total"], 2)
        # Nothing cites an issue: no derivation entry is owed.
        self.assertNotIn("derivation", section)

    def test_citation_free_source_has_no_derivation_entry(self):
        section, problem = roadmap_summary(
            GITHUB_ROADMAP_SOURCE, self.TODAY, {1: "CLOSED"}
        )
        self.assertEqual(problem, "")
        self.assertNotIn("derivation", section)

    def test_no_board_read_is_named_source_state(self):
        section, problem = roadmap_summary(
            DERIVE_ROADMAP_SOURCE, self.TODAY
        )
        self.assertEqual(problem, "")
        derivation = section["derivation"]
        self.assertEqual(derivation["state"], "source-state")
        self.assertIn("local checkout", derivation["reason"])
        # The counts are the stored ones: open-piece's stored
        # done stands, the pen piece is not done.
        self.assertEqual(section["done"], 1)
        self.assertEqual(section["total"], 4)
        self.assertEqual(section["holding_pen"], {"items": 1, "done": 0})

    def test_partial_read_is_no_read(self):
        states = dict(DERIVE_STATES)
        del states[14]  # open-piece's citation never answered
        section, problem = roadmap_summary(
            DERIVE_ROADMAP_SOURCE, self.TODAY, states
        )
        self.assertEqual(problem, "")
        derivation = section["derivation"]
        self.assertEqual(derivation["state"], "source-state")
        self.assertIn("item open-piece (issue 14)", derivation["reason"])
        self.assertIn("a partial read is no read", derivation["reason"])
        # Nothing derived: even landed-piece keeps stored planned,
        # so the counted done is open-piece's stored done alone.
        self.assertEqual(section["done"], 1)
        self.assertEqual(section["holding_pen"], {"items": 1, "done": 0})

    def test_partial_read_names_the_reads_coverage_not_existence(self):
        # Issue #876: the degradation names the read's failure
        # to cover the citation — never the issue's existence,
        # the wording that once sent readers to check data that
        # was right.
        states = dict(DERIVE_STATES)
        del states[14]
        section, problem = roadmap_summary(
            DERIVE_ROADMAP_SOURCE, self.TODAY, states
        )
        self.assertEqual(problem, "")
        reason = section["derivation"]["reason"]
        self.assertIn("the read failed to cover them", reason)
        self.assertNotIn("may not exist", reason)

    def test_also_cites_extend_the_citation_set(self):
        source = """\
milestones:
  M1: Core

items:
  - id: rel-piece
    title: Relation piece
    milestone: M1
    issue: 41
    status: done
    want: >-
      Issue #41; also cites #42
"""
        # Primary closed, also-cited open: NOT done — the whole
        # point of collecting both shapes (#268).
        section, problem = roadmap_summary(
            source, self.TODAY, {41: "CLOSED", 42: "OPEN"}
        )
        self.assertEqual(problem, "")
        self.assertEqual(section["done"], 0)
        self.assertEqual(
            section["derivation"],
            {"state": "live", "changed": ["rel-piece"]},
        )
        # The whole set closed: done, and nothing differs.
        section, problem = roadmap_summary(
            source, self.TODAY, {41: "CLOSED", 42: "CLOSED"}
        )
        self.assertEqual(problem, "")
        self.assertEqual(section["done"], 1)
        self.assertEqual(
            section["derivation"], {"state": "live", "changed": []}
        )

    def test_also_cites_collects_every_number_in_the_clause(self):
        source = """\
milestones:
  M1: Core

items:
  - id: rel-piece
    title: Relation piece
    milestone: M1
    issue: 41
    status: planned
    want: >-
      Issue #41; also cites #42 and #43. Sequenced after #99.
"""
        # #43 open → not done, even though #41/#42 closed and a
        # later sentence names #99 (not a citation, and absent
        # from the board — it must not degrade the read either).
        section, problem = roadmap_summary(
            source, self.TODAY,
            {41: "CLOSED", 42: "CLOSED", 43: "OPEN"},
        )
        self.assertEqual(problem, "")
        self.assertEqual(section["done"], 0)
        self.assertEqual(section["derivation"]["state"], "live")
        section, problem = roadmap_summary(
            source, self.TODAY,
            {41: "CLOSED", 42: "CLOSED", 43: "CLOSED"},
        )
        self.assertEqual(problem, "")
        self.assertEqual(section["done"], 1)

    def test_also_cites_consumption_is_strict(self):
        # #268's consumer, mirrored: the list after "also cites"
        # is numbers joined by commas, "and" or "&", and stops
        # at the first other word — a #N later in the prose is a
        # mention, not a citation. Here the consumed list is #42
        # alone; the mentioned #43 is not collected, not read,
        # and cannot degrade or block the derivation.
        source = """\
milestones:
  M1: Core

items:
  - id: rel-piece
    title: Relation piece
    milestone: M1
    issue: 41
    status: planned
    want: >-
      Issue #41; also cites #42, the related #43 work
"""
        section, problem = roadmap_summary(
            source, self.TODAY, {41: "CLOSED", 42: "CLOSED"}
        )
        self.assertEqual(problem, "")
        self.assertEqual(section["done"], 1)
        self.assertEqual(
            section["derivation"],
            {"state": "live", "changed": ["rel-piece"]},
        )

    def test_also_cites_are_read_from_the_title_too(self):
        # The prose fields are `title` and `want` (#268), and
        # the verb may be "cite"/"citing" as well as "cites".
        source = """\
milestones:
  M1: Core

items:
  - id: titled-piece
    title: "Titled piece, also citing #52"
    milestone: M1
    issue: 51
    status: done
"""
        section, problem = roadmap_summary(
            source, self.TODAY, {51: "CLOSED", 52: "OPEN"}
        )
        self.assertEqual(problem, "")
        self.assertEqual(section["done"], 0)
        self.assertEqual(
            section["derivation"],
            {"state": "live", "changed": ["titled-piece"]},
        )

    def test_ahead_item_keeps_its_stated_state(self):
        # Issues #1276/#757: `ahead:` is the schema's own field
        # — it reads through the subset (it once refused the
        # whole file and the packet fell back to a carried
        # figure) — and a cited item whose stored status stands
        # ahead of the board's derivation on that evidence
        # keeps its stored status: named in the derivation's
        # `ahead` list, not `changed`, and counted at the
        # stored state.
        source = """\
milestones:
  M1: Core

items:
  - id: lead-piece
    title: Lead piece
    milestone: M1
    issue: 61
    status: in-progress
    ahead: the programme is mid-flight; its issue closes at the end
  - id: landed-piece
    title: Landed piece
    milestone: M1
    issue: 62
    status: planned
"""
        section, problem = roadmap_summary(
            source, self.TODAY, {61: "OPEN", 62: "CLOSED"},
            head={"source": "github"},
        )
        self.assertEqual(problem, "")
        self.assertEqual(
            section["derivation"],
            {
                "state": "live",
                "changed": ["landed-piece"],
                "ahead": ["lead-piece"],
            },
        )
        self.assertEqual(
            section["stamp"]["items"],
            {"lead-piece": "in-progress", "landed-piece": "done"},
        )
        self.assertEqual(section["done"], 1)
        self.assertEqual(section["total"], 2)

    def test_ahead_derivation_words_name_the_stated_items(self):
        # The summary line's clause, in the doc reader's own
        # words (#757): the stated items stand named as ahead
        # on their evidence, apart from the items that differ.
        words = statuspacket._derivation_words(
            {
                "state": "live",
                "changed": ["landed-piece"],
                "ahead": ["lead-piece"],
            }
        )
        self.assertEqual(
            words,
            "state derived live from GitHub issues: "
            "1 item(s) differ from the source's stored status "
            "(landed-piece); 1 item(s) stand ahead of the "
            "board's derivation on their `ahead:` stated "
            "evidence (lead-piece) — their stored status is "
            "the state the surfaces carry",
        )

    def test_stored_done_is_never_honored_by_ahead(self):
        # Done is the board's word alone (#757): a stored done
        # over an open cited issue derives as usual and lands
        # in `changed`, never in `ahead`.
        source = """\
milestones:
  M1: Core

items:
  - id: claimed-piece
    title: Claimed piece
    milestone: M1
    issue: 63
    status: done
    ahead: the work feels finished at this desk
"""
        section, problem = roadmap_summary(
            source, self.TODAY, {63: "OPEN"}
        )
        self.assertEqual(problem, "")
        self.assertEqual(section["done"], 0)
        self.assertEqual(
            section["derivation"],
            {"state": "live", "changed": ["claimed-piece"]},
        )

    def test_ahead_mark_without_evidence_derives_as_usual(self):
        # An `ahead:` line carrying no stated evidence honors
        # nothing — the schema's own check refuses such a file;
        # the packet's mirror simply derives the item.
        source = """\
milestones:
  M1: Core

items:
  - id: bare-piece
    title: Bare piece
    milestone: M1
    issue: 64
    status: in-progress
    ahead:
"""
        section, problem = roadmap_summary(
            source, self.TODAY, {64: "OPEN"}
        )
        self.assertEqual(problem, "")
        self.assertEqual(
            section["derivation"],
            {"state": "live", "changed": ["bare-piece"]},
        )

    def test_unknown_item_field_still_refuses(self):
        # The cure is the schema's fields being known, not the
        # reader going permissive (#1276): a field the schema
        # does not carry still takes the read down, in plain
        # words naming it.
        source = """\
milestones:
  M1: Core

items:
  - id: odd-piece
    title: Odd piece
    milestone: M1
    bogus: not a schema field
    status: planned
"""
        section, problem = roadmap_summary(source, self.TODAY)
        self.assertIsNone(section)
        self.assertIn("bogus", problem)


class RoadmapReadTests(unittest.TestCase):
    def setUp(self):
        self.tmp, self.root = make_tree()
        self.addCleanup(self.tmp.cleanup)
        self.checkout = self.root / "checkout"
        (self.checkout / "design").mkdir(parents=True)

    def _config_with_checkout(self, target):
        (self.root / "design").mkdir(exist_ok=True)
        (tree_path(self.root, "design/status.yaml")).write_text(
            "checkouts:\n  acme/widgets: " + target + "\n", encoding="utf-8"
        )

    def test_section_from_configured_checkout(self):
        (tree_path(self.checkout, "design/roadmap.yaml")).write_text(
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
    (tree_path(repo, "design/roadmap.yaml")).write_text(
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
        (tree_path(self.root, "design/status.yaml")).write_text(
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
        source = tree_path(repo, "design/roadmap.yaml")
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
        (tree_path(checkout, "design/roadmap.yaml")).write_text(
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
        (tree_path(checkout, "design/roadmap.yaml")).write_text(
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


GITHUB_ROADMAP_SOURCE = """\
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

BLOB_SHA = "1a8e1eddb5137ffb4aaf0c8d5918e7e929dc82c1"


class FakeGhApi(FakeGh):
    """FakeGh plus the `gh api` calls the github roadmap read
    makes: answers per URL path from ``api`` (already-decoded JSON
    values); a path outside the map answers None, as a failed gh
    call does."""

    def __init__(self, *args, api=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.api = api or {}

    def __call__(self, *args):
        if args[0] != "api":
            return super().__call__(*args)
        self.calls.append(args)
        if args[1] not in self.api:
            return None
        return json.dumps(self.api[args[1]])


def github_api(text=GITHUB_ROADMAP_SOURCE, repo="acme/widgets"):
    """The api fixture map for one repo whose default branch
    carries ``text`` as its design/roadmap.yaml. The design
    listing answers with the roadmap alone, as a repo with
    no other design files does — the door axis's absence
    proof (issue #1228) reads it, as the roadmap read's own
    absence proof does."""
    raw = text.encode("utf-8")
    return {
        f"repos/{repo}": {"default_branch": "main"},
        f"repos/{repo}/contents/design/roadmap.yaml": {
            "sha": BLOB_SHA,
            "size": len(raw),
            "content": base64.b64encode(raw).decode("ascii"),
        },
        f"repos/{repo}/contents/design": [{"name": "roadmap.yaml"}],
    }


def github_gh(api=None):
    return FakeGhApi(
        issues={"acme/widgets": WIDGET_ISSUES, "acme/gadgets": []},
        prs={"acme/widgets": WIDGET_PRS, "acme/gadgets": []},
        api=github_api() if api is None else api,
    )


class WindowedGhApi(FakeGhApi):
    """FakeGhApi with a real list window: a `gh ... list` call
    answers only the newest ``--limit`` records, exactly as the
    real CLI does — the shape issue #876's silent truncation
    wore. ``limits`` records the window each list call was made
    with, per verb."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.limits = {}

    def __call__(self, *args):
        if args[0] not in ("issue", "pr"):
            return super().__call__(*args)
        self.calls.append(args)
        verb = args[0]
        repo = args[args.index("--repo") + 1]
        if (verb, repo) in self.fail:
            return None
        limit = int(args[args.index("--limit") + 1])
        self.limits.setdefault(verb, []).append(limit)
        data = (self.issues if verb == "issue" else self.prs).get(repo, [])
        newest = sorted(data, key=lambda r: r["number"], reverse=True)
        return json.dumps(newest[:limit])


class EndlessGh(FakeGh):
    """A gh whose list reads always fill the window exactly,
    however wide it grows — the read can never prove itself
    whole."""

    def __call__(self, *args):
        if args[0] not in ("issue", "pr"):
            return super().__call__(*args)
        self.calls.append(args)
        limit = int(args[args.index("--limit") + 1])
        return json.dumps([issue(n) for n in range(1, limit + 1)])


class GithubRoadmapTests(unittest.TestCase):
    """Issue #216: with `read: github` the roadmap comes from the
    repo's default branch on GitHub — a stale local checkout
    cannot freeze the numbers — with the source named in the
    section's provenance, and a failed GitHub read holding the
    watermark like any failed read."""

    def setUp(self):
        self.tmp, self.root = make_tree()
        self.addCleanup(self.tmp.cleanup)
        seed_state(self.root, {"default": {"acme/widgets": T0}})

    def _write_config(self, text):
        (self.root / "design").mkdir(exist_ok=True)
        (tree_path(self.root, "design/status.yaml")).write_text(
            text, encoding="utf-8"
        )

    def _stale_checkout(self):
        checkout = self.root / "stale"
        (checkout / "design").mkdir(parents=True)
        (tree_path(checkout, "design/roadmap.yaml")).write_text(
            ROADMAP_SOURCE, encoding="utf-8"
        )
        return checkout

    def _summary(self, found):
        return next(
            line for line in found.lines if line.startswith("acme/widgets:")
        )

    def test_github_mode_reads_the_roadmap_and_names_its_source(self):
        self._write_config("read: github\n")
        found, packet = run_packet(
            self.root, github_gh(), repos_override=["acme/widgets"]
        )
        self.assertEqual(found.status, "PASS")
        (section,) = packet["repos"]
        roadmap = section["roadmap"]
        self.assertEqual(roadmap["done"], 2)
        self.assertEqual(roadmap["total"], 3)
        self.assertEqual(roadmap["percent"], 67)
        self.assertEqual(
            roadmap["github"], {"ref": "main", "sha": BLOB_SHA}
        )
        self.assertNotIn("checkout", roadmap)
        self.assertNotIn("notes", section)
        self.assertIn(
            "— github main@1a8e1eddb513", self._summary(found)
        )
        marks = read_state(self.root)
        self.assertEqual(marks["default"]["acme/widgets"], NOW_ISO)

    def test_github_mode_never_consults_a_stale_checkout(self):
        # The issue's acceptance case: the wired checkout carries
        # the OLD roadmap (50%); GitHub carries the current one
        # (67%). The packet must report GitHub's numbers.
        checkout = self._stale_checkout()
        self._write_config(
            "read: github\ncheckouts:\n  acme/widgets: "
            + str(checkout) + "\n"
        )
        found, packet = run_packet(
            self.root, github_gh(), repos_override=["acme/widgets"]
        )
        (section,) = packet["repos"]
        self.assertEqual(section["roadmap"]["percent"], 67)
        self.assertNotIn("checkout", section["roadmap"])
        self.assertTrue(
            any("not used" in n for n in section["notes"]), section
        )

    def test_no_roadmap_on_github_omits_the_section_silently(self):
        api = {
            "repos/acme/widgets": {"default_branch": "main"},
            "repos/acme/widgets/contents/design": [
                {"name": "index.md", "type": "file"}
            ],
        }
        self._write_config("read: github\n")
        _found, packet = run_packet(
            self.root, github_gh(api), repos_override=["acme/widgets"]
        )
        (section,) = packet["repos"]
        self.assertNotIn("roadmap", section)
        self.assertNotIn("notes", section)
        marks = read_state(self.root)
        self.assertEqual(marks["default"]["acme/widgets"], NOW_ISO)

    def test_failed_github_read_degrades_and_holds_the_watermark(self):
        self._write_config("read: github\n")
        found, packet = run_packet(
            self.root, github_gh({}), repos_override=["acme/widgets"]
        )
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["advanced"], 0)
        (section,) = packet["repos"]
        # The issue/PR read still landed; only the roadmap degraded.
        self.assertEqual(section["issues"]["remaining_open"], 3)
        self.assertNotIn("roadmap", section)
        self.assertTrue(
            any("roadmap not read" in n for n in section["notes"]),
            section,
        )
        self.assertTrue(
            any("watermark did not move" in line for line in found.lines),
            found.lines,
        )
        marks = read_state(self.root)
        self.assertEqual(marks["default"]["acme/widgets"], T0)  # unmoved

    def test_read_override_flips_a_checkout_config_for_one_run(self):
        checkout = self._stale_checkout()
        self._write_config(
            "checkouts:\n  acme/widgets: " + str(checkout) + "\n"
        )
        _found, packet = run_packet(
            self.root, github_gh(), repos_override=["acme/widgets"]
        )
        (section,) = packet["repos"]
        self.assertEqual(section["roadmap"]["percent"], 50)
        self.assertIn("checkout", section["roadmap"])
        _found, packet = run_packet(
            self.root, github_gh(), repos_override=["acme/widgets"],
            read_override="github", now=LATER,
        )
        (section,) = packet["repos"]
        self.assertEqual(section["roadmap"]["percent"], 67)
        self.assertIn("github", section["roadmap"])

    def test_read_override_back_to_checkout(self):
        checkout = self._stale_checkout()
        self._write_config(
            "read: github\ncheckouts:\n  acme/widgets: "
            + str(checkout) + "\n"
        )
        _found, packet = run_packet(
            self.root, github_gh(), repos_override=["acme/widgets"],
            read_override="checkout",
        )
        (section,) = packet["repos"]
        self.assertEqual(section["roadmap"]["percent"], 50)
        self.assertIn("checkout", section["roadmap"])
        self.assertNotIn("notes", section)

    def test_profile_read_source(self):
        self._write_config(
            "requesters:\n  hub:\n    read: github\n    repos:\n"
            "      - acme/widgets\n"
        )
        _found, packet = run_packet(
            self.root, github_gh(), requester="hub"
        )
        (section,) = packet["repos"]
        self.assertEqual(section["roadmap"]["percent"], 67)
        self.assertIn("github", section["roadmap"])

    def test_per_repo_read_map_mixes_sources(self):
        checkout = self._stale_checkout()
        self._write_config(
            "read:\n  default: checkout\n  acme/widgets: github\n"
            "checkouts:\n  acme/widgets: " + str(checkout)
            + "\n  acme/gadgets: " + str(checkout) + "\n"
        )
        _found, packet = run_packet(
            self.root, github_gh(),
            repos_override=["acme/widgets", "acme/gadgets"],
        )
        sections = {s["repo"]: s for s in packet["repos"]}
        widgets = sections["acme/widgets"]["roadmap"]
        self.assertEqual(widgets["percent"], 67)
        self.assertIn("github", widgets)
        gadgets = sections["acme/gadgets"]["roadmap"]
        self.assertEqual(gadgets["percent"], 50)
        self.assertIn("checkout", gadgets)

    def test_bad_read_value_refuses(self):
        tmp, root = make_tree({"design/status.yaml": "read: banana\n"})
        self.addCleanup(tmp.cleanup)
        found, packet = run_packet(
            root, github_gh(), repos_override=["acme/widgets"]
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "bad-config")
        self.assertIsNone(packet)

    def test_bad_per_repo_read_value_refuses(self):
        tmp, root = make_tree(
            {"design/status.yaml": "read:\n  acme/widgets: banana\n"}
        )
        self.addCleanup(tmp.cleanup)
        found, packet = run_packet(
            root, github_gh(), repos_override=["acme/widgets"]
        )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "bad-config")
        self.assertIsNone(packet)


DERIVE_BOARD_ISSUES = [
    issue(11, state="CLOSED", closed="2026-01-11T00:00:00Z"),
    issue(12, state="CLOSED", closed="2026-01-12T00:00:00Z"),
    issue(13),
    issue(14),
    issue(15, state="CLOSED", closed="2026-01-13T00:00:00Z"),
]


def derive_gh(issues=DERIVE_BOARD_ISSUES, text=DERIVE_ROADMAP_SOURCE):
    """A github-mode gh whose roadmap source cites the issues
    its issue read answers — the packet's two GitHub reads
    standing over one board, as in a real run."""
    return FakeGhApi(
        issues={"acme/widgets": issues},
        prs={"acme/widgets": []},
        api=github_api(text),
    )


class PacketDerivationTests(unittest.TestCase):
    """Issue #264 at the packet level: in github read mode the
    roadmap section's counts are derived from the same run's
    issue read, and the summary line carries the derivation's
    own line next to the provenance — a non-derived figure is
    named source-state where it is printed, never silently
    covered by the `github main@<sha>` beside it."""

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

    def test_github_mode_derives_from_the_runs_issue_read(self):
        self._write_config("read: github\n")
        found, packet = run_packet(
            self.root, derive_gh(), repos_override=["acme/widgets"]
        )
        self.assertEqual(found.status, "PASS")
        (section,) = packet["repos"]
        roadmap = section["roadmap"]
        self.assertEqual(roadmap["done"], 1)
        self.assertEqual(roadmap["total"], 4)
        self.assertEqual(roadmap["holding_pen"], {"items": 1, "done": 1})
        self.assertEqual(
            roadmap["derivation"],
            {
                "state": "live",
                "changed": [
                    "landed-piece", "half-piece", "open-piece",
                    "pen-piece",
                ],
            },
        )
        summary = self._summary(found)
        self.assertIn("roadmap 1 of 4 done (25%)", summary)
        self.assertIn("— github main@1a8e1eddb513", summary)
        self.assertIn(
            "state derived live from GitHub issues: 4 item(s) "
            "differ from the source's stored status "
            "(landed-piece, half-piece, open-piece, pen-piece)",
            summary,
        )

    def test_github_mode_partial_read_labels_the_figure_source_state(self):
        board = [rec for rec in DERIVE_BOARD_ISSUES if rec["number"] != 14]
        self._write_config("read: github\n")
        found, packet = run_packet(
            self.root, derive_gh(board), repos_override=["acme/widgets"]
        )
        self.assertEqual(found.status, "PASS")
        (section,) = packet["repos"]
        roadmap = section["roadmap"]
        # Stored counts stand (open-piece done, pen not done)…
        self.assertEqual(roadmap["done"], 1)
        self.assertEqual(roadmap["holding_pen"], {"items": 1, "done": 0})
        # …and the section + the line both name them underived.
        self.assertEqual(roadmap["derivation"]["state"], "source-state")
        self.assertIn(
            "item open-piece (issue 14)", roadmap["derivation"]["reason"]
        )
        summary = self._summary(found)
        self.assertIn("— github main@1a8e1eddb513", summary)
        self.assertIn("state NOT derived:", summary)
        self.assertIn(
            "source-state, UNMEASURED against the board", summary
        )

    def test_checkout_mode_labels_the_figure_source_state(self):
        checkout = self.root / "checkout"
        (checkout / "design").mkdir(parents=True)
        (tree_path(checkout, "design/roadmap.yaml")).write_text(
            DERIVE_ROADMAP_SOURCE, encoding="utf-8"
        )
        self._write_config(
            "checkouts:\n  acme/widgets: " + str(checkout) + "\n"
        )
        found, packet = run_packet(
            self.root, clean_gh(), repos_override=["acme/widgets"]
        )
        (section,) = packet["repos"]
        roadmap = section["roadmap"]
        self.assertEqual(roadmap["done"], 1)
        self.assertEqual(roadmap["derivation"]["state"], "source-state")
        summary = self._summary(found)
        self.assertIn("state NOT derived:", summary)
        self.assertIn(
            "source-state, UNMEASURED against the board", summary
        )


WINDOW_ROADMAP_SOURCE = """\
milestones:
  M1: Core

items:
  - id: old-piece
    title: Old piece
    milestone: M1
    issue: 3
    status: planned
  - id: new-piece
    title: New piece
    milestone: M1
    issue: 1005
    status: planned
"""


class PacketWindowTests(unittest.TestCase):
    """Issue #876: the repo read's list window. A `gh` list
    call answers the newest `--limit` records; the packet's
    read once stood on a single 1000-record window, so on a
    repo past 1000 issues every older cited issue was silently
    absent from the board and the roadmap derivation degraded
    as though the issue did not exist. The read now grows its
    window until a short read proves the set whole — and a
    window that never comes back short is a problem, never a
    partial board."""

    def setUp(self):
        self.tmp, self.root = make_tree()
        self.addCleanup(self.tmp.cleanup)
        seed_state(self.root, {"default": {"acme/widgets": T0}})

    def _write_config(self, text):
        (self.root / "design").mkdir(exist_ok=True)
        (tree_path(self.root, "design/status.yaml")).write_text(
            text, encoding="utf-8"
        )

    def test_cited_issue_beyond_the_list_window_is_still_read(self):
        # 1005 issues: the opening window (1000) surfaces only
        # #6..#1005, so old-piece's citation (#3, closed) stands
        # below the window's floor on the first read.
        board = [
            issue(n, state="CLOSED", closed="2026-01-11T00:00:00Z")
            if n == 3 else issue(n)
            for n in range(1, 1006)
        ]
        gh = WindowedGhApi(
            issues={"acme/widgets": board},
            prs={"acme/widgets": []},
            api=github_api(WINDOW_ROADMAP_SOURCE),
        )
        self._write_config("read: github\n")
        found, packet = run_packet(
            self.root, gh, repos_override=["acme/widgets"]
        )
        self.assertEqual(found.status, "PASS")
        (section,) = packet["repos"]
        roadmap = section["roadmap"]
        self.assertEqual(
            roadmap["derivation"],
            {"state": "live", "changed": ["old-piece"]},
        )
        self.assertEqual(roadmap["done"], 1)
        self.assertEqual(roadmap["total"], 2)
        # The window grew: the first read filled it exactly, so
        # the read was made again with a wider window, and the
        # section's counts stand on the whole set.
        self.assertEqual(gh.limits["issue"], [1000, 4000])
        self.assertEqual(section["issues"]["remaining_open"], 1004)

    def test_window_that_never_comes_back_short_is_a_problem(self):
        gh = EndlessGh()
        with mock.patch.object(found, "_gh", gh), mock.patch.object(
            statuspacket, "_gh_on_path", lambda: True
        ), mock.patch.object(statuspacket, "_LIST_WINDOW_CEILING", 4000):
            _section, problem, states = statuspacket._read_repo(
                "acme/widgets", None
            )
        self.assertIn("still fills a 4000-record window", problem)
        self.assertIn("cannot prove it covers the repo whole", problem)
        self.assertEqual(states, {})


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
        (tree_path(root, "design/status-watermarks.json")).write_text(
            "{not json", encoding="utf-8"
        )
        found, packet = run_packet(root, clean_gh(), repos_override=["acme/widgets"])
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "bad-state")
        self.assertIsNone(packet)


class SignalSettingTests(unittest.TestCase):
    """The signal gate's declared mode (issue #526): the
    `signal:` setting parses at both levels, layers like
    the gates path, and refuses shapes it cannot read —
    an unreadable mode must never default to binding."""

    def load(self, text):
        tmp, root = make_tree({"design/status.yaml": text})
        self.addCleanup(tmp.cleanup)
        return statuspacket.load_config(root)

    def test_undeclared_mode_stays_undeclared(self):
        config, problems = self.load("repos:\n  - acme/widgets\n")
        self.assertEqual(problems, [])
        self.assertEqual(config.signal_mode, "")
        watch = statuspacket.resolve_watch(config, "default", None, "")
        self.assertEqual(watch.signal_mode, "")

    def test_top_level_mode_resolves(self):
        config, problems = self.load(
            "signal:\n  mode: binding\nrepos:\n  - acme/widgets\n"
        )
        self.assertEqual(problems, [])
        self.assertEqual(config.signal_mode, "binding")
        watch = statuspacket.resolve_watch(config, "default", None, "")
        self.assertEqual(watch.signal_mode, "binding")

    def test_profile_mode_wins_over_top_level(self):
        config, problems = self.load(
            "signal:\n  mode: binding\n"
            "requesters:\n  hub:\n    signal:\n      mode: shadow\n"
        )
        self.assertEqual(problems, [])
        watch = statuspacket.resolve_watch(config, "hub", None, "")
        self.assertEqual(watch.signal_mode, "shadow")
        watch = statuspacket.resolve_watch(config, "default", None, "")
        self.assertEqual(watch.signal_mode, "binding")

    def test_unknown_mode_word_is_a_problem(self):
        _config, problems = self.load("signal:\n  mode: loud\n")
        self.assertTrue(
            any("signal" in p and "loud" in p for p in problems),
            problems,
        )

    def test_scalar_signal_is_a_problem(self):
        _config, problems = self.load("signal: binding\n")
        self.assertTrue(any("signal" in p for p in problems), problems)

    def test_unknown_signal_key_is_a_problem(self):
        _config, problems = self.load("signal:\n  force: yes\n")
        self.assertTrue(any("force" in p for p in problems), problems)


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
        # The example declares no top-level mode (its line paid
        # for rows-check's about entry, issue #522); the watch
        # still resolves to the rolling default below.
        self.assertEqual(config.mode, "")
        # The example declares no top-level read either (its
        # line paid for orient's about entry, issue #615);
        # either level may declare it, stated in words on
        # the about output's requesters line (the read key's
        # own line paid for the pr-verify entry, issue
        # #729), and the watch below resolves to the
        # checkout default.
        self.assertEqual(config.read, "")
        self.assertEqual(config.read_repos, {})
        # The example declares no top-level repos either
        # (its line paid for claim's about entry, issue
        # #681); the default pool's shape is stated in
        # words on the about output's requesters line
        # (the repos key's own line paid for the
        # closure-sweep entry, issue #638), and an
        # unconfigured requester below watches the empty
        # default pool the example leaves.
        self.assertEqual(config.repos, [])
        # The example carries one profile (its second,
        # gadget-watch, paid for the signal command's
        # about entry, issue #526); that a tree may carry
        # several profiles is stated in words on the
        # about output's requesters line.
        self.assertEqual(list(config.requesters), ["hub"])
        hub = config.requesters["hub"]
        self.assertEqual(hub.mode, "")
        # The example's hub profile declares no repos
        # either (its repos line paid for pr-sweep's
        # about entry, issue #838); a profile's pool —
        # a flow list standing on a single line — is
        # stated in words on the about output's
        # requesters line and carried in full by the
        # manual's worked config, and the watch below
        # resolves to the empty pool it leaves.
        self.assertEqual(hub.repos, [])
        # The example declares no checkouts (its block
        # paid for verify-check's about entry, issue
        # #526 slice 4); the checkouts: shape is stated
        # in words on the about output's checkouts line.
        self.assertEqual(config.checkouts, {})
        watch = statuspacket.resolve_watch(config, "hub", None, "")
        self.assertEqual(watch.mode, "rolling")
        self.assertEqual(watch.repos, hub.repos)
        self.assertEqual(watch.read_for("acme/widgets"), "checkout")
        # An unconfigured requester name watches the
        # default pool under the same defaults — the
        # pool the example leaves empty (see above).
        watch = statuspacket.resolve_watch(config, "gadget-watch", None, "")
        self.assertEqual(watch.mode, "rolling")
        self.assertEqual(watch.repos, [])
        self.assertEqual(watch.read_for("acme/widgets"), "checkout")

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
        # The checkouts key's explanation rides the
        # requesters line as a clause (its dedicated
        # line paid for the merged meeting of the
        # receipts-draft and scripture-check entries,
        # issues #677 and #675; the manual carries the
        # checkouts shape in full). The mode key's
        # explanation rides the read line the same
        # way (its dedicated line paid for the
        # friction-scrape entry, issue #639; the
        # manual carries the mode's shape in full),
        # and the repos key's explanation rides the
        # requesters line the same way (its
        # dedicated line paid for the closure-sweep
        # entry, issue #638; the manual carries the
        # pool's shape in full). The read key's
        # explanation now rides the requesters line
        # too (its dedicated line paid for the
        # pr-verify entry, issue #729; the manual
        # carries the read shape in full), so the
        # requesters line is the one key line the
        # about output still carries.
        for key in ("requesters",):
            self.assertTrue(
                any(line.startswith(f"{key} —") for line in out.buffered),
                f"about output explains {key}",
            )
        self.assertTrue(
            any(
                "read: checkout (the default)" in line
                for line in out.buffered
            ),
            "about output states the read key's point in words",
        )
        self.assertTrue(
            any(
                "rolling keeps one status-packet.json" in line
                for line in out.buffered
            ),
            "about output states the mode key's point in words",
        )
        self.assertTrue(
            any(
                "repos: names the default pool" in line
                for line in out.buffered
            ),
            "about output states the repos key's point in words",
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
            Path(__file__).resolve().parents[3] / "docs" / "status" / "configuring-the-watch.md"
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
        with mock.patch.object(found, "_gh", clean_gh()), mock.patch.object(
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


LATER_ISO = "2026-01-17T12:00:00Z"
THIRD = datetime(2026, 1, 18, 12, 0, 0, tzinfo=timezone.utc)
THIRD_ISO = "2026-01-18T12:00:00Z"


class StampGh(FakeGhApi):
    """FakeGhApi plus the run stamp's probe answers (issue
    #875): the repository read carries the open count the
    probe checks (open issues and PRs together, the REST
    figure), the ``since`` activity read answers the records
    the test says were touched since the stamp (``activity``,
    empty by default), and the GraphQL citation read answers
    each cited issue's state from ``graphql_states`` — a
    number absent from the map answers null, an issue GitHub
    no longer has."""

    def __init__(self, *args, activity=None, graphql_states=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.activity = activity if activity is not None else []
        self.graphql_states = graphql_states or {}

    def __call__(self, *args):
        if args[0] == "api" and len(args) > 1:
            path = args[1]
            if path == "graphql":
                self.calls.append(args)
                query = next(a for a in args if a.startswith("query="))
                numbers = [
                    int(n)
                    for n in re.findall(r"issue\(number: (\d+)\)", query)
                ]
                repository = {}
                for k, number in enumerate(numbers):
                    state = self.graphql_states.get(number)
                    repository[f"c{k}"] = (
                        None if state is None else {"state": state}
                    )
                return json.dumps({"data": {"repository": repository}})
            if "/issues?since=" in path:
                self.calls.append(args)
                return json.dumps(self.activity)
            base = self.api.get(path)
            if isinstance(base, dict) and "default_branch" in base:
                self.calls.append(args)
                repo = path[len("repos/"):]
                open_total = sum(
                    1
                    for rec in self.issues.get(repo, [])
                    if rec["state"] == "OPEN"
                ) + sum(
                    1
                    for rec in self.prs.get(repo, [])
                    if rec["state"] == "OPEN"
                )
                return json.dumps(
                    {**base, "open_issues_count": open_total}
                )
        return super().__call__(*args)


def stamp_gh(issues=DERIVE_BOARD_ISSUES, text=DERIVE_ROADMAP_SOURCE, **kwargs):
    """A github-mode StampGh whose roadmap source cites the
    issues its reads answer — board, GraphQL citation read
    and probes standing over one fixture, as in a real run."""
    kwargs.setdefault(
        "graphql_states",
        {rec["number"]: rec["state"] for rec in issues},
    )
    return StampGh(
        issues={"acme/widgets": issues},
        prs={"acme/widgets": []},
        api=github_api(text),
        **kwargs,
    )


def read_stamps(root):
    path = tree_path(root, "design/status-watermarks.json")
    return json.loads(path.read_text(encoding="utf-8")).get("stamps", {})


def list_calls(gh):
    """The full-read calls a run made: the `gh issue/pr list`
    reads the stamp reuse exists to skip."""
    return [c for c in gh.calls if c[0] in ("issue", "pr")]


class PacketStampTests(unittest.TestCase):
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

    def test_a_changed_citation_rederives_and_restamps(self):
        run_packet(self.root, stamp_gh(), repos_override=["acme/widgets"])
        board = [
            (
                issue(14, state="CLOSED", closed="2026-01-17T00:00:00Z")
                if rec["number"] == 14
                else rec
            )
            for rec in DERIVE_BOARD_ISSUES
        ]
        gh = stamp_gh(issues=board, activity=[board[3]])
        found, packet = run_packet(
            self.root, gh, repos_override=["acme/widgets"], now=LATER
        )
        self.assertNotEqual(list_calls(gh), [])
        (section,) = packet["repos"]
        roadmap = section["roadmap"]
        self.assertNotIn("reused_stamp", roadmap["derivation"])
        self.assertFalse(roadmap["stamp"]["reused"])
        self.assertEqual(roadmap["stamp"]["run_at"], LATER_ISO)
        # open-piece's only citation closed: it derives done.
        self.assertEqual(roadmap["done"], 2)
        stamp = read_stamps(self.root)["default"]["acme/widgets"]
        self.assertEqual(stamp["run_at"], LATER_ISO)
        self.assertEqual(stamp["citations"]["14"], "CLOSED")
        self.assertEqual(stamp["items"]["open-piece"], "done")

    def test_a_moved_head_rederives(self):
        run_packet(self.root, stamp_gh(), repos_override=["acme/widgets"])
        text = DERIVE_ROADMAP_SOURCE.replace(
            "Landed piece", "Landed piece, renamed"
        )
        api = github_api(text)
        api["repos/acme/widgets/contents/design/roadmap.yaml"]["sha"] = (
            "f" * 40
        )
        gh = StampGh(
            issues={"acme/widgets": DERIVE_BOARD_ISSUES},
            prs={"acme/widgets": []},
            api=api,
            graphql_states={
                rec["number"]: rec["state"] for rec in DERIVE_BOARD_ISSUES
            },
        )
        found, packet = run_packet(
            self.root, gh, repos_override=["acme/widgets"], now=LATER
        )
        self.assertNotEqual(list_calls(gh), [])
        (section,) = packet["repos"]
        roadmap = section["roadmap"]
        self.assertNotIn("reused_stamp", roadmap["derivation"])
        self.assertEqual(roadmap["stamp"]["head"]["sha"], "f" * 40)
        stamp = read_stamps(self.root)["default"]["acme/widgets"]
        self.assertEqual(stamp["head"]["sha"], "f" * 40)
        self.assertEqual(stamp["run_at"], LATER_ISO)

    def test_a_stamped_failure_is_reused_then_paid_again_on_change(self):
        board = [rec for rec in DERIVE_BOARD_ISSUES if rec["number"] != 14]
        found, packet = run_packet(
            self.root, stamp_gh(issues=board),
            repos_override=["acme/widgets"],
        )
        (section,) = packet["repos"]
        self.assertEqual(
            section["roadmap"]["derivation"]["state"], "source-state"
        )
        stamp = read_stamps(self.root)["default"]["acme/widgets"]
        self.assertEqual(stamp["derivation"]["state"], "source-state")
        self.assertIsNone(stamp["citations"]["14"])
        # Second run, nothing changed: the failure is reused,
        # not re-paid — no list reads, and the line names both
        # the failure and the reuse.
        gh = stamp_gh(issues=board)
        found, packet = run_packet(
            self.root, gh, repos_override=["acme/widgets"], now=LATER
        )
        self.assertEqual(list_calls(gh), [])
        (section,) = packet["repos"]
        derivation = section["roadmap"]["derivation"]
        self.assertEqual(derivation["state"], "source-state")
        self.assertEqual(derivation["reused_stamp"]["run_at"], NOW_ISO)
        summary = self._summary(found)
        self.assertIn("state NOT derived:", summary)
        self.assertIn("reused", summary)
        # Third run: the missing citation lands on the board —
        # the derivation is paid again and now runs live.
        gh = stamp_gh(activity=[DERIVE_BOARD_ISSUES[3]])
        found, packet = run_packet(
            self.root, gh, repos_override=["acme/widgets"], now=THIRD
        )
        self.assertNotEqual(list_calls(gh), [])
        (section,) = packet["repos"]
        derivation = section["roadmap"]["derivation"]
        self.assertEqual(derivation["state"], "live")
        self.assertNotIn("reused_stamp", derivation)
        stamp = read_stamps(self.root)["default"]["acme/widgets"]
        self.assertEqual(stamp["run_at"], THIRD_ISO)
        self.assertEqual(stamp["citations"]["14"], "OPEN")

    def test_a_malformed_stamp_is_no_stamp(self):
        run_packet(self.root, stamp_gh(), repos_override=["acme/widgets"])
        path = tree_path(self.root, "design/status-watermarks.json")
        state = json.loads(path.read_text(encoding="utf-8"))
        state["stamps"]["default"]["acme/widgets"]["open_total"] = "many"
        path.write_text(json.dumps(state), encoding="utf-8")
        gh = stamp_gh()
        found, packet = run_packet(
            self.root, gh, repos_override=["acme/widgets"], now=LATER
        )
        self.assertEqual(found.status, "PASS")
        self.assertNotEqual(list_calls(gh), [])
        self.assertEqual(found.fields["stamps_reused"], 0)
        stamp = read_stamps(self.root)["default"]["acme/widgets"]
        self.assertEqual(stamp["open_total"], 2)

    def test_checkout_mode_stamps_and_reuses(self):
        checkout = self.root / "checkout"
        (checkout / "design").mkdir(parents=True)
        (tree_path(checkout, "design/roadmap.yaml")).write_text(
            DERIVE_ROADMAP_SOURCE, encoding="utf-8"
        )
        (tree_path(self.root, "design/status.yaml")).write_text(
            "checkouts:\n  acme/widgets: " + str(checkout) + "\n",
            encoding="utf-8",
        )

        def checkout_gh():
            return StampGh(
                issues={"acme/widgets": WIDGET_ISSUES},
                prs={"acme/widgets": WIDGET_PRS},
                api=github_api(),
                graphql_states={},
            )

        found, packet = run_packet(
            self.root, checkout_gh(), repos_override=["acme/widgets"]
        )
        (section,) = packet["repos"]
        self.assertEqual(
            section["roadmap"]["derivation"]["state"], "source-state"
        )
        stamp = read_stamps(self.root)["default"]["acme/widgets"]
        self.assertEqual(stamp["head"]["source"], "checkout")
        self.assertIn("text_sha256", stamp["head"])
        gh = checkout_gh()
        found, packet = run_packet(
            self.root, gh, repos_override=["acme/widgets"], now=LATER
        )
        self.assertEqual(list_calls(gh), [])
        (section,) = packet["repos"]
        derivation = section["roadmap"]["derivation"]
        self.assertEqual(derivation["state"], "source-state")
        self.assertEqual(
            derivation["reused_stamp"]["head"], "checkout unversioned"
        )
        self.assertEqual(found.fields["stamps_reused"], 1)


AXIS_ROUTES = """\
version: 1
doors:
  core:
    file: docs/core.md
    read_when: the core system
    systems: [acme-core]
    jobs:
      changelog: docs/core.md
  status:
    file: docs/status.md
    read_when: status work
    jobs:
      packet: docs/status.md
      report: docs/status.md
doorless_systems: [root suite]
"""

AXIS_CODEMAP = """\
# Code map

| System | Live files |
| --- | --- |
| acme-core — the core system | `packages/core/src/` + `packages/core/tests/` |
| root suite | `tests/` |
"""


def _blob(text, sha):
    raw = text.encode("utf-8")
    return {
        "sha": sha,
        "size": len(raw),
        "content": base64.b64encode(raw).decode("ascii"),
    }


def axis_api(repo="acme/widgets", roadmap=GITHUB_ROADMAP_SOURCE):
    """The api fixture map for one repo carrying a roadmap
    and a map (routes + code-map) on its default branch."""
    api = github_api(roadmap, repo)
    api[f"repos/{repo}/contents/design/routes.yaml"] = _blob(
        AXIS_ROUTES, "routes-sha"
    )
    api[f"repos/{repo}/contents/design/code-map.md"] = _blob(
        AXIS_CODEMAP, "codemap-sha"
    )
    return api


def axis_issue(number, body="", **kwargs):
    rec = issue(number, **kwargs)
    rec["body"] = body
    return rec


def axis_pr(number, files=(), **kwargs):
    rec = pr(number, **kwargs)
    rec["files"] = [{"path": p} for p in files]
    return rec


AXIS_ISSUES = [
    axis_issue(1, created="2026-01-01T00:00:00Z"),
    axis_issue(2, created="2026-01-12T00:00:00Z",
               body="Row (predicted): acme-core\n"),
    axis_issue(3, state="CLOSED", created="2026-01-02T00:00:00Z",
               closed="2026-01-13T00:00:00Z",
               body="Row: none — door:status\n"),
    axis_issue(5, created="2025-12-20T00:00:00Z",
               body="Row: none — programme\n"),
    axis_issue(6, created="2025-12-20T00:00:00Z",
               body="Row: none — door:page\n"),
]
AXIS_PRS = [
    axis_pr(10, state="MERGED", merged="2026-01-14T00:00:00Z",
            files=["packages/core/src/mod.py"]),
    axis_pr(11, created="2026-01-03T00:00:00Z", files=["docs/status.md"]),
    axis_pr(13, created="2026-01-15T00:00:00Z", files=["README.md"]),
]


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


class RoadmapItemStatesTests(unittest.TestCase):
    """The per-item derivation read (issue #1293): the cured
    reader's derivation stated per item — the same parse, the
    same citation collection, the same board rule and ahead
    discipline as the summary's, so a divergence it names is
    the divergence the packet's own derivation names."""

    TEXT = (
        "mode: milestones\n"
        "milestones:\n"
        "  M1: \"First\"\n"
        "items:\n"
        "  - id: alpha\n"
        "    title: Alpha work\n"
        "    milestone: M1\n"
        "    issue: 10\n"
        "    status: planned\n"
        "  - id: beta\n"
        "    title: Beta work (also cites #11)\n"
        "    milestone: M1\n"
        "    issue: 12\n"
        "    status: done\n"
        "  - id: gamma\n"
        "    title: Gamma ahead\n"
        "    milestone: M1\n"
        "    issue: 13\n"
        "    status: in-progress\n"
        "    ahead: shipped to the lab already\n"
        "  - id: delta\n"
        "    title: Delta manual\n"
        "    milestone: M1\n"
        "    manual: kept by hand\n"
    )
    STATES = {10: "CLOSED", 11: "CLOSED", 12: "OPEN", 13: "OPEN"}

    def read(self, states=STATES):
        read, problem = roadmap_item_states(self.TEXT, states)
        self.assertEqual(problem, "")
        return read

    def by_id(self, read):
        return {r["id"]: r for r in read["items"]}

    def test_per_item_derivation(self):
        items = self.by_id(self.read())
        alpha = items["alpha"]
        self.assertEqual(alpha["stored"], "planned")
        self.assertEqual(alpha["board"], "done")
        self.assertEqual(alpha["carried"], "done")
        self.assertFalse(alpha["ahead"])
        self.assertEqual(alpha["citations"], [10])
        beta = items["beta"]
        self.assertEqual(beta["citations"], [12, 11])
        self.assertEqual(beta["board"], "in-progress")
        self.assertEqual(beta["carried"], "in-progress")

    def test_ahead_item_carries_its_stored_status(self):
        gamma = self.by_id(self.read())["gamma"]
        self.assertTrue(gamma["ahead"])
        self.assertEqual(gamma["board"], "planned")
        self.assertEqual(gamma["carried"], "in-progress")

    def test_uncited_and_manual_items_have_nothing_to_derive(self):
        delta = self.by_id(self.read())["delta"]
        self.assertEqual(delta["citations"], [])
        self.assertIsNone(delta["board"])
        self.assertEqual(delta["carried"], "planned")

    def test_agrees_with_the_summarys_derivation(self):
        from datetime import date
        read = self.read()
        section, problem = roadmap_summary(
            self.TEXT, date(2026, 12, 19), self.STATES)
        self.assertEqual(problem, "")
        derivation = section["derivation"]
        changed = {
            r["id"] for r in read["items"]
            if r["board"] is not None and not r["ahead"]
            and r["carried"] != r["stored"]
        }
        self.assertEqual(changed, set(derivation["changed"]))
        ahead = {r["id"] for r in read["items"] if r["ahead"]}
        self.assertEqual(ahead, set(derivation["ahead"]))

    def test_no_board_read_degrades_whole(self):
        read, problem = roadmap_item_states(self.TEXT, None)
        self.assertEqual(problem, "")
        self.assertFalse(read["live"])
        self.assertTrue(read["reason"])
        for record in read["items"]:
            self.assertIsNone(record["board"])

    def test_uncovered_citation_degrades_whole(self):
        read, problem = roadmap_item_states(self.TEXT, {10: "CLOSED"})
        self.assertEqual(problem, "")
        self.assertFalse(read["live"])
        self.assertIn("beta", read["reason"])
        for record in read["items"]:
            self.assertIsNone(record["board"])

    def test_roadmap_citing_nothing_is_live_by_construction(self):
        text = (
            "mode: milestones\n"
            "milestones:\n"
            "  M1: \"First\"\n"
            "items:\n"
            "  - id: solo\n"
            "    title: Solo work\n"
            "    milestone: M1\n"
            "    manual: kept by hand\n"
        )
        read, problem = roadmap_item_states(text, None)
        self.assertEqual(problem, "")
        self.assertTrue(read["live"])

    def test_parse_problem_surfaces(self):
        read, problem = roadmap_item_states("bogus: true\n", {})
        self.assertIsNone(read)
        self.assertIn("top-level", problem)


# The door map the db read's document view supplies. A copy of
# the statusdoors fixture, kept here so this file does not
# import another test module.
_DB_ROUTES = """\
version: 1
doors:
  status:
    file: docs/status.md
    read_when: status work
    jobs:
      packet: docs/status.md
"""

_DB_CODEMAP = """\
# Code map

| System | Live files |
| --- | --- |
| status — the status packet | `packages/gameright-core/src/gameright/core/statuspacket.py` |
"""

_DB_ROADMAP = """\
milestones:
  M1: Core

items:
  - id: only-piece
    title: Only piece
    milestone: M1
    issue: 31
    status: planned
"""

_DB_READ_AT = "2026-01-16T12:00:01Z"


def _db_issue(number, state="open", opened="2026-01-01T00:00:00Z",
              closed=None, body=""):
    return {
        "number": number,
        "title": f"Issue {number}",
        "state": state,
        "opened_at": opened,
        "closed_at": closed,
        "body": body,
    }


def _db_pr(number, state="open", opened="2026-01-01T00:00:00Z",
           merged=None, files=()):
    return {
        "number": number,
        "title": f"PR {number}",
        "state": state,
        "opened_at": opened,
        "merged_at": merged,
        "files": list(files),
    }


def _db_success_records():
    """One repo's prepared-view answer: the widget window, plus
    a closed citation the roadmap derives, and the design
    documents the door axis and the roadmap read."""
    return {
        "database": "gameright_signal",
        "read_at": _DB_READ_AT,
        "issues": [
            _db_issue(1),
            _db_issue(
                2, opened="2026-01-12T00:00:00Z",
                body="Row: none — door:status\n",
            ),
            _db_issue(
                3, state="closed", opened="2026-01-02T00:00:00Z",
                closed="2026-01-13T00:00:00Z",
            ),
            _db_issue(
                4, state="closed", opened="2025-12-01T00:00:00Z",
                closed="2026-01-05T00:00:00Z",
            ),
            _db_issue(5, opened="2025-12-20T00:00:00Z"),
            _db_issue(
                31, state="closed", opened="2025-11-01T00:00:00Z",
                closed="2025-12-01T00:00:00Z",
            ),
        ],
        "prs": [
            _db_pr(
                10, state="merged", merged="2026-01-14T00:00:00Z",
                files=["docs/status.md"],
            ),
            _db_pr(11, opened="2026-01-03T00:00:00Z"),
            _db_pr(
                12, state="closed", opened="2025-12-01T00:00:00Z",
            ),
            _db_pr(13, opened="2026-01-15T00:00:00Z"),
        ],
        "documents": [
            {"path": "design/roadmap.yaml", "body": _DB_ROADMAP, "sha": "abc"},
            {"path": "design/routes.yaml", "body": _DB_ROUTES, "sha": "def"},
            {"path": "design/code-map.md", "body": _DB_CODEMAP, "sha": "ghi"},
        ],
    }


class DbReadTests(unittest.TestCase):
    """Issue #1845: the packet's db read counts the window from
    the prepared views. The reader is injected, so the test
    never opens PostgreSQL and never calls gh."""

    def setUp(self):
        self.tmp, self.root = make_tree({"design/status.yaml": (
                "read: db\n"
                "db:\n"
                "  deployment: \"C:/not/a/deployment\"\n"
            ),
        })
        self.addCleanup(self.tmp.cleanup)
        seed_state(self.root, {"default": {"acme/widgets": T0}})

    def _run(self, reader, gh=None):
        if gh is None:
            def gh(*_args):
                raise AssertionError("gh was called on a db read")
        with mock.patch.object(statuspacket, "_db_reader", reader):
            return run_packet(
                self.root, gh, repos_override=["acme/widgets"],
            )

    def test_window_roadmap_and_doors_come_from_the_views(self):
        seen = []

        def reader(deployment, repo):
            seen.append((deployment, repo))
            return _db_success_records()

        found, packet = self._run(reader)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(seen, [("C:/not/a/deployment", "acme/widgets")])
        self.assertEqual(found.fields["stamps_reused"], 0)
        text = "\n".join(found.lines)
        self.assertIn(
            "db gameright_signal@2026-01-16T12:00:01Z", text,
        )
        self.assertIn("by door:", text)
        (section,) = packet["repos"]
        self.assertEqual(section["read"], "ok")
        self.assertEqual(section["db"]["database"], "gameright_signal")
        self.assertEqual(section["db"]["read_at"], _DB_READ_AT)
        issues = section["issues"]
        self.assertEqual([e["number"] for e in issues["new"]], [2])
        self.assertEqual([e["number"] for e in issues["closed"]], [3])
        self.assertEqual(issues["remaining_open"], 3)
        prs = section["prs"]
        self.assertEqual([e["number"] for e in prs["merged"]], [10])
        self.assertEqual([e["number"] for e in prs["open"]], [11, 13])
        self.assertEqual(section["roadmap"]["derivation"]["state"], "live")
        self.assertEqual(
            section["roadmap"]["derivation"]["changed"], ["only-piece"],
        )
        self.assertEqual(section["doors"]["map"]["source"], "db")
        self.assertGreaterEqual(
            section["doors"]["counts"]["status"]["new_issues"], 1,
        )
        self.assertEqual(
            read_state(self.root)["default"]["acme/widgets"], NOW_ISO,
        )
        self.assertEqual(read_stamps(self.root), {})

    def test_a_missing_moment_fails_named_and_ignores_the_stamp(self):
        path = tree_path(self.root, "design/status-watermarks.json")
        state = json.loads(path.read_text(encoding="utf-8"))
        state["version"] = 3
        state["roadmaps"] = {
            "default": {
                "acme/widgets": {"done": 999, "total": 999, "percent": 999},
            },
        }
        state["stamps"] = {
            "default": {
                "acme/widgets": {
                    "open_total": 999,
                    "section": {
                        "issues": {"remaining_open": 999},
                        "roadmap": {"done": 999, "total": 999, "percent": 999},
                    },
                },
            },
        }
        path.write_text(json.dumps(state), encoding="utf-8")

        def reader(_deployment, _repo):
            records = _db_success_records()
            records["issues"][2]["closed_at"] = None
            return records

        found, packet = self._run(reader)
        self.assertEqual(found.status, "INFO")
        rendered = "\n".join(found.lines) + json.dumps(packet)
        self.assertIn("no closed_at", rendered)
        self.assertNotIn("999", rendered)
        self.assertEqual(found.fields["stamps_reused"], 0)
        self.assertEqual(packet["repos"][0]["read"], "failed")
        self.assertEqual(
            read_state(self.root)["default"]["acme/widgets"], T0,
        )

    def test_an_empty_document_listing_fails_named(self):
        def reader(_deployment, _repo):
            records = _db_success_records()
            records["documents"] = []
            return records

        found, packet = self._run(reader)
        self.assertEqual(found.status, "INFO")
        rendered = "\n".join(found.lines)
        self.assertIn("standing_status_documents", rendered)
        self.assertIn("no design documents", rendered)
        self.assertEqual(packet["repos"][0]["read"], "failed")
        self.assertEqual(
            read_state(self.root)["default"]["acme/widgets"], T0,
        )

    def test_the_read_choice_names_db(self):
        registry = Registry()
        definitions.register(registry)
        for name in ("packet", "report", "populate"):
            command = registry.get("status", name)
            read = next(arg for arg in command.args if arg.name == "read")
            self.assertIn("db", read.choices)
            self.assertIn("never falls back to a stamp", read.help)


if __name__ == "__main__":
    unittest.main()
