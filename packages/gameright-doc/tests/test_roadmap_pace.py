from roadmapkit import *  # noqa: F401,F403
import json
import unittest
from gameright.core import cli, generate, mcp
from gameright.core.registry import Registry
from gameright.doc import definitions as doc_definitions
from gameright.doc import roadmap as roadmap_mod
from gameright.doc.roadmap import (
    badge_text,
    build_roadmap,
    milestone_state,
    parse_roadmap,
    readme_block,
    roadmap_doc,
    roadmap_problems,
    Item,
    _Refused,
)
# ---------------------------------------------------------------------------
# v3 (#134): deadlines and pace. The clock is pinned by passing
# `today` explicitly — pace_lines / roadmap_doc take it as an
# argument, and build_roadmap threads an opts["today"] seam — so
# no test depends on the wall clock.
# ---------------------------------------------------------------------------


from datetime import date  # noqa: E402
from roadmapkit import README, TreeCase, item


def pace_source(done_count, total=10, head="start: 2026-01-01\ndeadline: 2026-01-31\n"):
    items = []
    for n in range(total):
        status = "done" if n < done_count else "planned"
        items.append(
            f"  - id: piece-{n}\n    title: Piece {n}\n"
            f"    milestone: M1\n    manual: fixture — no GitHub board\n"
            f"    status: {status}\n"
        )
    return head + "milestones:\n  M1: Core\n\nitems:\n" + "".join(items)


class PaceTests(unittest.TestCase):
    def pace(self, done_count, today, **kw):
        rm = parse_roadmap(pace_source(done_count, **kw))
        return roadmap_mod.pace_lines(rm, today)

    def test_ahead_on_pace_behind(self):
        # Period 2026-01-01..31 (30 days); on day 15 the schedule
        # expects 5 of 10.
        ahead = "\n".join(self.pace(8, date(2026, 1, 16)))
        self.assertIn("ahead by ~3 piece(s)", ahead)
        self.assertIn("around 2026-01-20", ahead)
        self.assertIn("fussy estimation", ahead)
        on_pace = "\n".join(self.pace(5, date(2026, 1, 16)))
        self.assertIn("on pace", on_pace)
        self.assertIn("around 2026-01-31", on_pace)
        behind = "\n".join(self.pace(2, date(2026, 1, 16)))
        self.assertIn("behind by ~3 piece(s)", behind)

    def test_no_pace_yet_and_all_done(self):
        self.assertIn("No pace yet", "\n".join(self.pace(0, date(2026, 1, 16))))
        done = "\n".join(self.pace(10, date(2026, 1, 16)))
        self.assertIn("Every counted piece is done", done)

    def test_deadline_only_read_has_no_verdict(self):
        text = "\n".join(self.pace(
            6, date(2026, 1, 16), head="deadline: 2026-01-31\n"
        ))
        self.assertIn("15 day(s) left", text)
        self.assertIn("4 piece(s) still open", text)
        self.assertNotIn("ahead", text)
        self.assertNotIn("behind", text)

    def test_deadline_passed_is_named(self):
        text = "\n".join(self.pace(
            6, date(2026, 1, 16), head="deadline: 2026-01-10\n"
        ))
        self.assertIn("passed 6 day(s) ago", text)

    def test_start_only_read_has_rate_but_no_verdict(self):
        text = "\n".join(self.pace(
            5, date(2026, 1, 16), head="start: 2026-01-01\n"
        ))
        self.assertIn("No deadline is set", text)
        self.assertNotIn("ahead by", text)
        self.assertNotIn("behind by", text)

    def test_before_the_period_and_no_dates(self):
        text = "\n".join(self.pace(
            0, date(2026, 1, 16),
            head="start: 2026-02-01\ndeadline: 2026-02-28\n",
        ))
        self.assertIn("no pace can be read yet", text)
        rm = parse_roadmap(pace_source(3, head=""))
        self.assertEqual(roadmap_mod.pace_lines(rm, date(2026, 1, 16)), [])
        self.assertNotIn("## Pace", roadmap_doc(rm, today=date(2026, 1, 16)))

    def test_item_weight_defaults_to_one(self):
        self.assertEqual(roadmap_mod.item_weight(item("done")), 1.0)


class PaceSurfaceTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", pace_source(8))
        self.write("README.md", README)

    def test_doc_carries_the_pace_read_for_a_pinned_today(self):
        rm = parse_roadmap(pace_source(8))
        doc = roadmap_doc(rm, today=date(2026, 1, 16))
        self.assertIn("## Pace (estimate)", doc)
        self.assertIn("ahead by ~3 piece(s)", doc)

    def test_list_and_show_carry_the_pace_read(self):
        listed = self.roadmap("list", today=date(2026, 1, 16))
        self.assertEqual(listed.status, "PASS")
        text = "\n".join(listed.lines)
        self.assertIn("Pace (estimate)", text)
        self.assertIn("ahead by ~3 piece(s)", text)
        shown = self.roadmap("show", id="", today=date(2026, 1, 16))
        self.assertEqual(shown.status, "PASS")
        self.assertIn("mode: milestones", shown.lines)
        self.assertTrue(any("ahead by ~3" in ln for ln in shown.lines))

    def test_check_tolerates_an_older_pace_snapshot_only(self):
        self.roadmap("render")
        rm = parse_roadmap(pace_source(8))
        # A ROADMAP.md whose pace snapshot was rendered on another
        # day is still current: the section is dated, and exempt.
        stale_pace = roadmap_doc(rm, today=date(2026, 1, 16))
        (self.root / "ROADMAP.md").write_text(stale_pace, encoding="utf-8")
        self.assertEqual(self.roadmap("check").status, "PASS")
        # But a change outside the pace section is behind the
        # source — a regeneration note since #733, not a failure.
        tampered = stale_pace.replace("Piece 0", "Tampered 0")
        (self.root / "ROADMAP.md").write_text(tampered, encoding="utf-8")
        found = self.roadmap("check")
        self.assertEqual(found.status, "PASS")
        self.assertTrue(
            any(
                "ROADMAP.md is behind the source" in ln
                for ln in found.lines
            )
        )

    def test_adding_dates_to_a_rendered_roadmap_is_a_regeneration_note(self):
        self.write("design/roadmap.yaml", pace_source(8, head=""))
        self.roadmap("render")
        self.assertEqual(self.roadmap("check").status, "PASS")
        self.write("design/roadmap.yaml", pace_source(8))
        found = self.roadmap("check")
        self.assertEqual(found.status, "PASS")
        self.assertTrue(
            any(
                "ROADMAP.md is behind the source" in ln
                for ln in found.lines
            )
        )


# ---------------------------------------------------------------------------
# v3 (#134, scope addition): the MCP surface must expose doc
# roadmap's full action set with its read/write split, so the MCP
# path a worker uses to create and adjust a roadmap cannot
# silently narrow.
# ---------------------------------------------------------------------------


class McpSurfaceTests(unittest.TestCase):
    def _server(self):
        registry = Registry()
        doc_definitions.register(registry)
        return registry, mcp.Server(registry)

    def test_tools_list_exposes_every_action(self):
        _registry, server = self._server()
        reply = json.loads(
            server.handle(
                json.dumps(
                    {"jsonrpc": "2.0", "id": 1, "method": "tools/list",
                     "params": {}}
                )
            )
        )
        tools = {t["name"]: t for t in reply["result"]["tools"]}
        # The roots×actions surface (#524): the doc root's op enum
        # names the command; the command's own action set lives in
        # its per-op schema, served by orient / the generator's
        # op-schema map.
        root = tools["gameright_doc"]
        self.assertIn(
            "roadmap", root["inputSchema"]["properties"]["op"]["enum"]
        )
        schema = generate.mcp_op_schemas(_registry)["gameright_doc"]["roadmap"]
        enum = schema["properties"]["action"]["enum"]
        self.assertEqual(set(enum), set(roadmap_mod.ACTIONS))

    def test_read_write_split_per_action(self):
        registry, _server = self._server()
        command = registry.get("doc", "roadmap")
        writes = {"init", "pillar", "milestone", "add", "set", "render", "sync", "milestones"}
        for action in roadmap_mod.ACTIONS:
            self.assertEqual(
                mcp.command_writes(command, {"action": action}),
                action in writes,
                action,
            )
        # sync's --dry-run is the one sync shape that only reads;
        # the milestones adoption's --dry-run is the same shape.
        self.assertFalse(
            mcp.command_writes(
                command, {"action": "sync", "dry_run": True}
            )
        )
        self.assertFalse(
            mcp.command_writes(
                command, {"action": "milestones", "dry_run": True}
            )
        )

    def test_read_only_server_refuses_a_write_action_in_plain_words(self):
        _registry, server = self._server()
        reply = json.loads(
            server.handle(
                json.dumps(
                    {
                        "jsonrpc": "2.0",
                        "id": 1,
                        "method": "tools/call",
                        "params": {
                            "name": "gameright_doc",
                            "arguments": {"op": "roadmap", "action": "init"},
                        },
                    }
                )
            )
        )
        text = reply["result"]["content"][0]["text"]
        self.assertIn("read-only", text)
