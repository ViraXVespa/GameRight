from roadmapkit import *  # noqa: F401,F403
import json
from gameright.core import cli, generate, mcp
from gameright.core.registry import Registry
from gameright.doc import definitions as doc_definitions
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
from test_roadmap_v3_parser import PILLAR_SOURCE
from roadmapkit import README, TreeCase


class V3RenderTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", PILLAR_SOURCE)
        self.write("README.md", README)

    def test_render_pillars_pen_subgroups_and_badge(self):
        found = self.roadmap("render")
        self.assertEqual(found.status, "PASS")
        readme = (self.root / "README.md").read_text(encoding="utf-8")
        self.assertIn(
            "**1 of 4 pieces done (25%), and 2 in the holding pen.**", readme
        )
        self.assertIn("- P1 — Foundations: 1 of 1 done (Done)", readme)
        self.assertIn("- P2 — Tooling: 0 of 1 done (Audited)", readme)
        self.assertIn(
            "- P3 — Later: the rest: 0 of 2 done (In Progress)", readme
        )
        self.assertIn("- Holding pen — 2 not yet assigned to a pillar", readme)
        doc = (self.root / "ROADMAP.md").read_text(encoding="utf-8")
        self.assertIn("| Pillar | Brings | State | Progress |", doc)
        self.assertIn("| P1 | Foundations | Done |", doc)
        self.assertIn("### P3 — Later: the rest (2)", doc)
        # Subgroups: no-hardware first, then the gpu group.
        self.assertLess(doc.index("**needs none**"), doc.index("**needs gpu**"))
        self.assertIn("## Holding pen (2)", doc)
        self.assertIn("4. **Pen piece**", doc)
        badge = json.loads(
            (self.root / "roadmap-badge.json").read_text(encoding="utf-8")
        )
        self.assertEqual(
            badge,
            {
                "schemaVersion": 1,
                "label": "roadmap",
                "message": "1 of 4 done · 25%",
                "color": "red",
            },
        )
        self.assertEqual(self.roadmap("check").status, "PASS")

    def test_badge_colours_by_completion(self):
        def badge_for(statuses):
            items = [
                Item(fields={"id": f"i{n}", "milestone": "M1", "status": s})
                for n, s in enumerate(statuses)
            ]
            rm = parse_roadmap("milestones:\n  M1: X\n")
            rm.items = items
            return json.loads(badge_text(rm))

        self.assertEqual(badge_for(["done"] * 5)["color"], "brightgreen")
        self.assertEqual(
            badge_for(["done"] * 4 + ["planned"])["color"], "yellowgreen"
        )
        self.assertEqual(
            badge_for(["done", "planned"])["color"], "orange"
        )
        self.assertEqual(badge_for(["planned"])["color"], "red")
        self.assertEqual(
            badge_for(["done"] * 4 + ["planned"])["message"], "4 of 5 done · 80%"
        )

    def test_check_names_stale_badge_as_a_regeneration_note(self):
        self.roadmap("render")
        badge_path = self.root / "roadmap-badge.json"
        badge_path.write_text(
            badge_path.read_text(encoding="utf-8").replace("25%", "99%"),
            encoding="utf-8",
        )
        found = self.roadmap("check")
        self.assertEqual(found.status, "PASS")
        self.assertTrue(
            any(
                "roadmap-badge.json is behind the source" in ln
                for ln in found.lines
            )
        )

    def test_single_key_milestone_renders_flat(self):
        self.write(
            "design/roadmap.yaml",
            "milestones:\n  M1: X\n\nitems:\n"
            "  - id: a\n    title: A\n    milestone: M1\n    needs: gpu\n"
            "  - id: b\n    title: B\n    milestone: M1\n    needs: gpu\n",
        )
        doc = roadmap_doc(parse_roadmap(self.source_text()))
        self.assertNotIn("**needs gpu**", doc)
        self.assertIn("### M1 (2)", doc)

    def test_group_field_wins_over_needs_as_subgroup_key(self):
        self.write(
            "design/roadmap.yaml",
            "milestones:\n  M1: X\n\nitems:\n"
            "  - id: a\n    title: A\n    milestone: M1\n    needs: gpu\n"
            "    group: rendering\n"
            "  - id: b\n    title: B\n    milestone: M1\n    needs: gpu\n",
        )
        doc = roadmap_doc(parse_roadmap(self.source_text()))
        self.assertIn("**rendering**", doc)
        self.assertIn("**needs gpu**", doc)


class V3SurfacesAgreeTests(TreeCase):
    """One fixture; the README block, ROADMAP.md, list, and the MCP
    tool output must report the same states and counts — they all
    render through the one model in gameright.doc.roadmap."""

    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", PILLAR_SOURCE)
        self.write("README.md", README)
        self.roadmap("render")

    def test_surfaces_agree(self):
        readme = (self.root / "README.md").read_text(encoding="utf-8")
        doc = (self.root / "ROADMAP.md").read_text(encoding="utf-8")
        listed = self.roadmap("list")
        list_text = "\n".join(listed.lines)
        registry = Registry()
        doc_definitions.register(registry)
        server = mcp.Server(registry)
        reply = json.loads(
            server.handle(
                json.dumps(
                    {
                        "jsonrpc": "2.0",
                        "id": 1,
                        "method": "tools/call",
                        "params": {
                            "name": "gameright_doc",
                            "arguments": {
                                "op": "roadmap",
                                "action": "list",
                                "root": str(self.root),
                            },
                        },
                    }
                )
            )
        )
        mcp_text = reply["result"]["content"][0]["text"]
        for text in (readme, doc):
            self.assertIn("1 of 4", text)
            self.assertIn("Audited", text)
            self.assertIn("P2", text)
        for text in (list_text, mcp_text):
            # The list header counts in its own phrasing — same numbers.
            self.assertIn("4 items, 1 done", text)
            self.assertIn("Audited", text)
            self.assertIn("P2 — Tooling: 0 of 1 done (Audited)", text)
            self.assertIn("Holding pen", text)
        badge = json.loads(
            (self.root / "roadmap-badge.json").read_text(encoding="utf-8")
        )
        self.assertEqual(badge["message"], "1 of 4 done · 25%")
