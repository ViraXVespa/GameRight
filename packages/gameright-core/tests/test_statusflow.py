"""``gameright status populate`` / ``gameright status
generate`` tests (issue #961): the two-request Status Update
flow — populate fixes the window and writes the staging and
per-repo PR report files, generate composes the report from
them without moving a watermark, the stamp is the read's
finish, and the composed report carries live state with
standing history counted.

Every GitHub read is fixture output injected by patching the
module's gh seams, in the status suites' standing shape;
windows are pinned by passing explicit run instants, and the
read-finish stamp is pinned by patching the packet's finish
seam.
"""
import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import definitions, found, mcp, statuspacket, statustool
from gameright.core.statusclaims import section_lines_composed
from gameright.core.statusflow import build_generate, build_populate

T0 = "2026-01-10T00:00:00Z"  # the seeded watermark
NOW = datetime(2026, 1, 16, 12, 0, 0, tzinfo=timezone.utc)
FINISH = NOW + timedelta(minutes=5)
FINISH_ISO = "2026-01-16T12:05:00Z"
LATER = datetime(2026, 1, 17, 12, 0, 0, tzinfo=timezone.utc)
LATER_FINISH = LATER + timedelta(minutes=3)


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


WIDGET_ISSUES = [
    issue(1),
    issue(2, created="2026-01-12T00:00:00Z"),
    issue(3, state="CLOSED", created="2026-01-02T00:00:00Z",
          closed="2026-01-13T00:00:00Z"),
    issue(5, created="2025-12-20T00:00:00Z"),
]
WIDGET_PRS = [pr(10, state="MERGED", merged="2026-01-14T00:00:00Z")]

ROADMAP = """\
mode: milestones
milestones:
  M1: First leg

items:
  - id: a
    title: A
    milestone: M1
    status: done
  - id: b
    title: B
    milestone: M1
    status: planned
"""

CHECKPOINT = """\
# Driver checkpoint

## Active Work (machine-lifted — gameright status report)
- widgets - Wiring the status report

## Stall check
Nothing stalled.
"""

CONFIG = """\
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


class FakeGh:
    def __init__(self, issues=None, prs=None):
        self.issues = issues or {}
        self.prs = prs or {}

    def __call__(self, *args):
        verb = args[0]
        repo = args[args.index("--repo") + 1]
        data = (self.issues if verb == "issue" else self.prs).get(repo, [])
        return json.dumps(data)


def clean_gh():
    return FakeGh(
        issues={"acme/widgets": WIDGET_ISSUES},
        prs={"acme/widgets": WIDGET_PRS},
    )


def _current_published(dist):
    return {
        "latest": statustool.__version__,
        "versions": [statustool.__version__],
    }


def patched(gh):
    return (
        mock.patch.object(found, "_gh", gh),
        mock.patch.object(statuspacket, "_gh_on_path", lambda: True),
        mock.patch.object(statustool, "_pypi_read", _current_published),
    )


def flow_tree(config=CONFIG, checkpoint=CHECKPOINT):
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    files = {
        "design/status.yaml": config,
        "checkout/design/roadmap.yaml": ROADMAP,
    }
    if checkpoint is not None:
        files["checkpoint.md"] = checkpoint
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    seed_state(
        root,
        {"hub": {"acme/widgets": T0}},
        {"hub": {"acme/widgets": {"done": 1, "total": 2, "percent": 50}}},
    )
    return tmp, root


def seed_state(root, marks, roadmaps=None):
    state = {"version": 2, "watermarks": marks}
    if roadmaps is not None:
        state["roadmaps"] = roadmaps
    path = root / "design" / "status-watermarks.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state), encoding="utf-8")


def read_state(root):
    path = root / "design" / "status-watermarks.json"
    return json.loads(path.read_text(encoding="utf-8"))


def run_populate(root, gh, finish=FINISH, **kwargs):
    kwargs.setdefault("now", NOW)
    kwargs.setdefault("requester", "hub")
    gh_patch, path_patch, pypi_patch = patched(gh)
    finish_patch = mock.patch.object(
        statuspacket, "_read_finish", lambda now: finish
    )
    with gh_patch, path_patch, pypi_patch, finish_patch:
        return build_populate(root, **kwargs)


def run_generate(root, **kwargs):
    kwargs.setdefault("requester", "hub")
    return build_generate(root, **kwargs)


class PopulateTests(unittest.TestCase):
    def test_populate_writes_staging_and_pr_report(self):
        tmp, root = flow_tree()
        self.addCleanup(tmp.cleanup)
        found_, staging = run_populate(root, clean_gh())
        self.assertEqual(found_.status, "PASS")
        self.assertIsNotNone(staging)
        stage_file = root / "status-flow" / "staging-hub.json"
        self.assertTrue(stage_file.is_file())
        record = json.loads(stage_file.read_text(encoding="utf-8"))
        self.assertEqual(record["kind"], "gameright-status-staging")
        self.assertEqual(record["requester"], "hub")
        self.assertEqual(record["read_finished_at"], FINISH_ISO)
        pr_file = root / "status-flow" / "prs-hub-widgets.json"
        self.assertTrue(pr_file.is_file())
        pr_record = json.loads(pr_file.read_text(encoding="utf-8"))
        self.assertEqual(pr_record["repo"], "acme/widgets")
        self.assertEqual(pr_record["merged_count"], 1)
        self.assertEqual(pr_record["merged"][0]["number"], 10)
        self.assertEqual(pr_record["window"]["since"], T0)
        self.assertEqual(pr_record["window"]["until"], FINISH_ISO)

    def test_watermark_advances_to_the_read_finish_not_the_run_start(self):
        tmp, root = flow_tree()
        self.addCleanup(tmp.cleanup)
        run_populate(root, clean_gh())
        marks = read_state(root)["watermarks"]
        self.assertEqual(marks["hub"]["acme/widgets"], FINISH_ISO)

    def test_windows_tile_across_populates(self):
        tmp, root = flow_tree()
        self.addCleanup(tmp.cleanup)
        run_populate(root, clean_gh())
        found_, staging = run_populate(
            root, clean_gh(), finish=LATER_FINISH, now=LATER
        )
        self.assertEqual(found_.status, "PASS")
        section = staging["packet"]["repos"][0]
        self.assertEqual(section["window"]["since"], FINISH_ISO)
        clock = staging["packet"]["clocks"]["since_last_report"]
        self.assertEqual(clock["previous_run_at"], FINISH_ISO)
        self.assertIn("previous read finished", clock["source"])

    def test_populate_dry_run_writes_nothing(self):
        tmp, root = flow_tree()
        self.addCleanup(tmp.cleanup)
        before = (root / "design" / "status-watermarks.json").read_bytes()
        found_, staging = run_populate(root, clean_gh(), dry_run=True)
        self.assertEqual(found_.status, "PASS")
        self.assertIsNotNone(staging)
        self.assertFalse((root / "status-flow").exists())
        after = (root / "design" / "status-watermarks.json").read_bytes()
        self.assertEqual(before, after)

    def test_populate_without_checkpoint_refuses_before_the_window(self):
        config = CONFIG.replace("    checkpoint: checkpoint.md\n", "")
        tmp, root = flow_tree(config=config)
        self.addCleanup(tmp.cleanup)
        found_, staging = run_populate(root, clean_gh())
        self.assertEqual(found_.status, "FAIL")
        self.assertEqual(found_.fields["error"], "no-checkpoint")
        self.assertIsNone(staging)
        marks = read_state(root)["watermarks"]
        self.assertEqual(marks["hub"]["acme/widgets"], T0)


class GenerateTests(unittest.TestCase):
    def populated(self):
        tmp, root = flow_tree()
        self.addCleanup(tmp.cleanup)
        found_, _staging = run_populate(root, clean_gh())
        self.assertEqual(found_.status, "PASS")
        return root

    def test_generate_composes_the_report_file(self):
        root = self.populated()
        notables = root / "notables.json"
        notables.write_text(
            json.dumps({"repos": {"acme/widgets": ["Shipped the thing"]}}),
            encoding="utf-8",
        )
        found_, text = run_generate(root, notables="notables.json")
        self.assertEqual(found_.status, "PASS")
        report_file = root / "status-flow" / "report-hub.md"
        self.assertTrue(report_file.is_file())
        self.assertEqual(report_file.read_text(encoding="utf-8"), text)
        self.assertIn("Time Since Last Report: 156:00:00", text)
        self.assertIn("PRs Merged - 1", text)
        self.assertIn("~Notable Work~", text)
        self.assertIn("- Shipped the thing", text)
        self.assertIn("Claims check: no claims stand", text)

    def test_generate_moves_no_watermark_and_regenerates(self):
        root = self.populated()
        state_path = root / "design" / "status-watermarks.json"
        before = state_path.read_bytes()
        found_, first = run_generate(root)
        self.assertEqual(found_.status, "PASS")
        found_, second = run_generate(root)
        self.assertEqual(found_.status, "PASS")
        self.assertEqual(first, second)
        self.assertEqual(state_path.read_bytes(), before)

    def test_generate_without_staging_refuses(self):
        tmp, root = flow_tree()
        self.addCleanup(tmp.cleanup)
        found_, text = run_generate(root)
        self.assertEqual(found_.status, "FAIL")
        self.assertEqual(found_.fields["error"], "no-staging")
        self.assertIsNone(text)

    def test_generate_refuses_an_unknown_notables_repo(self):
        root = self.populated()
        notables = root / "notables.json"
        notables.write_text(
            json.dumps({"repos": {"acme/gadgets": ["Nope"]}}),
            encoding="utf-8",
        )
        found_, text = run_generate(root, notables="notables.json")
        self.assertEqual(found_.status, "FAIL")
        self.assertEqual(found_.fields["error"], "bad-notables")
        self.assertIsNone(text)
        self.assertFalse((root / "status-flow" / "report-hub.md").exists())


class ComposedClaimsTests(unittest.TestCase):
    def section(self):
        claim = {
            "agent": "Seat A", "row": "status", "batch": "", "door": "",
            "date": "2026-01-15", "since": "2026-01-15T00:00:00Z",
            "claimed_at": "2026-01-15T00:00:00Z",
            "last_activity": "2026-01-16T00:00:00Z",
            "released_at": "", "blocks": 1, "superseded": 0,
            "prs": [], "state": "standing",
        }
        rival = dict(claim, agent="Seat B", state="colliding")
        lapsed = dict(claim, agent="Seat C", state="lapsed")
        return {
            "state": "collision",
            "repos": [{
                "repo": "acme/widgets", "verdict": "read",
                "issues": [
                    {"issue": 7, "verdict": "collision",
                     "claims": [claim, rival], "malformed": []},
                    {"issue": 8, "verdict": "lapsed",
                     "claims": [lapsed],
                     "malformed": [{"at": "2026-01-01T00:00:00Z",
                                    "defect": "its Date: line is bad",
                                    "kind": "claim"}]},
                ],
            }],
            "counts": {"claims": 3, "collisions": 1, "lapsed": 1,
                       "released": 0, "malformed": 1},
            "provenance": "fixture",
        }

    def test_collisions_named_history_counted(self):
        lines = section_lines_composed(self.section())
        joined = "\n".join(lines)
        self.assertIn("widgets #7", joined)
        self.assertIn("Seat A", joined)
        self.assertIn("Seat B", joined)
        # The lapsed claim and the malformed attempt are
        # counted, never enumerated: no agent, no defect text.
        self.assertNotIn("Seat C", joined)
        self.assertNotIn("its Date: line is bad", joined)
        self.assertIn(
            "1 lapsed, 0 released, 1 malformed, 0 unrecorded "
            "and 0 scan-bounded", joined)
        self.assertIn("claims-check", joined)


class RegistryTests(unittest.TestCase):
    def test_the_flow_commands_are_registered_and_classified(self):
        from gameright.core.registry import load_registry

        registry = load_registry()
        names = {
            (cmd.group, cmd.name) for cmd in registry.commands()
        }
        self.assertIn(("status", "populate"), names)
        self.assertIn(("status", "generate"), names)
        self.assertEqual(mcp.ACCESS["status generate"], "write")
        self.assertTrue(callable(mcp.ACCESS["status populate"]))


if __name__ == "__main__":
    unittest.main()
