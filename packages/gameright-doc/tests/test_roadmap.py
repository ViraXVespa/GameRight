"""Roadmap tests: the subset parser, derived milestone state, in-place
edits, render, and check.

The refusal cases assert the source file is byte-for-byte unchanged
afterwards — a roadmap tool that writes on a refused edit corrupts
the single source of truth it exists to protect.
"""
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core import cli, mcp
from gameright.core.registry import Registry
from gameright.doc import definitions as doc_definitions
from gameright.doc.roadmap import (
    badge_text,
    build_roadmap,
    milestone_state,
    parse_roadmap,
    roadmap_doc,
    Item,
    _Refused,
)

SOURCE = """\
# A comment that must survive edits.
milestones:
  M1: "Core: the foundation"
  M2: Toolsets

items:
  - id: first-piece
    title: First piece
    milestone: M1
    status: done
    want: >-
      A long want that folds
      across two lines.
  - id: second-piece
    title: 'Second piece'
    milestone: M2
    needs: gpu
"""

README = "# Demo\n\n<!-- roadmap:begin -->\n<!-- roadmap:end -->\n"


def item(status):
    return Item(fields={"status": status} if status else {})


class ParserTests(unittest.TestCase):
    def test_full_sample(self):
        rm = parse_roadmap(SOURCE)
        self.assertEqual([m.id for m in rm.milestones], ["M1", "M2"])
        self.assertEqual(rm.milestones[0].title, "Core: the foundation")
        self.assertEqual(rm.milestones[1].title, "Toolsets")
        self.assertEqual([it.id for it in rm.items], ["first-piece", "second-piece"])
        first, second = rm.items
        self.assertEqual(first.status, "done")
        self.assertEqual(first.want, "A long want that folds across two lines.")
        self.assertEqual(second.title, "Second piece")
        self.assertEqual(second.status, "planned")  # absent means planned
        self.assertEqual(second.needs, "gpu")

    def test_empty_sections(self):
        rm = parse_roadmap("milestones:\n\nitems:\n")
        self.assertEqual(rm.milestones, [])
        self.assertEqual(rm.items, [])

    def assertRefused(self, text, needle):
        with self.assertRaises(_Refused) as caught:
            parse_roadmap(text)
        self.assertIn(needle, str(caught.exception))

    def test_refuses_tabs(self):
        self.assertRefused("milestones:\n\tM1: X\n", "line 2")

    def test_refuses_literal_block(self):
        self.assertRefused(
            "items:\n  - id: a\n    title: A\n    milestone: M1\n    want: |\n      x\n",
            "literal blocks",
        )

    def test_refuses_unknown_top_level_key(self):
        self.assertRefused("bogus:\n", "line 1")

    def test_refuses_unknown_item_field(self):
        self.assertRefused(
            "items:\n  - id: a\n    bogus: x\n", "one of"
        )

    def test_refuses_bad_indent(self):
        self.assertRefused("milestones:\n   M1: X\n", "line 2")

    def test_refuses_inline_section_value(self):
        self.assertRefused("milestones: {M1: X}\n", "inline value")

    def test_refuses_milestone_list(self):
        self.assertRefused("milestones:\n  - M1\n", "not a list")

    def test_refuses_repeated_field(self):
        self.assertRefused(
            "items:\n  - id: a\n    id: b\n", "repeats"
        )

    def test_refuses_content_before_section(self):
        self.assertRefused("  M1: X\n", "line 1")


class StateTests(unittest.TestCase):
    def test_derived_states(self):
        # planned = no items yet; audited = items exist, none started
        # (the v2 step between planned and in-progress, #118).
        self.assertEqual(milestone_state([]), "planned")
        self.assertEqual(milestone_state([item("planned")]), "audited")
        self.assertEqual(milestone_state([item(None)]), "audited")
        self.assertEqual(milestone_state([item("in-progress")]), "in-progress")
        self.assertEqual(
            milestone_state([item("done"), item("planned")]), "in-progress"
        )
        self.assertEqual(milestone_state([item("done"), item("done")]), "done")
        # pending-verification is built but unconfirmed: never done.
        self.assertEqual(
            milestone_state([item("done"), item("pending-verification")]),
            "in-progress",
        )
        self.assertEqual(
            milestone_state([item("pending-verification")]), "in-progress"
        )


class TreeCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, rel: str, text: str) -> Path:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))
        return path

    def roadmap(self, action, **opts):
        return build_roadmap(self.root, action, opts)

    def source_text(self) -> str:
        return (self.root / "design/roadmap.yaml").read_text(encoding="utf-8")


class MissingAndInitTests(TreeCase):
    def test_missing_roadmap_is_info(self):
        found = self.roadmap("list")
        self.assertEqual(found.status, "INFO")
        self.assertIn("roadmap init", found.lines[1])

    def test_init_writes_scaffold_then_refuses(self):
        found = self.roadmap("init")
        self.assertEqual(found.status, "PASS")
        text = self.source_text()
        self.assertIn("milestones:", text)
        self.assertIn("DERIVED", text)
        again = self.roadmap("init")
        self.assertEqual(again.status, "FAIL")
        self.assertEqual(self.source_text(), text)


class EditTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", SOURCE)

    def test_milestone_add_appends_and_refuses_dup(self):
        found = self.roadmap("milestone", id="M3", title="Later: the rest")
        self.assertEqual(found.status, "PASS")
        self.assertIn('  M3: "Later: the rest"', self.source_text())
        dup = self.roadmap("milestone", id="M3", title="Again")
        self.assertEqual(dup.status, "FAIL")

    def test_add_appends_canonical_block(self):
        found = self.roadmap(
            "add", id="third-piece", title="Third piece", milestone="M2",
            want="A want long enough to fold over the wrap width and onto a second line for sure.",
        )
        self.assertEqual(found.status, "PASS")
        text = self.source_text()
        self.assertIn("  - id: third-piece\n    title: Third piece\n"
                      "    milestone: M2\n    status: planned\n    want: >-\n", text)
        rm = parse_roadmap(text)
        self.assertEqual(rm.items[-1].id, "third-piece")
        self.assertTrue(rm.items[-1].want.startswith("A want long enough"))

    def test_add_refusals_leave_file_unchanged(self):
        before = self.source_text()
        for opts in (
            {"id": "first-piece", "title": "Dup", "milestone": "M1"},
            {"id": "new-piece", "title": "New", "milestone": "M9"},
            {"id": "Not Kebab", "title": "New", "milestone": "M1"},
            {"id": "new-piece", "title": "", "milestone": "M1"},
        ):
            self.assertEqual(self.roadmap("add", **opts).status, "FAIL", opts)
        self.assertEqual(self.source_text(), before)

    def test_set_rewrites_only_the_target_field(self):
        found = self.roadmap("set", id="second-piece", status="in-progress")
        self.assertEqual(found.status, "PASS")
        before_lines = SOURCE.split("\n")
        after_lines = self.source_text().split("\n")
        # The status line was inserted into second-piece's block; every
        # line of first-piece's block is untouched, comment included.
        self.assertIn("# A comment that must survive edits.", after_lines)
        head = after_lines[: after_lines.index("  - id: second-piece")]
        self.assertEqual(head, before_lines[: before_lines.index("  - id: second-piece")])
        rm = parse_roadmap(self.source_text())
        self.assertEqual(rm.item_by_id("second-piece").status, "in-progress")

    def test_set_existing_field_and_clear_needs(self):
        self.assertEqual(
            self.roadmap("set", id="first-piece", status="pending-verification").status,
            "PASS",
        )
        self.assertIn("    status: pending-verification\n", self.source_text())
        self.assertNotIn("    status: done\n", self.source_text())
        self.assertEqual(
            self.roadmap("set", id="second-piece", needs="").status, "PASS"
        )
        self.assertNotIn("needs: gpu", self.source_text())

    def test_set_refusals_leave_file_unchanged(self):
        before = self.source_text()
        for opts in (
            {"id": "nope", "status": "done"},
            {"id": "first-piece", "status": "bogus"},
            {"id": "first-piece", "milestone": "M9"},
            {"id": "first-piece"},
        ):
            self.assertEqual(self.roadmap("set", **opts).status, "FAIL", opts)
        self.assertEqual(self.source_text(), before)

    def test_set_preserves_crlf(self):
        path = self.write("design/roadmap.yaml", SOURCE.replace("\n", "\r\n"))
        self.assertEqual(
            self.roadmap("set", id="first-piece", status="planned").status, "PASS"
        )
        raw = path.read_bytes()
        self.assertIn(b"\r\n", raw)
        self.assertNotIn(b"\n", raw.replace(b"\r\n", b""))

    def test_list_and_show(self):
        found = self.roadmap("list")
        self.assertEqual(found.status, "PASS")
        self.assertIn("M1 — Core: the foundation: 1 of 1 done (Done)", found.lines)
        self.assertTrue(any("second-piece" in ln for ln in found.lines))
        shown = self.roadmap("show", id="first-piece")
        self.assertEqual(shown.status, "PASS")
        self.assertIn("status: done", shown.lines)
        self.assertIn(
            "want: A long want that folds across two lines.", shown.lines
        )
        shown_m = self.roadmap("show", id="M2")
        self.assertEqual(shown_m.status, "PASS")
        self.assertEqual(self.roadmap("show", id="nope").status, "FAIL")


class RenderCheckTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", SOURCE)

    def test_render_without_markers_refuses_and_writes_nothing(self):
        self.write("README.md", "# Demo\n\nno markers here\n")
        found = self.roadmap("render")
        self.assertEqual(found.status, "FAIL")
        self.assertFalse((self.root / "ROADMAP.md").exists())
        self.assertEqual(
            (self.root / "README.md").read_text(encoding="utf-8"),
            "# Demo\n\nno markers here\n",
        )

    def test_render_then_check_passes(self):
        self.write("README.md", README)
        found = self.roadmap("render")
        self.assertEqual(found.status, "PASS")
        readme = (self.root / "README.md").read_text(encoding="utf-8")
        self.assertIn("**1 of 2 pieces done (50%).**", readme)
        self.assertIn("- M1 — Core: the foundation: 1 of 1 done (Done)", readme)
        doc = (self.root / "ROADMAP.md").read_text(encoding="utf-8")
        self.assertIn("## What remains (1)", doc)
        self.assertIn("## Completed (1)", doc)
        self.assertEqual(self.roadmap("check").status, "PASS")
        again = self.roadmap("render")
        self.assertEqual(again.status, "PASS")
        self.assertEqual(again.fields["changed"], 0)

    def test_check_names_stale_outputs(self):
        self.write("README.md", README)
        self.roadmap("render")
        doc_path = self.root / "ROADMAP.md"
        doc_path.write_text(
            doc_path.read_text(encoding="utf-8") + "hand edit\n", encoding="utf-8"
        )
        found = self.roadmap("check")
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("ROADMAP.md is stale" in ln for ln in found.lines))
        self.roadmap("render")
        readme_path = self.root / "README.md"
        readme_path.write_text(
            readme_path.read_text(encoding="utf-8").replace("50%", "99%"),
            encoding="utf-8",
        )
        found = self.roadmap("check")
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("README.md roadmap block is stale" in ln for ln in found.lines))

    def test_check_unrendered_tree_passes_with_note(self):
        found = self.roadmap("check")
        self.assertEqual(found.status, "PASS")
        self.assertTrue(any("not rendered yet" in ln for ln in found.lines))

    def test_check_reports_source_problems(self):
        self.write(
            "design/roadmap.yaml",
            SOURCE + "\n  - id: first-piece\n    title: Dup\n    milestone: M9\n"
            "    status: bogus\n",
        )
        found = self.roadmap("check")
        self.assertEqual(found.status, "FAIL")
        joined = "\n".join(found.lines)
        self.assertIn("declared twice", joined)
        self.assertIn("M9", joined)
        self.assertIn("bogus", joined)

    def test_malformed_source_is_plain_refusal(self):
        self.write("design/roadmap.yaml", "milestones:\n\tM1: X\n")
        found = self.roadmap("list")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("line 2", found.lines[0])


class CliDispatchTests(TreeCase):
    def run_cli(self, argv):
        stream = io.StringIO()
        code = cli.main(argv, stream=stream, log_root=self.root / "_logs")
        return code, stream.getvalue()

    def test_roadmap_via_cli(self):
        base = ["doc", "roadmap"]
        code, out = self.run_cli(base + ["init", "--root", str(self.root)])
        self.assertEqual(code, 0)
        self.assertIn("RESULT PASS", out)
        code, out = self.run_cli(
            base + ["milestone", "--root", str(self.root),
                    "--id", "M1", "--title", "Core"]
        )
        self.assertEqual(code, 0)
        code, out = self.run_cli(
            base + ["add", "--root", str(self.root), "--id", "first",
                    "--title", "First", "--milestone", "M1"]
        )
        self.assertEqual(code, 0)
        code, out = self.run_cli(
            base + ["set", "--root", str(self.root), "--id", "first",
                    "--status", "done"]
        )
        self.assertEqual(code, 0)
        code, out = self.run_cli(base + ["list", "--root", str(self.root)])
        self.assertEqual(code, 0)
        self.assertIn("1 of 1 done (Done)", out)

    def test_v2_pillar_and_holding_pen_via_cli(self):
        base = ["doc", "roadmap"]
        self.run_cli(base + ["init", "--root", str(self.root)])
        code, out = self.run_cli(
            base + ["pillar", "--root", str(self.root),
                    "--id", "P1", "--title", "Foundations"]
        )
        self.assertEqual(code, 0, out)
        code, out = self.run_cli(
            base + ["milestone", "--root", str(self.root), "--id", "M1",
                    "--title", "Core", "--pillar", "P1"]
        )
        self.assertEqual(code, 0, out)
        # --subgroup is the CLI spelling of the item's `group:` field.
        code, out = self.run_cli(
            base + ["add", "--root", str(self.root), "--id", "pen-piece",
                    "--title", "Pen piece", "--subgroup", "triage"]
        )
        self.assertEqual(code, 0, out)
        self.assertIn("holding pen", out)
        code, out = self.run_cli(
            base + ["set", "--root", str(self.root), "--id", "pen-piece",
                    "--milestone", "M1"]
        )
        self.assertEqual(code, 0, out)
        rm = parse_roadmap(self.source_text())
        self.assertEqual(rm.milestones[0].pillar, "P1")
        self.assertEqual(rm.item_by_id("pen-piece").milestone, "M1")
        self.assertEqual(rm.item_by_id("pen-piece").group, "triage")


# ---------------------------------------------------------------------------
# v2 (#118): pillars, holding pen, conditional subgroups, audited, badge
# ---------------------------------------------------------------------------

V2_SOURCE = """\
# A v2 comment that must survive edits.
pillars:
  P1: Foundations
  P2: "Later: the rest"

milestones:
  M1:
    title: "Core: the foundation"
    pillar: P1
  M2: Toolsets
  M3:
    title: Later work
    pillar: P2

items:
  - id: done-piece
    title: Done piece
    milestone: M1
    status: done
  - id: audited-piece
    title: Audited piece
    milestone: M2
  - id: cpu-piece
    title: CPU piece
    milestone: M3
    status: in-progress
    needs: none
  - id: gpu-piece
    title: GPU piece
    milestone: M3
    needs: gpu
  - id: pen-piece
    title: Pen piece
  - id: pen-wip
    title: Pen wip
    needs: gpu
"""


class V2ParserTests(unittest.TestCase):
    def test_pillars_nested_milestones_group_and_pen_parse(self):
        rm = parse_roadmap(V2_SOURCE)
        self.assertEqual([p.id for p in rm.pillars], ["P1", "P2"])
        self.assertEqual(rm.pillars[1].title, "Later: the rest")
        m1, m2, m3 = rm.milestones
        self.assertEqual((m1.title, m1.pillar), ("Core: the foundation", "P1"))
        self.assertEqual((m2.title, m2.pillar), ("Toolsets", ""))
        self.assertEqual((m3.title, m3.pillar), ("Later work", "P2"))
        self.assertEqual(
            [it.id for it in rm.pen_items()], ["pen-piece", "pen-wip"]
        )
        self.assertEqual(rm.item_by_id("gpu-piece").needs, "gpu")

    def test_group_field_parses(self):
        rm = parse_roadmap(
            "milestones:\n  M1: X\n\nitems:\n  - id: a\n    title: A\n"
            "    milestone: M1\n    group: rendering\n"
        )
        self.assertEqual(rm.items[0].group, "rendering")

    def test_folded_nested_title(self):
        rm = parse_roadmap(
            "milestones:\n  M1:\n    title: >-\n      A folded\n      nested title\n"
        )
        self.assertEqual(rm.milestones[0].title, "A folded nested title")

    def assertRefused(self, text, needle):
        with self.assertRaises(_Refused) as caught:
            parse_roadmap(text)
        self.assertIn(needle, str(caught.exception))

    def test_refuses_unknown_milestone_field(self):
        self.assertRefused(
            "milestones:\n  M1:\n    title: X\n    bogus: y\n", "one of"
        )

    def test_refuses_repeated_milestone_field(self):
        self.assertRefused(
            "milestones:\n  M1:\n    title: X\n    title: Y\n", "repeats"
        )

    def test_refuses_unknown_section(self):
        self.assertRefused("bogus:\n", "line 1")


class V2ValidationTests(TreeCase):
    def test_unknown_pillar_and_duplicate_pillar_are_problems(self):
        self.write(
            "design/roadmap.yaml",
            "pillars:\n  P1: One\n  P1: Again\n\nmilestones:\n  M1:\n"
            "    title: X\n    pillar: P9\n",
        )
        found = self.roadmap("check")
        self.assertEqual(found.status, "FAIL")
        joined = "\n".join(found.lines)
        self.assertIn("pillar P1 is declared twice", joined)
        self.assertIn("pillar P9 is not declared", joined)

    def test_pen_item_is_not_a_problem(self):
        self.write("design/roadmap.yaml", V2_SOURCE)
        found = self.roadmap("check")
        self.assertEqual(found.status, "PASS")
        self.assertIn("2 in the holding pen", found.lines[0])


class V2StateTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", V2_SOURCE)

    def test_audited_and_skip_audit_states(self):
        found = self.roadmap("list")
        self.assertIn("M2 — Toolsets: 0 of 1 done (Audited)", found.lines)
        self.assertIn("M1 — Core: the foundation: 1 of 1 done (Done)", [
            ln.strip() for ln in found.lines
        ] or found.lines)
        # Skip-audit: an item starting moves its milestone straight
        # from audited to in-progress.
        self.assertEqual(
            self.roadmap("set", id="audited-piece", status="in-progress").status,
            "PASS",
        )
        found = self.roadmap("list")
        self.assertIn("M2 — Toolsets: 0 of 1 done (In Progress)", found.lines)


class V2RenderTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", V2_SOURCE)
        self.write("README.md", README)

    def test_render_groups_pillars_pen_subgroups_and_badge(self):
        found = self.roadmap("render")
        self.assertEqual(found.status, "PASS")
        readme = (self.root / "README.md").read_text(encoding="utf-8")
        self.assertIn(
            "**1 of 4 pieces done (25%), and 2 in the holding pen.**", readme
        )
        self.assertIn("- P1 — Foundations", readme)
        self.assertIn(
            "  - M1 — Core: the foundation: 1 of 1 done (Done)", readme
        )
        self.assertIn("- M2 — Toolsets: 0 of 1 done (Audited)", readme)
        self.assertIn("- P2 — Later: the rest", readme)
        self.assertIn("- Holding pen — 2 not yet assigned to a milestone", readme)
        doc = (self.root / "ROADMAP.md").read_text(encoding="utf-8")
        self.assertIn("| Pillar | Milestone | Brings | State | Progress |", doc)
        self.assertIn("| P1 | M1 | Core: the foundation | Done |", doc)
        self.assertIn("### P2 — Later: the rest", doc)
        self.assertIn("#### M3 (2)", doc)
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

    def test_check_names_stale_badge(self):
        self.roadmap("render")
        badge_path = self.root / "roadmap-badge.json"
        badge_path.write_text(
            badge_path.read_text(encoding="utf-8").replace("25%", "99%"),
            encoding="utf-8",
        )
        found = self.roadmap("check")
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any("roadmap-badge.json is stale" in ln for ln in found.lines)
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


class V2SurfacesAgreeTests(TreeCase):
    """One fixture; the README block, ROADMAP.md, list, and the MCP
    tool output must report the same states and counts — they all
    render through the one model in gameright.doc.roadmap."""

    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", V2_SOURCE)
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
                            "name": "gameright_doc_roadmap",
                            "arguments": {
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
            self.assertIn("M2", text)
        for text in (list_text, mcp_text):
            # The list header counts in its own phrasing — same numbers.
            self.assertIn("4 items, 1 done", text)
            self.assertIn("Audited", text)
            self.assertIn("M2 — Toolsets: 0 of 1 done (Audited)", text)
            self.assertIn("Holding pen", text)
        badge = json.loads(
            (self.root / "roadmap-badge.json").read_text(encoding="utf-8")
        )
        self.assertEqual(badge["message"], "1 of 4 done · 25%")


class V2EditTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", SOURCE)

    def test_pillar_add_appends_section_before_milestones(self):
        found = self.roadmap("pillar", id="P1", title="Foundations")
        self.assertEqual(found.status, "PASS")
        text = self.source_text()
        self.assertLess(text.index("pillars:"), text.index("milestones:"))
        self.assertIn("  P1: Foundations", text)
        self.assertIn("# A comment that must survive edits.", text)
        dup = self.roadmap("pillar", id="P1", title="Again")
        self.assertEqual(dup.status, "FAIL")
        self.assertEqual(self.source_text(), text)

    def test_milestone_with_pillar_writes_nested_block(self):
        self.roadmap("pillar", id="P1", title="Foundations")
        found = self.roadmap("milestone", id="M3", title="Later", pillar="P1")
        self.assertEqual(found.status, "PASS")
        self.assertIn("  M3:\n    title: Later\n    pillar: P1", self.source_text())
        rm = parse_roadmap(self.source_text())
        self.assertEqual(rm.milestone_by_id("M3").pillar, "P1")

    def test_set_pillar_on_existing_milestone_and_clear(self):
        self.roadmap("pillar", id="P1", title="Foundations")
        found = self.roadmap("milestone", id="M2", pillar="P1")
        self.assertEqual(found.status, "PASS")
        text = self.source_text()
        # The scalar milestone converted to the nested shape, its
        # title carried over, the comment above untouched.
        self.assertIn("  M2:\n    title: Toolsets\n    pillar: P1", text)
        self.assertIn("# A comment that must survive edits.", text)
        cleared = self.roadmap("milestone", id="M2", pillar="")
        self.assertEqual(cleared.status, "PASS")
        rm = parse_roadmap(self.source_text())
        self.assertEqual(rm.milestone_by_id("M2").pillar, "")
        self.assertEqual(rm.milestone_by_id("M2").title, "Toolsets")

    def test_milestone_pillar_refusals_leave_file_unchanged(self):
        before = self.source_text()
        self.assertEqual(
            self.roadmap("milestone", id="M3", title="X", pillar="P9").status,
            "FAIL",
        )
        self.assertEqual(
            self.roadmap("milestone", id="M2", pillar="P9").status, "FAIL"
        )
        self.assertEqual(self.source_text(), before)

    def test_add_to_holding_pen_assign_and_back(self):
        found = self.roadmap("add", id="pen-piece", title="Pen piece")
        self.assertEqual(found.status, "PASS")
        self.assertIn("holding pen", found.lines[0])
        text = self.source_text()
        self.assertIn("  - id: pen-piece\n    title: Pen piece\n    status: planned", text)
        rm = parse_roadmap(text)
        self.assertEqual(rm.item_by_id("pen-piece").milestone, "")
        assigned = self.roadmap("set", id="pen-piece", milestone="M1")
        self.assertEqual(assigned.status, "PASS")
        rm = parse_roadmap(self.source_text())
        self.assertEqual(rm.item_by_id("pen-piece").milestone, "M1")
        back = self.roadmap("set", id="pen-piece", milestone="")
        self.assertEqual(back.status, "PASS")
        rm = parse_roadmap(self.source_text())
        self.assertEqual(rm.item_by_id("pen-piece").milestone, "")

    def test_add_and_set_group(self):
        found = self.roadmap(
            "add", id="grouped", title="Grouped", milestone="M1", group="rendering"
        )
        self.assertEqual(found.status, "PASS")
        self.assertIn("    group: rendering", self.source_text())
        self.assertEqual(
            self.roadmap("set", id="grouped", group="").status, "PASS"
        )
        self.assertNotIn("group: rendering", self.source_text())


if __name__ == "__main__":
    unittest.main()
