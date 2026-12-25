"""``gameright status report`` and the packet's clocks (issue
#475): deadline parsing, the clocks section, the roadmap memory
in the state, the renderer's golden shape, and its refusals.

Every GitHub read is fixture output injected by patching the
module's gh seams, as in test_statuspacket; windows are pinned
by passing an explicit run instant. The roadmap half reads a
fixture checkout, so no test touches the network.
"""
import io
import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import definitions, found, mcp, statuspacket, statusreport, statustool
from gameright.core.registry import Context, Registry
from gameright.core.contract import Reporter
from gameright.core.statuspacket import build_packet
from gameright.core.statusreport import build_report

T0 = "2026-01-10T00:00:00Z"  # the seeded watermark
NOW = datetime(2026, 1, 16, 12, 0, 0, tzinfo=timezone.utc)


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
- gadgets — Polishing the sprockets

## Stall check
Nothing stalled.
"""

BULLETS = """\
# Notable work

## widgets
- Shipped the thing
- Fixed the other thing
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
    bullets: bullets.md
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


def make_tree(files=None):
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    for rel, text in (files or {}).items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp, root


def seed_state(root, marks, roadmaps=None, version=2):
    state = {"version": version, "watermarks": marks}
    if roadmaps is not None:
        state["roadmaps"] = roadmaps
    path = root / "design" / "status-watermarks.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state), encoding="utf-8")


def read_state(root):
    path = root / "design" / "status-watermarks.json"
    return json.loads(path.read_text(encoding="utf-8"))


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
        mock.patch.object(statuspacket.ghseam, "_gh_on_path", lambda: True),
        mock.patch.object(statustool, "_pypi_read", _current_published),
    )


def run_packet(root, gh, **kwargs):
    kwargs.setdefault("now", NOW)
    gh_patch, path_patch, pypi_patch = patched(gh)
    with gh_patch, path_patch, pypi_patch:
        return build_packet(root, **kwargs)


def run_report(root, gh, **kwargs):
    kwargs.setdefault("now", NOW)
    kwargs.setdefault("requester", "hub")
    gh_patch, path_patch, pypi_patch = patched(gh)
    with gh_patch, path_patch, pypi_patch:
        return build_report(root, **kwargs)


def report_tree(config=CONFIG, checkpoint=CHECKPOINT, bullets=BULLETS):
    files = {
        "design/status.yaml": config,
        "checkout/design/roadmap.yaml": ROADMAP,
    }
    if checkpoint is not None:
        files["checkpoint.md"] = checkpoint
    if bullets is not None:
        files["bullets.md"] = bullets
    return make_tree(files)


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


NOW_ISO = "2026-01-16T12:00:00Z"

GOLDEN = """\
Time Remaining Until Deadline: 84:00:00
Time Since Last Report: 156:00:00
gameright 0.3.9 — the current published release; no lag.

Active Work:
1 - widgets - Wiring the status report
2 - gadgets - Polishing the sprockets
Active Work check: widgets is named in the block, but no live work stands on its board (acme/widgets: 0 open PRs, 0 live claims) — the block names work the board does not show.
Active Work check: gadgets is named in the block, but no watched repo carries that name — the check cannot stand behind it.
Active Work check: the block and the boards disagree — the lines above name where.
Next-step check: the checkpoint names no next steps in the shape the check reads (a line opening 'Next step ... :'), so there is nothing for the check to stand behind — either the steps stand in another shape, or none stand.
Claims check: no claims stand on any watched board — the ledger is empty, as read.
Gauges check: widgets's gauge is UNMEASURED — the repo carries no committed roadmap-badge.json on the surface its roadmap was read from, so there is no second figure to reconcile against; no badge figure is carried for it.
Read paths: the configured checkout for widgets — checkout — is not a git checkout, so how far behind it stands cannot be measured; a checkout read from it would stand on an unversioned copy.
Gauges check: no gauge that could be read disagrees; the unmeasured gauges and read paths above are named, not carried silently.

Completed Work:
-- widgets --
New Issue - 1
Issues Closed - 1
Remaining Issues - 3
PRs Merged - 1
Roadmap Progress - 10%
~Notable Work~
- Shipped the thing
- Fixed the other thing

By Door:
-- widgets --
Unaddressed - Open 3 - New 1 - Closed 1 - PRs Merged 1 - PRs Open 0

Progress:
widgets - 50% - 1 of 2 items complete.
"""


class RenderTests(unittest.TestCase):
    def seeded_report_tree(self, **kwargs):
        tmp, root = report_tree(**kwargs)
        self.addCleanup(tmp.cleanup)
        seed_state(
            root,
            {"hub": {"acme/widgets": T0}},
            roadmaps={
                "hub": {
                    "acme/widgets": {"done": 0, "total": 2, "percent": 40}
                }
            },
        )
        return root

    def test_golden_render(self):
        root = self.seeded_report_tree()
        found, text = run_report(root, clean_gh())
        self.assertEqual(found.status, "PASS")
        self.assertEqual(text, GOLDEN)
        self.assertEqual(found.fields["active"], 2)
        self.assertTrue(found.fields["packet"].endswith("status-packet.json"))
        # The fixture's block names gadgets, which the pool
        # does not watch, and widgets stands with no open PR
        # and no live claim: the cross-check (issue #493)
        # prints both in the golden's Active Work area, and
        # the run's fields carry the state.
        self.assertEqual(found.fields["active_check"], "mismatch")
        self.assertEqual(found.fields["active_problems"], 2)
        # The claims ledger (issue #508) prints in the same
        # area and carries its state in the same fields shape:
        # this fixture's boards carry no claims at all.
        self.assertEqual(found.fields["claims_check"], "clean")
        self.assertEqual(found.fields["claims_collisions"], 0)
        self.assertEqual(found.fields["claims_lapsed"], 0)
        # The gauges (issue #511) print in the same area and
        # carry their state in the same fields shape: this
        # fixture's checkout carries no badge (unmeasured)
        # and is no git checkout (named unversioned).
        self.assertEqual(found.fields["gauges_check"], "flagged")
        self.assertEqual(found.fields["gauges_diverged"], 0)
        self.assertEqual(found.fields["gauges_unmeasured"], 1)

    def test_no_bullets_file_renders_no_notable_work(self):
        root = self.seeded_report_tree(bullets=None)
        found, text = run_report(root, clean_gh())
        self.assertEqual(found.status, "PASS")
        self.assertNotIn("~Notable Work~", text)

    def test_handler_dispatch(self):
        # The handler runs at the real instant (no pinned now),
        # so its config declares a deadline safely in the future;
        # the pinned-shape assertions live in test_golden_render.
        config = CONFIG.replace(
            "2026-01-20T00:00:00Z", "2027-01-01T00:00:00Z"
        )
        root = self.seeded_report_tree(config=config)
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "report")
        args = SimpleNamespace(
            root=str(root), requester="hub", repo=None, mode="", read=""
        )
        stream = io.StringIO()
        out = Reporter(stream)
        ctx = Context(command, args, out, registry)
        gh_patch, path_patch, pypi_patch = patched(clean_gh())
        with gh_patch, path_patch, pypi_patch:
            status, fields = statusreport.report(ctx)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["active"], 2)
        self.assertTrue(
            out.buffered[0].startswith("Time Remaining Until Deadline: ")
        )
        self.assertIn("Roadmap Progress - 10%", out.buffered)
        self.assertIn(
            "1 - widgets - Wiring the status report", out.buffered
        )

    def test_mcp_classification_is_a_write(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "report")
        self.assertTrue(mcp.command_writes(command, {}))


class RefusalTests(unittest.TestCase):
    def test_no_checkpoint_configured_writes_nothing(self):
        config = CONFIG.replace("    checkpoint: checkpoint.md\n", "")
        tmp, root = report_tree(config=config)
        self.addCleanup(tmp.cleanup)
        found, text = run_report(root, clean_gh())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "no-checkpoint")
        self.assertIsNone(text)
        self.assertFalse((root / "status-packet.json").exists())

    def test_checkpoint_file_missing(self):
        tmp, root = report_tree(checkpoint=None)
        self.addCleanup(tmp.cleanup)
        found, _text = run_report(root, clean_gh())
        self.assertEqual(found.fields["error"], "checkpoint-missing")
        self.assertFalse((root / "status-packet.json").exists())

    def test_block_absent_refuses_before_generation(self):
        tmp, root = report_tree(checkpoint="# Checkpoint\n\nProse only.\n")
        self.addCleanup(tmp.cleanup)
        found, _text = run_report(root, clean_gh())
        self.assertEqual(found.fields["error"], "bad-checkpoint")
        self.assertIn("no Active Work block", found.lines[0])
        self.assertFalse((root / "status-packet.json").exists())

    def test_malformed_entry_line_refuses(self):
        bad = CHECKPOINT.replace(
            "- widgets - Wiring the status report",
            "widgets are being wired",
        )
        tmp, root = report_tree(checkpoint=bad)
        self.addCleanup(tmp.cleanup)
        found, _text = run_report(root, clean_gh())
        self.assertEqual(found.fields["error"], "bad-checkpoint")
        self.assertIn("not an entry", found.lines[0])

    def test_empty_block_refuses(self):
        empty = (
            "# Checkpoint\n\n"
            "## Active Work (machine-lifted — gameright status report)\n\n"
            "## Stall check\n"
        )
        tmp, root = report_tree(checkpoint=empty)
        self.addCleanup(tmp.cleanup)
        found, _text = run_report(root, clean_gh())
        self.assertEqual(found.fields["error"], "bad-checkpoint")
        self.assertIn("names no entries", found.lines[0])

    def test_unknown_bullets_section_refuses(self):
        bullets = BULLETS.replace("## widgets", "## sprockets")
        tmp, root = report_tree(bullets=bullets)
        self.addCleanup(tmp.cleanup)
        found, _text = run_report(root, clean_gh())
        self.assertEqual(found.fields["error"], "bad-bullets")
        self.assertFalse((root / "status-packet.json").exists())

    def test_non_bullet_line_refuses(self):
        bullets = BULLETS.replace("- Shipped the thing", "Shipped the thing")
        tmp, root = report_tree(bullets=bullets)
        self.addCleanup(tmp.cleanup)
        found, _text = run_report(root, clean_gh())
        self.assertEqual(found.fields["error"], "bad-bullets")

    def test_first_run_refuses_the_second_clock_after_generation(self):
        tmp, root = report_tree()
        self.addCleanup(tmp.cleanup)
        found, text = run_report(root, clean_gh())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "unsourced-field")
        self.assertIn("baseline", found.lines[0])
        self.assertIsNone(text)
        # The packet itself was generated and stands.
        self.assertTrue((root / "status-packet.json").is_file())

    def test_unrecorded_prior_figure_refuses_once_then_heals(self):
        tmp, root = report_tree()
        self.addCleanup(tmp.cleanup)
        seed_state(root, {"hub": {"acme/widgets": T0}}, version=1)
        found, _text = run_report(root, clean_gh())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "unsourced-field")
        self.assertIn("Roadmap Progress", found.lines[0])
        # The refused run recorded the figure; the next report
        # carries the delta (0: the fixture roadmap did not move).
        found, text = run_report(root, clean_gh())
        self.assertEqual(found.status, "PASS")
        self.assertIn("Roadmap Progress - 0%", text)

    def test_no_deadline_refuses_the_first_line(self):
        config = CONFIG.replace(
            "    deadlines:\n      game release: 2026-01-20T00:00:00Z\n", ""
        )
        tmp, root = report_tree(config=config)
        self.addCleanup(tmp.cleanup)
        seed_state(
            root,
            {"hub": {"acme/widgets": T0}},
            roadmaps={
                "hub": {
                    "acme/widgets": {"done": 0, "total": 2, "percent": 40}
                }
            },
        )
        found, _text = run_report(root, clean_gh())
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "unsourced-field")
        self.assertIn("first line", found.lines[0])


class DocsWiringExampleTests(unittest.TestCase):
    def test_docs_report_wiring_block_parses(self):
        docs = (
            Path(__file__).resolve().parents[3] / "docs" / "status" / "report.md"
        ).read_text(encoding="utf-8")
        blocks = [
            part.split("```", 1)[0]
            for part in docs.split("```yaml")[1:]
        ]
        wiring = [b for b in blocks if "deadlines:" in b]
        self.assertEqual(len(wiring), 1)
        tmp, root = make_tree({"design/status.yaml": wiring[0]})
        self.addCleanup(tmp.cleanup)
        config, problems = statuspacket.load_config(root)
        self.assertEqual(problems, [])
        hub = config.requesters["hub"]
        self.assertEqual(
            hub.deadlines, {"game release": "2027-01-01 00:00 America/Chicago"}
        )
        self.assertTrue(hub.checkpoint.endswith("driver-checkpoint.md"))
        self.assertTrue(hub.bullets.endswith("status-bullets.md"))


def _counts(new=0, closed=0, open_=0, merged=0, open_prs=0):
    return {
        "new_issues": new, "closed_issues": closed,
        "open_issues": open_, "merged_prs": merged,
        "open_prs": open_prs,
    }


def _section(repo, doors=None):
    section = {
        "repo": repo, "read": "ok",
        "roadmap": {"percent": 50, "done": 1, "total": 2},
        "window": {},
        "issues": {"new_count": 4, "closed_count": 2,
                   "remaining_open": 9},
        "prs": {"merged_count": 3, "open_count": 1},
    }
    if doors is not None:
        section["doors"] = doors
    return section


class ByDoorRenderTests(unittest.TestCase):
    """The By Door section (issue #1331): the packet's door
    axis rendered in the template's fields — one line per
    door in the packet's order, then the unaddressed line;
    a section carrying no axis prints its Unaddressed line
    alone, from its own totals."""

    def render(self, sections):
        packet = {
            "clocks": {
                "deadline": {"state": "live", "remaining": "01:00:00"},
                "since_last_report": {
                    "state": "measured", "elapsed": "02:00:00",
                },
            },
            "repos": sections,
        }
        prior = {
            section["repo"]: {"percent": 40} for section in sections
        }
        lines, problem = statusreport._render(
            packet, [("widgets", "Wiring the status report")], {}, prior
        )
        self.assertEqual(problem, "")
        return lines

    def test_axis_renders_in_packet_order_then_unaddressed(self):
        axis = {
            "counts": {
                "status": _counts(new=1, open_=5, merged=2),
                "prove": _counts(closed=2, open_=1, open_prs=1),
            },
            "unaddressed": _counts(new=3, closed=0, open_=3,
                                   merged=1, open_prs=0),
        }
        lines = self.render([_section("acme/widgets", doors=axis)])
        start = lines.index("By Door:")
        self.assertEqual(
            lines[start:start + 5],
            [
                "By Door:",
                "-- widgets --",
                "status - Open 5 - New 1 - Closed 0 "
                "- PRs Merged 2 - PRs Open 0",
                "prove - Open 1 - New 0 - Closed 2 "
                "- PRs Merged 0 - PRs Open 1",
                "Unaddressed - Open 3 - New 3 - Closed 0 "
                "- PRs Merged 1 - PRs Open 0",
            ],
        )

    def test_no_axis_prints_unaddressed_alone_from_the_totals(self):
        lines = self.render([_section("acme/widgets")])
        start = lines.index("By Door:")
        self.assertEqual(
            lines[start:start + 3],
            [
                "By Door:",
                "-- widgets --",
                "Unaddressed - Open 9 - New 4 - Closed 2 "
                "- PRs Merged 3 - PRs Open 1",
            ],
        )


if __name__ == "__main__":
    unittest.main()
