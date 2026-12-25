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

from gameright.core.doclayout import relocate_text, tree_path
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core import cli, generate, mcp
from gameright.core import found as found_mod
from gameright.core.registry import Registry
from gameright.doc import definitions as doc_definitions
from gameright.doc import roadmap as roadmap_mod
from gameright.doc.roadmap import board_read as board_read_mod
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

SOURCE = """\
# A comment that must survive edits.
milestones:
  M1: "Core: the foundation"
  M2: Toolsets

items:
  - id: first-piece
    title: First piece
    manual: fixture — no GitHub board
    milestone: M1
    status: done
    want: >-
      A long want that folds
      across two lines.
  - id: second-piece
    title: 'Second piece'
    manual: fixture — no GitHub board
    milestone: M2
    needs: gpu
"""

README = "# Demo\n\n<!-- roadmap:begin -->\n<!-- roadmap:end -->\n"


def item(status):
    return Item(fields={"status": status} if status else {})


class RefusedCase:
    """The parser classes' shared refusal assertion: a source is
    refused with a _Refused whose words name the needle."""

    def assertRefused(self, text, needle):
        with self.assertRaises(_Refused) as caught:
            parse_roadmap(text)
        self.assertIn(needle, str(caught.exception))


class ParserTests(RefusedCase, unittest.TestCase):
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
        path = tree_path(self.root, rel)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(relocate_text(self.root, text).encode("utf-8"))
        return path

    def roadmap(self, action, **opts):
        return build_roadmap(self.root, action, opts)

    def run_issues(self, gh, **opts):
        opts.setdefault("repo", "Owner/Repo")
        with mock.patch.object(found_mod, "_gh", gh), mock.patch.object(
            board_read_mod, "_gh_on_path", lambda: True
        ):
            return self.roadmap("issues", **opts)

    def run_sync(self, gh, **opts):
        opts.setdefault("repo", "Owner/Repo")
        with mock.patch.object(found_mod, "_gh", gh), mock.patch.object(
            board_read_mod, "_gh_on_path", lambda: True
        ):
            return self.roadmap("sync", **opts)

    def run_render(self, gh, **opts):
        opts.setdefault("repo", "Owner/Repo")
        with mock.patch.object(found_mod, "_gh", gh), mock.patch.object(
            board_read_mod, "_gh_on_path", lambda: True
        ):
            return self.roadmap("render", **opts)

    def source_text(self) -> str:
        return tree_path(self.root, "design/roadmap.yaml").read_text(encoding="utf-8")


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

    def test_check_reports_stale_outputs_as_regeneration_notes(self):
        # #733: a surface behind the source is derived
        # content, and its freshness is the landing
        # regeneration's office — the check names it as a
        # regeneration note and passes; it never fails a
        # change for a stale render again.
        self.write("README.md", README)
        self.roadmap("render")
        doc_path = self.root / "ROADMAP.md"
        doc_path.write_text(
            doc_path.read_text(encoding="utf-8") + "hand edit\n", encoding="utf-8"
        )
        found = self.roadmap("check")
        self.assertEqual(found.status, "PASS")
        self.assertTrue(
            any(
                "ROADMAP.md is behind the source as stored" in ln
                for ln in found.lines
            )
        )
        self.assertTrue(
            any("no hand-render is owed" in ln for ln in found.lines)
        )
        self.assertEqual(found.fields["regen"], 1)
        self.roadmap("render")
        readme_path = self.root / "README.md"
        readme_path.write_text(
            readme_path.read_text(encoding="utf-8").replace("50%", "99%"),
            encoding="utf-8",
        )
        found = self.roadmap("check")
        self.assertEqual(found.status, "PASS")
        self.assertTrue(
            any(
                "README.md roadmap block is behind the source" in ln
                for ln in found.lines
            )
        )

    def test_check_reports_a_missing_render_as_a_regeneration_note(self):
        self.write("README.md", README)
        self.roadmap("render")
        (self.root / "ROADMAP.md").unlink()
        found = self.roadmap("check")
        self.assertEqual(found.status, "PASS")
        self.assertTrue(
            any("ROADMAP.md is not rendered" in ln for ln in found.lines)
        )
        self.assertTrue(
            any("the landing regeneration" in ln for ln in found.lines)
        )

    def test_check_still_fails_when_the_markers_vanish_beside_surfaces(self):
        # The markers are authored content the regeneration
        # stands on: without them the render refuses, so the
        # landing regeneration would fail — a valid issue,
        # still the check's to fail.
        self.write("README.md", README)
        self.roadmap("render")
        readme_path = self.root / "README.md"
        readme_path.write_text("# Demo\n\nmarkers gone\n", encoding="utf-8")
        found = self.roadmap("check")
        self.assertEqual(found.status, "FAIL")
        joined = "\n".join(found.lines)
        self.assertIn("has no <!-- roadmap:begin -->", joined)
        self.assertIn("the landing regeneration refuses", joined)

    def test_check_problems_and_regeneration_notes_stand_together(self):
        self.write("README.md", README)
        self.roadmap("render")
        doc_path = self.root / "ROADMAP.md"
        doc_path.write_text(
            doc_path.read_text(encoding="utf-8") + "hand edit\n",
            encoding="utf-8",
        )
        self.write(
            "design/roadmap.yaml",
            SOURCE + "\n  - id: first-piece\n    title: Dup\n"
            "    milestone: M9\n    status: bogus\n",
        )
        found = self.roadmap("check")
        self.assertEqual(found.status, "FAIL")
        joined = "\n".join(found.lines)
        self.assertIn("declared twice", joined)
        self.assertIn(
            "ROADMAP.md is behind the source as stored", joined
        )
        self.assertGreaterEqual(found.fields["regen"], 1)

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

    def test_v3_pillar_mode_via_cli(self):
        base = ["doc", "roadmap"]
        code, out = self.run_cli(
            base + ["init", "--mode", "pillars", "--root", str(self.root)]
        )
        self.assertEqual(code, 0, out)
        self.assertIn("mode: pillars", self.source_text())
        code, out = self.run_cli(
            base + ["pillar", "--root", str(self.root),
                    "--id", "P1", "--title", "Foundations"]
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
                    "--pillar", "P1"]
        )
        self.assertEqual(code, 0, out)
        rm = parse_roadmap(self.source_text())
        self.assertEqual(rm.mode, "pillars")
        self.assertEqual(rm.item_by_id("pen-piece").pillar, "P1")
        self.assertEqual(rm.item_by_id("pen-piece").group, "triage")
        # The milestone action refuses in pillar mode, in plain words.
        code, out = self.run_cli(
            base + ["milestone", "--root", str(self.root), "--id", "M1",
                    "--title", "Core"]
        )
        self.assertNotEqual(code, 0, out)
        self.assertIn("pillars mode", out)


# ---------------------------------------------------------------------------
# v2 (#118) as converted by v3 (#134): the layered pillars-over-
# milestones shape is retired. LAYERED_SOURCE is the old v2 fixture
# verbatim — it still parses (the parser records what it must
# refuse), and validation refuses it in plain words. PILLAR_SOURCE
# is the same roadmap converted to pillar mode: the pillars are the
# groups, the items name theirs directly.
# ---------------------------------------------------------------------------

LAYERED_SOURCE = """\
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

PILLAR_SOURCE = """\
# A v3 comment that must survive edits.
mode: pillars

pillars:
  P1: Foundations
  P2: Tooling
  P3: "Later: the rest"

items:
  - id: done-piece
    title: Done piece
    manual: fixture — no GitHub board
    pillar: P1
    status: done
  - id: audited-piece
    title: Audited piece
    manual: fixture — no GitHub board
    pillar: P2
  - id: cpu-piece
    title: CPU piece
    manual: fixture — no GitHub board
    pillar: P3
    status: in-progress
    needs: none
  - id: gpu-piece
    title: GPU piece
    manual: fixture — no GitHub board
    pillar: P3
    needs: gpu
  - id: pen-piece
    title: Pen piece
    manual: fixture — no GitHub board
  - id: pen-wip
    title: Pen wip
    manual: fixture — no GitHub board
    needs: gpu
"""


class V3ParserTests(RefusedCase, unittest.TestCase):
    def test_pillar_mode_source_parses(self):
        rm = parse_roadmap(PILLAR_SOURCE)
        self.assertEqual(rm.mode, "pillars")
        self.assertEqual([p.id for p in rm.pillars], ["P1", "P2", "P3"])
        self.assertEqual(rm.pillars[2].title, "Later: the rest")
        self.assertEqual(
            [it.id for it in rm.pen_items()], ["pen-piece", "pen-wip"]
        )
        self.assertEqual(rm.item_by_id("gpu-piece").pillar, "P3")
        self.assertEqual(rm.item_by_id("gpu-piece").needs, "gpu")
        self.assertEqual(
            [it.id for it in rm.items_of_group("P2")], ["audited-piece"]
        )

    def test_layered_source_still_parses_for_the_refusal(self):
        rm = parse_roadmap(LAYERED_SOURCE)
        self.assertEqual(rm.mode, "milestones")  # absent mode = milestones
        self.assertEqual(rm.milestones[0].pillar, "P1")

    def test_mode_and_dates_parse(self):
        rm = parse_roadmap(
            "mode: pillars\nstart: 2026-01-01\ndeadline: 2026-03-01\n\n"
            "pillars:\n  P1: X\n\nitems:\n"
        )
        self.assertEqual((rm.mode, rm.start, rm.deadline),
                         ("pillars", "2026-01-01", "2026-03-01"))

    def test_nested_pillar_entry_parses(self):
        rm = parse_roadmap(
            "mode: pillars\n\npillars:\n  P1:\n    title: Foundations\n"
            "    stretch: true\n    by: 2026-02-01\n\nitems:\n"
        )
        p = rm.pillars[0]
        self.assertEqual((p.title, p.stretch, p.by),
                         ("Foundations", "true", "2026-02-01"))
        self.assertTrue(p.nested)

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

    def test_refuses_unknown_milestone_field(self):
        self.assertRefused(
            "milestones:\n  M1:\n    title: X\n    bogus: y\n", "one of"
        )

    def test_refuses_repeated_milestone_field(self):
        self.assertRefused(
            "milestones:\n  M1:\n    title: X\n    title: Y\n", "repeats"
        )


class V3ValidationTests(TreeCase):
    def test_layered_shape_is_refused_naming_the_migration(self):
        self.write("design/roadmap.yaml", LAYERED_SOURCE)
        found = self.roadmap("check")
        self.assertEqual(found.status, "FAIL")
        joined = "\n".join(found.lines)
        self.assertIn("declares a `pillars:` section in milestone mode", joined)
        self.assertIn("milestone M1 carries `pillar: P1`", joined)
        self.assertIn("roadmap model v3", joined)
        self.assertIn("set `mode: pillars`", joined)
        # And every other action refuses the same way, in plain words.
        listed = self.roadmap("list")
        self.assertEqual(listed.status, "FAIL")
        self.assertIn("refusing to edit", listed.lines[0])

    def test_duplicate_pillar_and_unknown_item_pillar_are_problems(self):
        self.write(
            "design/roadmap.yaml",
            "mode: pillars\n\npillars:\n  P1: One\n  P1: Again\n\nitems:\n"
            "  - id: a\n    title: A\n    pillar: P9\n",
        )
        found = self.roadmap("check")
        self.assertEqual(found.status, "FAIL")
        joined = "\n".join(found.lines)
        self.assertIn("pillar P1 is declared twice", joined)
        self.assertIn("pillar P9 is not declared", joined)

    def test_milestones_section_in_pillar_mode_is_a_problem(self):
        rm = parse_roadmap(
            "mode: pillars\n\npillars:\n  P1: X\n\nmilestones:\n  M1: Y\n"
        )
        problems = roadmap_problems(rm)
        self.assertTrue(
            any("no milestone layer" in p for p in problems), problems
        )

    def test_wrong_group_field_for_the_mode_is_a_problem(self):
        rm = parse_roadmap(
            "milestones:\n  M1: X\n\nitems:\n  - id: a\n    title: A\n"
            "    pillar: P1\n"
        )
        self.assertTrue(
            any("names `pillar: P1` in milestone mode" in p
                for p in roadmap_problems(rm))
        )
        rm = parse_roadmap(
            "mode: pillars\n\npillars:\n  P1: X\n\nitems:\n"
            "  - id: a\n    title: A\n    milestone: M1\n"
        )
        self.assertTrue(
            any("names `milestone: M1` in pillar mode" in p
                for p in roadmap_problems(rm))
        )

    def test_bad_mode_and_bad_dates_are_problems(self):
        rm = parse_roadmap("mode: sideways\nstart: Jan 1\ndeadline: 2026-13-01\n")
        problems = roadmap_problems(rm)
        self.assertTrue(any("`mode:` is 'sideways'" in p for p in problems))
        self.assertTrue(any("`start:` is 'Jan 1'" in p for p in problems))
        self.assertTrue(any("`deadline:` is '2026-13-01'" in p for p in problems))

    def test_pen_item_is_not_a_problem(self):
        self.write("design/roadmap.yaml", PILLAR_SOURCE)
        found = self.roadmap("check")
        self.assertEqual(found.status, "PASS")
        self.assertIn("3 pillar(s)", found.lines[0])
        self.assertIn("2 in the holding pen", found.lines[0])


class V3StateTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", PILLAR_SOURCE)

    def test_audited_and_skip_audit_states(self):
        found = self.roadmap("list")
        self.assertEqual(found.status, "PASS")
        self.assertIn("P2 — Tooling: 0 of 1 done (Audited)", found.lines)
        self.assertIn("P1 — Foundations: 1 of 1 done (Done)", found.lines)
        self.assertIn(
            "P3 — Later: the rest: 0 of 2 done (In Progress)", found.lines
        )
        # Skip-audit: an item starting moves its pillar straight
        # from audited to in-progress.
        self.assertEqual(
            self.roadmap("set", id="audited-piece", status="in-progress").status,
            "PASS",
        )
        found = self.roadmap("list")
        self.assertIn("P2 — Tooling: 0 of 1 done (In Progress)", found.lines)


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


PEN_SPLIT_SOURCE = """\
mode: pillars

pillars:
  P1: Foundations

items:
  - id: done-piece
    title: Done piece
    manual: fixture — no GitHub board
    pillar: P1
    status: done
  - id: pen-open
    title: Pen open
    manual: fixture — no GitHub board
  - id: pen-wip
    title: Pen wip
    manual: fixture — no GitHub board
    status: pending-verification
  - id: pen-done
    title: Pen done
    manual: fixture — no GitHub board
    status: done
"""

PEN_SPLIT_MILESTONE_SOURCE = """\
milestones:
  M1: Core

items:
  - id: done-piece
    title: Done piece
    manual: fixture — no GitHub board
    milestone: M1
    status: done
  - id: pen-open
    title: Pen open
    manual: fixture — no GitHub board
  - id: pen-done
    title: Pen done
    manual: fixture — no GitHub board
    status: done
"""

PEN_ALL_DONE_SOURCE = """\
mode: pillars

pillars:
  P1: Foundations

items:
  - id: done-piece
    title: Done piece
    manual: fixture — no GitHub board
    pillar: P1
    status: done
  - id: pen-done
    title: Pen done
    manual: fixture — no GitHub board
    status: done
  - id: pen-done-two
    title: Pen done two
    manual: fixture — no GitHub board
    status: done
"""


class PenCountTests(TreeCase):
    """#130: headline pen counts name unfinished work only;
    finished pen items are noted separately, never counted as
    outstanding. pending-verification is unfinished (built, not
    done), exactly as in the group counts."""

    def test_split_pen_counts_unfinished_only(self):
        # PEN_SPLIT_SOURCE's pen: planned + pending-verification
        # open, one done -> 2 outstanding, 1 done.
        self.write("design/roadmap.yaml", PEN_SPLIT_SOURCE)
        self.write("README.md", README)
        self.roadmap("render")
        readme = (self.root / "README.md").read_text(encoding="utf-8")
        self.assertIn(
            "**1 of 1 pieces done (100%), and 2 in the holding pen "
            "(1 done).**",
            readme,
        )
        self.assertIn(
            "- Holding pen — 2 open (1 done), not yet assigned to "
            "a pillar",
            readme,
        )
        doc = (self.root / "ROADMAP.md").read_text(encoding="utf-8")
        self.assertIn(
            "- Holding pen: 2 open (1 done), not yet assigned to a "
            "pillar (not counted in the progress above).",
            doc,
        )
        # The pen section still enumerates everything it holds.
        self.assertIn("## Holding pen (3)", doc)
        self.assertIn("**Pen done**", doc)

        checked = self.roadmap("check")
        self.assertEqual(checked.status, "PASS")
        self.assertIn("2 in the holding pen (1 done)", checked.lines[0])
        self.assertEqual(checked.fields["pen"], 2)
        self.assertEqual(checked.fields["pen_done"], 1)

        listed = self.roadmap("list")
        self.assertIn("2 in the holding pen (1 done)", listed.lines[0])
        self.assertEqual(listed.fields["pen"], 2)
        self.assertEqual(listed.fields["pen_done"], 1)
        # The list's pen enumeration still shows every item.
        self.assertIn("  done: pen-done — Pen done (done)", listed.lines)

        shown = self.roadmap("show")
        self.assertIn("holding pen: 2 open (1 done)", shown.lines)

    def test_split_pen_in_milestone_mode(self):
        self.write("design/roadmap.yaml", PEN_SPLIT_MILESTONE_SOURCE)
        self.write("README.md", README)
        self.roadmap("render")
        readme = (self.root / "README.md").read_text(encoding="utf-8")
        self.assertIn(
            "**1 of 1 pieces done (100%), and 1 in the holding pen "
            "(1 done).**",
            readme,
        )
        self.assertIn(
            "- Holding pen — 1 open (1 done), not yet assigned to "
            "a milestone",
            readme,
        )

    def test_all_done_pen_reads_zero_outstanding(self):
        self.write("design/roadmap.yaml", PEN_ALL_DONE_SOURCE)
        self.write("README.md", README)
        self.roadmap("render")
        readme = (self.root / "README.md").read_text(encoding="utf-8")
        self.assertIn(
            "**1 of 1 pieces done (100%), and 0 in the holding pen "
            "(2 done).**",
            readme,
        )
        self.assertIn(
            "- Holding pen — 0 open (2 done), not yet assigned to "
            "a pillar",
            readme,
        )
        checked = self.roadmap("check")
        self.assertIn("0 in the holding pen (2 done)", checked.lines[0])
        self.assertEqual(checked.fields["pen"], 0)
        self.assertEqual(checked.fields["pen_done"], 2)
        shown = self.roadmap("show")
        self.assertIn("holding pen: 0 open (2 done)", shown.lines)

    def test_empty_pen_has_no_pen_mention(self):
        self.write(
            "design/roadmap.yaml",
            "mode: pillars\n\npillars:\n  P1: Foundations\n\nitems:\n"
            "  - id: done-piece\n    title: Done piece\n"
            "    pillar: P1\n    manual: fixture — no GitHub board\n"
            "    status: done\n",
        )
        self.write("README.md", README)
        self.roadmap("render")
        readme = (self.root / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("Holding pen", readme)
        checked = self.roadmap("check")
        self.assertNotIn("holding pen", checked.lines[0])
        self.assertEqual(checked.fields["pen"], 0)
        self.assertEqual(checked.fields["pen_done"], 0)

    def test_pen_with_nothing_done_keeps_the_plain_wording(self):
        # PILLAR_SOURCE's pen is two planned items: the lines read
        # exactly as they did before #130 — the split appears only
        # once some pen work is finished.
        self.write("design/roadmap.yaml", PILLAR_SOURCE)
        self.write("README.md", README)
        self.roadmap("render")
        readme = (self.root / "README.md").read_text(encoding="utf-8")
        self.assertIn(", and 2 in the holding pen.**", readme)
        self.assertIn(
            "- Holding pen — 2 not yet assigned to a pillar", readme
        )
        checked = self.roadmap("check")
        self.assertEqual(checked.fields["pen"], 2)
        self.assertEqual(checked.fields["pen_done"], 0)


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


class V3EditTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", SOURCE)

    def test_pillar_action_refuses_in_milestone_mode(self):
        before = self.source_text()
        found = self.roadmap("pillar", id="P1", title="Foundations")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("in milestones mode", found.lines[0])
        self.assertEqual(self.source_text(), before)

    def test_milestone_pillar_flag_is_the_retired_shape(self):
        before = self.source_text()
        found = self.roadmap("milestone", id="M3", title="X", pillar="P1")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("no longer join pillars", found.lines[0])
        self.assertEqual(self.source_text(), before)

    def test_group_extras_set_on_existing_milestone(self):
        found = self.roadmap("milestone", id="M2", stretch="true", by="2026-02-01")
        self.assertEqual(found.status, "PASS")
        text = self.source_text()
        # The scalar milestone converted to the nested shape, its
        # title carried over, the comment above untouched.
        self.assertIn(
            "  M2:\n    title: Toolsets\n    stretch: true\n    by: 2026-02-01",
            text,
        )
        self.assertIn("# A comment that must survive edits.", text)
        rm = parse_roadmap(text)
        self.assertEqual(rm.milestone_by_id("M2").stretch, "true")
        self.assertEqual(rm.milestone_by_id("M2").by, "2026-02-01")
        cleared = self.roadmap("milestone", id="M2", stretch="false", by="")
        self.assertEqual(cleared.status, "PASS")
        rm = parse_roadmap(self.source_text())
        self.assertEqual(rm.milestone_by_id("M2").stretch, "")
        self.assertEqual(rm.milestone_by_id("M2").by, "")
        self.assertEqual(rm.milestone_by_id("M2").title, "Toolsets")

    def test_group_create_with_extras_writes_nested_block(self):
        found = self.roadmap(
            "milestone", id="M3", title="Bonus round", stretch="true"
        )
        self.assertEqual(found.status, "PASS")
        self.assertIn(
            "  M3:\n    title: Bonus round\n    stretch: true",
            self.source_text(),
        )

    def test_bad_stretch_and_by_values_refuse(self):
        before = self.source_text()
        self.assertEqual(
            self.roadmap("milestone", id="M2", stretch="maybe").status, "FAIL"
        )
        self.assertEqual(
            self.roadmap("milestone", id="M2", by="next spring").status, "FAIL"
        )
        self.assertEqual(self.source_text(), before)


class V3PillarEditTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", PILLAR_SOURCE)

    def test_pillar_add_appends_and_refuses_dup(self):
        found = self.roadmap("pillar", id="P4", title="Someday")
        self.assertEqual(found.status, "PASS")
        text = self.source_text()
        self.assertIn("  P4: Someday", text)
        self.assertIn("# A v3 comment that must survive edits.", text)
        dup = self.roadmap("pillar", id="P4", title="Again")
        self.assertEqual(dup.status, "FAIL")
        self.assertEqual(self.source_text(), text)

    def test_milestone_action_refuses_in_pillar_mode(self):
        before = self.source_text()
        found = self.roadmap("milestone", id="M1", title="Nope")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("in pillars mode", found.lines[0])
        self.assertEqual(self.source_text(), before)

    def test_add_assign_and_unassign_by_pillar(self):
        found = self.roadmap("add", id="new-piece", title="New piece", pillar="P2")
        self.assertEqual(found.status, "PASS")
        self.assertIn("    pillar: P2", self.source_text())
        moved = self.roadmap("set", id="new-piece", pillar="P3")
        self.assertEqual(moved.status, "PASS")
        rm = parse_roadmap(self.source_text())
        self.assertEqual(rm.item_by_id("new-piece").pillar, "P3")
        back = self.roadmap("set", id="new-piece", pillar="")
        self.assertEqual(back.status, "PASS")
        rm = parse_roadmap(self.source_text())
        self.assertEqual(rm.item_by_id("new-piece").pillar, "")
        self.assertIn("new-piece", [it.id for it in rm.pen_items()])

    def test_wrong_mode_group_flags_refuse(self):
        before = self.source_text()
        self.assertEqual(
            self.roadmap("add", id="x", title="X", milestone="M1").status, "FAIL"
        )
        self.assertEqual(
            self.roadmap("set", id="done-piece", milestone="M1").status, "FAIL"
        )
        self.assertEqual(self.source_text(), before)


class V3PenEditTests(TreeCase):
    """The holding-pen edit loop, in milestone mode (SOURCE)."""

    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", SOURCE)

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


# ---------------------------------------------------------------------------
# #119: the `issue:` field, issue links in reports, and the read-only
# GitHub drift read (the `issues` action). The drift tests inject
# fixture gh output by patching the seams (_gh, which lives in
# gameright.core.found since #288 / _git / _gh_on_path) — the
# patch-the-seam precedent from the godot gates' tests — so no
# test ever touches the network.
# ---------------------------------------------------------------------------

ISSUES_SOURCE = """\
milestones:
  M1: Core
  M2: Later

items:
  - id: claimed-piece
    title: Claimed piece
    milestone: M1
    issue: 11
    status: in-progress
  - id: done-piece
    title: Done piece
    milestone: M1
    issue: 12
    status: done
  - id: pen-piece
    title: Pen piece
    issue: 13
"""


def gh_issue(number, state="OPEN", labels=(), title=""):
    return {
        "number": number,
        "state": state,
        "labels": [{"name": name} for name in labels],
        "title": title,
    }


class FakeGh:
    """Fixture `gh`: label reads answer per milestone label, views
    per issue number (a missing view answers None, as a failed gh
    call does). Any other verb raises — the read is read-only."""

    def __init__(self, labelled=None, views=None, fail_lists=False):
        self.labelled = labelled or {}
        self.views = views or {}
        self.fail_lists = fail_lists
        self.calls = []

    def __call__(self, *args):
        self.calls.append(args)
        if args[:2] == ("api", "graphql"):
            # The composed scoped read (issue #1717) does not
            # answer through this fixture: the standing read
            # serves, as it does whenever the scoped form
            # cannot stand.
            return None
        if args[:2] == ("issue", "list"):
            if self.fail_lists:
                return None
            label = args[args.index("--label") + 1]
            return json.dumps(self.labelled.get(label, []))
        if args[:2] == ("issue", "view"):
            rec = self.views.get(int(args[2]))
            return json.dumps(rec) if rec is not None else None
        raise AssertionError(f"unexpected gh call: {args}")


def clean_gh():
    """A GitHub side in full agreement with ISSUES_SOURCE."""
    return FakeGh(
        labelled={
            "milestone:M1": [
                gh_issue(11, "OPEN", ["milestone:M1"], "Claimed"),
                gh_issue(12, "CLOSED", ["milestone:M1"], "Done"),
            ],
            "milestone:M2": [],
        },
        views={13: gh_issue(13, "OPEN", [], "Pen")},
    )


def gql_issue(number, state="OPEN", labels=(), title="", body="",
              comments=(), closers=(), milestone=None):
    return {
        "number": number,
        "state": state,
        "title": title,
        "labels": {
            "pageInfo": {"hasNextPage": False},
            "nodes": [{"name": name} for name in labels],
        },
        "milestone": {"title": milestone} if milestone else None,
        "body": body,
        "comments": {
            "pageInfo": {"hasNextPage": False},
            "nodes": [{"body": text} for text in comments],
        },
        "closedByPullRequestsReferences": {
            "pageInfo": {"hasNextPage": False},
            "nodes": list(closers),
        },
    }


def gql_pr(number, created, files):
    return {
        "number": number,
        "state": "MERGED",
        "createdAt": created,
        "files": {
            "pageInfo": {"hasNextPage": False},
            "nodes": [{"path": path} for path in files],
        },
    }


def composed_payload(**overrides):
    repo = {
        "g0": {
            "pageInfo": {"hasNextPage": False},
            "nodes": [
                gql_issue(11, "OPEN", ["milestone:M1"], "Claimed"),
                gql_issue(12, "CLOSED", ["milestone:M1"], "Done"),
            ],
        },
        "g1": {"pageInfo": {"hasNextPage": False}, "nodes": []},
        "i11": gql_issue(11, "OPEN", ["milestone:M1"], "Claimed"),
        "i12": gql_issue(
            12, "CLOSED", ["milestone:M1"], "Done",
            closers=[gql_pr(50, "2026-01-01T00:00:00Z", ["packages/x.py"])],
        ),
        "i13": gql_issue(13, "OPEN", [], "Pen"),
    }
    repo.update(overrides)
    return {"data": {"repository": repo}}


class ComposedGh:
    """Fixture `gh` for the composed read (issue #1717): the
    one GraphQL request answers with the composed payload;
    when a fallback stands, the standing verbs answer from
    the wrapped FakeGh. Every call is recorded."""

    def __init__(self, payload, standing=None):
        self.payload = payload
        self.standing = standing
        self.calls = []

    def __call__(self, *args):
        self.calls.append(args)
        if args[:2] == ("api", "graphql"):
            return json.dumps(self.payload)
        if self.standing is not None:
            return self.standing(*args)
        raise AssertionError(f"unexpected gh call: {args}")


class ComposedReadTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", ISSUES_SOURCE)
        self.write("README.md", README)

    def run_capture(self, gh, **opts):
        opts.setdefault("repo", "Owner/Repo")
        opts.setdefault(
            "board_records_out", str(self.root / "snap.json")
        )
        with mock.patch.object(found_mod, "_gh", gh), mock.patch.object(
            board_read_mod, "_gh_on_path", lambda: True
        ):
            return self.roadmap("capture", **opts)

    def test_capture_writes_the_snapshot_in_one_request(self):
        gh = ComposedGh(composed_payload())
        found = self.run_capture(gh)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["captured"], 1)
        self.assertEqual(found.fields["requests"], 1)
        self.assertEqual(found.fields["form"], "scoped")
        self.assertEqual(len(gh.calls), 1)
        self.assertEqual(gh.calls[0][:2], ("api", "graphql"))
        snap = json.loads(
            (self.root / "snap.json").read_text(encoding="utf-8")
        )
        self.assertEqual(sorted(snap["records"]), ["11", "12", "13"])
        self.assertEqual(
            snap["closing_prs"], {"12": [50, ["packages/x.py"]]}
        )
        self.assertEqual(sorted(snap["evidence"]), ["11", "12", "13"])

    def test_render_derives_from_one_request(self):
        gh = ComposedGh(composed_payload())
        found = self.run_render(gh)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(len(gh.calls), 1)
        self.assertTrue(
            any(
                line.startswith("board read in one scoped request")
                for line in found.lines
            ),
            found.lines,
        )

    def test_an_outgrown_scope_falls_back_to_the_standing_read(self):
        payload = composed_payload()
        payload["data"]["repository"]["g0"]["pageInfo"] = {
            "hasNextPage": True
        }
        gh = ComposedGh(payload, standing=clean_gh())
        found = self.run_render(gh)
        self.assertEqual(found.status, "PASS", found.lines)
        graphql = [c for c in gh.calls if c[:2] == ("api", "graphql")]
        self.assertEqual(len(graphql), 1)
        self.assertTrue(
            any(
                "standing many-request form" in line
                and "outgrew" in line
                for line in found.lines
            ),
            found.lines,
        )

    def test_a_cited_issue_the_board_lacks_degrades(self):
        payload = composed_payload()
        payload["data"]["repository"]["i13"] = None
        payload["errors"] = [
            {
                "path": ["repository", "i13"],
                "message": "Could not resolve to an Issue.",
            }
        ]
        gh = ComposedGh(payload)
        found = self.run_render(gh)
        self.assertTrue(
            any("could not be read" in line for line in found.lines),
            found.lines,
        )


class IssueFieldTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", ISSUES_SOURCE)

    def test_issue_field_parses(self):
        rm = parse_roadmap(ISSUES_SOURCE)
        self.assertEqual(rm.item_by_id("claimed-piece").issue, "11")
        self.assertEqual(rm.item_by_id("pen-piece").issue, "13")

    def test_bad_issue_value_is_a_problem(self):
        rm = parse_roadmap(
            "milestones:\n  M1: X\n\nitems:\n  - id: a\n    title: A\n"
            "    milestone: M1\n    issue: abc\n"
        )
        problems = roadmap_problems(rm)
        self.assertTrue(any("`issue:` is 'abc'" in p for p in problems), problems)

    def test_zero_issue_is_a_problem(self):
        rm = parse_roadmap(
            "milestones:\n  M1: X\n\nitems:\n  - id: a\n    title: A\n"
            "    milestone: M1\n    issue: 0\n"
        )
        self.assertTrue(any("`issue:`" in p for p in roadmap_problems(rm)))

    def test_duplicate_issue_numbers_are_a_problem(self):
        rm = parse_roadmap(
            "milestones:\n  M1: X\n\nitems:\n"
            "  - id: a\n    title: A\n    milestone: M1\n    issue: 7\n"
            "  - id: b\n    title: B\n    milestone: M1\n    issue: 7\n"
        )
        problems = roadmap_problems(rm)
        self.assertTrue(any("also named by item a" in p for p in problems), problems)

    def test_add_with_issue_writes_the_field(self):
        found = self.roadmap(
            "add", id="new-piece", title="New piece", milestone="M2", issue="42"
        )
        self.assertEqual(found.status, "PASS")
        text = self.source_text()
        self.assertIn("    milestone: M2\n    issue: 42\n    status: planned", text)
        self.assertEqual(parse_roadmap(text).item_by_id("new-piece").issue, "42")

    def test_add_refuses_malformed_issue_and_writes_nothing(self):
        before = self.source_text()
        found = self.roadmap(
            "add", id="new-piece", title="New piece", milestone="M2", issue="4x"
        )
        self.assertEqual(found.status, "FAIL")
        self.assertIn("--issue is '4x'", found.lines[0])
        self.assertEqual(self.source_text(), before)

    def test_add_refuses_an_issue_already_named(self):
        before = self.source_text()
        found = self.roadmap(
            "add", id="new-piece", title="New piece", milestone="M2", issue="11"
        )
        self.assertEqual(found.status, "FAIL")
        self.assertIn("already named by another item", found.lines[0])
        self.assertEqual(self.source_text(), before)

    def test_set_adds_and_clears_issue(self):
        found = self.roadmap("set", id="claimed-piece", issue="99")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(
            parse_roadmap(self.source_text()).item_by_id("claimed-piece").issue, "99"
        )
        found = self.roadmap("set", id="claimed-piece", issue="")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(
            parse_roadmap(self.source_text()).item_by_id("claimed-piece").issue, ""
        )

    def test_set_refuses_malformed_and_duplicate_issue(self):
        before = self.source_text()
        found = self.roadmap("set", id="claimed-piece", issue="-3")
        self.assertEqual(found.status, "FAIL")
        found = self.roadmap("set", id="claimed-piece", issue="12")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("already named by item done-piece", found.lines[0])
        self.assertEqual(self.source_text(), before)


class IssueReportTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", ISSUES_SOURCE)
        self.write("README.md", README)

    def test_remains_line_shows_the_issue_completed_does_not(self):
        doc = roadmap_doc(parse_roadmap(ISSUES_SOURCE))
        self.assertIn("`claimed-piece`, #11", doc)
        self.assertIn("`pen-piece`, #13", doc)
        done_section = doc.split("## Completed", 1)[1]
        self.assertNotIn("#12", done_section)

    def test_readme_block_and_badge_stay_clean(self):
        rm = parse_roadmap(ISSUES_SOURCE)
        self.assertNotIn("#11", readme_block(rm))
        self.assertNotIn("#11", badge_text(rm))

    def test_list_shows_the_issue(self):
        found = self.roadmap("list")
        self.assertEqual(found.status, "PASS")
        text = "\n".join(found.lines)
        self.assertIn("claimed-piece — Claimed piece (in-progress) — #11", text)
        self.assertIn("pen-piece — Pen piece (planned) — #13", text)

    def test_show_shows_the_issue(self):
        found = self.roadmap("show", id="claimed-piece")
        self.assertEqual(found.status, "PASS")
        self.assertIn("issue: #11", found.lines)


class BoardSnapshotTests(TreeCase):
    """The board snapshot (issue #1257): one board read, held
    still, so a run's repeated derivations stand on the board
    the run started from. The failure this answers: the
    auto-render's second pass re-read the live board minutes
    after the first, an issue closed in between, and the pass
    moved the surfaces the first had settled —
    render-not-idempotent on the board's movement, not the
    render's."""

    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", ISSUES_SOURCE)
        self.write("README.md", README)

    def surfaces(self):
        return {
            rel: (self.root / rel).read_bytes()
            for rel in ("README.md", "ROADMAP.md", "roadmap-badge.json")
        }

    def test_second_render_stands_on_the_first_read(self):
        snap = self.root / "board.json"
        gh = clean_gh()
        found = self.run_render(gh, board_records_out=str(snap))
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue(snap.is_file())
        before = self.surfaces()
        # The board moves between the passes: issue 11 closes.
        gh.labelled["milestone:M1"][0] = gh_issue(
            11, "CLOSED", ["milestone:M1"], "Claimed"
        )
        found = self.run_render(gh, board_records=str(snap))
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(self.surfaces(), before)
        # Without the pin, the same board move re-renders —
        # the pin is what held the surfaces, not stillness.
        found = self.run_render(gh)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertNotEqual(self.surfaces(), before)

    def test_snapshot_missing_a_cited_issue_degrades_named(self):
        snap = self.root / "board.json"
        gh = clean_gh()
        self.run_render(gh, board_records_out=str(snap))
        data = json.loads(snap.read_text(encoding="utf-8"))
        del data["records"]["13"]
        snap.write_text(json.dumps(data), encoding="utf-8")
        found = self.run_render(gh, board_records=str(snap))
        text = "\n".join(found.lines)
        self.assertIn("state NOT derived", text)
        self.assertIn("board snapshot", text)
        self.assertIn("pen-piece", text)

    def test_snapshot_render_reads_no_board_live(self):
        # Issue #1676: the snapshot holds the whole board read —
        # records, row evidence, closing PRs — so a render
        # standing on it makes no `gh` call at all. Before the
        # cure, the second pass re-read the row evidence (one
        # body-and-comments view per cited issue) and the
        # merged-PR list live, and paid nearly the whole board
        # read a second time.
        snap = self.root / "board.json"
        gh = clean_gh()
        found = self.run_render(gh, board_records_out=str(snap))
        self.assertEqual(found.status, "PASS", found.lines)
        before = self.surfaces()
        silent = FakeGh()
        found = self.run_render(silent, board_records=str(snap))
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(silent.calls, [])
        self.assertEqual(self.surfaces(), before)

    def test_snapshot_without_evidence_degrades_named(self):
        # A records-only snapshot — captured before the row
        # evidence and the closing-PR read joined the one
        # board read — cannot stand for a whole derivation,
        # and the refusal names what it lacks.
        snap = self.root / "board.json"
        gh = clean_gh()
        self.run_render(gh, board_records_out=str(snap))
        data = json.loads(snap.read_text(encoding="utf-8"))
        del data["evidence"]
        del data["closing_prs"]
        snap.write_text(json.dumps(data), encoding="utf-8")
        found = self.run_render(gh, board_records=str(snap))
        text = "\n".join(found.lines)
        self.assertIn("state NOT derived", text)
        self.assertIn("board snapshot", text)
        self.assertIn("row evidence", text)


class DriftReadTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", ISSUES_SOURCE)

    def test_clean_universe_passes(self):
        gh = clean_gh()
        found = self.run_issues(gh)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["issues"], 3)
        self.assertEqual(found.fields["drift"], 0)
        self.assertIn("Owner/Repo", found.lines[0])

    def test_read_is_read_only(self):
        gh = clean_gh()
        self.run_issues(gh)
        self.assertTrue(gh.calls)
        for call in gh.calls:
            if call[0] == "api":
                # The milestone axis's one read (#836): the
                # repo's milestone list, a GET with no write
                # flags — a read, never a write.
                self.assertIn("milestones?state=all", call[1])
                self.assertNotIn("-X", call)
                self.assertNotIn("-f", call)
                self.assertNotIn("-F", call)
            else:
                self.assertIn(
                    call[:2], [("issue", "list"), ("issue", "view")]
                )

    def test_unclaimed_labelled_issue_drifts(self):
        gh = clean_gh()
        gh.labelled["milestone:M1"].append(
            gh_issue(99, "OPEN", ["milestone:M1"], "Stray")
        )
        found = self.run_issues(gh)
        self.assertEqual(found.status, "FAIL")
        text = "\n".join(found.lines)
        self.assertIn("issue #99 (Stray) carries milestone:M1", text)
        self.assertIn("no roadmap item claims it", text)

    def test_undeclared_milestone_label_drifts(self):
        gh = clean_gh()
        gh.labelled["milestone:M1"].append(
            gh_issue(98, "OPEN", ["milestone:M1", "milestone:M9"], "Far future")
        )
        found = self.run_issues(gh)
        self.assertEqual(found.status, "FAIL")
        self.assertIn("milestone:M9, a milestone the roadmap does not declare",
                      "\n".join(found.lines))

    def test_named_issue_missing_its_label_drifts(self):
        gh = clean_gh()
        gh.views[13] = gh_issue(13, "OPEN", [], "Pen")
        gh.labelled["milestone:M1"] = [
            gh_issue(12, "CLOSED", ["milestone:M1"], "Done")
        ]
        gh.views[11] = gh_issue(11, "OPEN", [], "Claimed")
        found = self.run_issues(gh)
        self.assertEqual(found.status, "FAIL")
        self.assertIn(
            "item claimed-piece names issue #11, which does not carry "
            "milestone:M1",
            "\n".join(found.lines),
        )

    def test_named_issue_with_the_wrong_label_drifts(self):
        gh = clean_gh()
        gh.labelled["milestone:M1"] = [
            gh_issue(12, "CLOSED", ["milestone:M1"], "Done")
        ]
        gh.labelled["milestone:M2"] = [
            gh_issue(11, "OPEN", ["milestone:M2"], "Claimed")
        ]
        found = self.run_issues(gh)
        self.assertEqual(found.status, "FAIL")
        self.assertIn(
            "which carries milestone:M2 but not milestone:M1",
            "\n".join(found.lines),
        )

    def test_closed_issue_with_open_item_drifts(self):
        gh = clean_gh()
        gh.labelled["milestone:M1"][0] = gh_issue(
            11, "CLOSED", ["milestone:M1"], "Claimed"
        )
        found = self.run_issues(gh)
        self.assertEqual(found.status, "FAIL")
        self.assertIn(
            "issue #11 is closed, so item claimed-piece derives done, "
            "but the source stores in-progress",
            "\n".join(found.lines),
        )

    def test_open_issue_with_done_item_drifts(self):
        gh = clean_gh()
        gh.labelled["milestone:M1"][1] = gh_issue(
            12, "OPEN", ["milestone:M1"], "Done")
        found = self.run_issues(gh)
        self.assertEqual(found.status, "FAIL")
        self.assertIn(
            "item done-piece derives not-done from issue #12, "
            "which is still open, but the source stores done",
            "\n".join(found.lines),
        )

    def test_pen_item_whose_issue_carries_a_label_drifts(self):
        gh = clean_gh()
        gh.views[13] = gh_issue(13, "OPEN", ["milestone:M1"], "Pen")
        found = self.run_issues(gh)
        self.assertEqual(found.status, "FAIL")
        self.assertIn(
            "issue #13 carries milestone:M1 but item pen-piece sits in "
            "the holding pen",
            "\n".join(found.lines),
        )

    def test_named_issue_that_cannot_be_read_drifts(self):
        gh = clean_gh()
        gh.views = {}
        found = self.run_issues(gh)
        self.assertEqual(found.status, "FAIL")
        self.assertIn(
            "item pen-piece names issue #13, which could not be read",
            "\n".join(found.lines),
        )

    def test_missing_gh_degrades_to_info(self):
        with mock.patch.object(board_read_mod, "_gh_on_path", lambda: False):
            found = self.roadmap("issues", repo="Owner/Repo")
        self.assertEqual(found.status, "INFO")
        self.assertIn("not on PATH", found.lines[0])

    def test_failed_label_read_degrades_to_info(self):
        found = self.run_issues(FakeGh(fail_lists=True))
        self.assertEqual(found.status, "INFO")
        self.assertIn("could not read issues from Owner/Repo", found.lines[0])

    def test_empty_universe_is_info_not_pass(self):
        self.write(
            "design/roadmap.yaml",
            "milestones:\n  M1: Core\n\nitems:\n"
            "  - id: plain\n    title: Plain\n    milestone: M1\n",
        )
        found = self.run_issues(FakeGh())
        self.assertEqual(found.status, "INFO")
        self.assertIn("nothing to reconcile", found.lines[0])

    def test_malformed_repo_is_refused(self):
        found = self.run_issues(FakeGh(), repo="noslash")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("--repo is 'noslash'", found.lines[0])

    def test_repo_inferred_from_origin(self):
        gh = clean_gh()
        with mock.patch.object(found_mod, "_gh", gh), mock.patch.object(
            board_read_mod, "_gh_on_path", lambda: True
        ), mock.patch.object(
            board_read_mod, "_git",
            lambda root, *a: (0, "git@github.com:Owner/Repo.git\n", ""),
        ):
            found = self.roadmap("issues")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["repo"], "Owner/Repo")
        repos = {
            call[call.index("--repo") + 1]
            for call in gh.calls if "--repo" in call
        }
        self.assertEqual(repos, {"Owner/Repo"})
        # The milestone axis's read names the same repo in its
        # api path instead of a --repo flag (#836).
        api_paths = [call[1] for call in gh.calls if call[0] == "api"]
        self.assertTrue(
            all(p.startswith("repos/Owner/Repo/") for p in api_paths)
        )

    def test_no_origin_and_no_repo_is_info(self):
        with mock.patch.object(
            board_read_mod, "_git", lambda root, *a: (1, "", "")
        ):
            found = self.roadmap("issues")
        self.assertEqual(found.status, "INFO")
        self.assertIn("pass --repo owner/name", found.lines[0])

    def test_origin_shapes(self):
        for url, want in [
            ("git@github.com:ViraXVespa/GameRight.git", "ViraXVespa/GameRight"),
            ("https://github.com/ViraXVespa/GameRight.git", "ViraXVespa/GameRight"),
            ("https://github.com/ViraXVespa/GameRight", "ViraXVespa/GameRight"),
            ("ssh://git@github.com/ViraXVespa/GameRight.git", "ViraXVespa/GameRight"),
        ]:
            with mock.patch.object(
                board_read_mod, "_git", lambda root, *a, u=url: (0, u + "\n", "")
            ):
                self.assertEqual(
                    roadmap_mod._repo_from_origin(self.root), want, url
                )
        with mock.patch.object(
            board_read_mod, "_git",
            lambda root, *a: (0, "https://gitlab.com/Owner/Repo.git\n", ""),
        ):
            self.assertIsNone(roadmap_mod._repo_from_origin(self.root))


# ---------------------------------------------------------------------------
# v3 (#134): stretch work — excluded from every count while the
# plan is unfinished, counted once the plan completes.
# ---------------------------------------------------------------------------

STRETCH_SOURCE = """\
milestones:
  M1: Core
  M2:
    title: Bonus round
    stretch: true

items:
  - id: core-piece
    title: Core piece
    milestone: M1
    status: in-progress
  - id: core-open
    title: Core open
    milestone: M1
  - id: bonus-piece
    title: Bonus piece
    milestone: M2
  - id: bonus-done
    title: Bonus done
    milestone: M2
    status: done
  - id: loose-stretch
    title: Loose stretch
    milestone: M1
    stretch: true
"""


class StretchTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", STRETCH_SOURCE)
        self.write("README.md", README)

    def test_stretch_excluded_from_every_surface_while_plan_open(self):
        rm = parse_roadmap(STRETCH_SOURCE)
        self.assertEqual(
            [it.id for it in rm.plan_items()], ["core-piece", "core-open"]
        )
        self.assertEqual(len(rm.stretch_items()), 3)
        self.assertFalse(rm.stretch_phase())
        # Progress line + badge: plan counts only, stretch named apart.
        self.assertIn(
            "**0 of 2 pieces done (0%), and 3 stretch items beyond the plan.**",
            roadmap_mod._progress_line(rm),
        )
        badge = json.loads(badge_text(rm))
        self.assertEqual(badge["message"], "0 of 2 done · 0%")
        # README block: the stretch group reads Stretch at 0 of 0.
        block = readme_block(rm)
        self.assertIn("M1 — Core: 0 of 2 done (In Progress)", block)
        self.assertIn("M2 — Bonus round: 0 of 0 done (Stretch)", block)
        # ROADMAP.md: stretch items are in their own section, never
        # in what-remains or the completed count.
        doc = roadmap_doc(rm)
        self.assertIn("## What remains (2)", doc)
        self.assertIn("## Stretch (3)", doc)
        self.assertIn("## Completed (0)", doc)
        stretch_section = doc.split("## Stretch", 1)[1].split("## ", 1)[0]
        self.assertIn("**Bonus piece**", stretch_section)
        self.assertIn("**Loose stretch**", stretch_section)
        self.assertIn("**Bonus done**", stretch_section)
        remains = doc.split("## What remains", 1)[1].split("## Stretch", 1)[0]
        self.assertNotIn("Bonus piece", remains)
        # list: header counts the plan, stretch named in the header
        # and listed in its own section.
        listed = self.roadmap("list")
        self.assertIn("2 items, 0 done, 3 stretch beyond the plan",
                      listed.lines[0])
        self.assertIn("Stretch — beyond the plan", listed.lines)

    def test_stretch_phase_flip_counts_stretch_everywhere(self):
        self.roadmap("set", id="core-piece", status="done")
        self.roadmap("set", id="core-open", status="done")
        rm = parse_roadmap(self.source_text())
        self.assertTrue(rm.stretch_phase())
        self.assertEqual(len(rm.counted_items()), 5)
        line = roadmap_mod._progress_line(rm)
        self.assertIn("**3 of 5 pieces done (60%)", line)
        self.assertIn("stretch phase", line)
        badge = json.loads(badge_text(rm))
        self.assertEqual(badge["message"], "3 of 5 done · 60%")
        doc = roadmap_doc(rm)
        self.assertNotIn("## Stretch (", doc)
        self.assertIn("## What remains (2)", doc)
        self.assertIn("## Completed (3)", doc)
        block = readme_block(rm)
        self.assertIn("M2 — Bonus round: 1 of 2 done (In Progress)", block)

    def test_item_and_group_stretch_flags_via_commands(self):
        # An item-level flag removes the item from the plan.
        found = self.roadmap("set", id="core-open", stretch="true")
        self.assertEqual(found.status, "PASS")
        rm = parse_roadmap(self.source_text())
        self.assertEqual([it.id for it in rm.plan_items()], ["core-piece"])
        self.assertIn("    stretch: true", self.source_text())
        found = self.roadmap("set", id="core-open", stretch="false")
        self.assertEqual(found.status, "PASS")
        rm = parse_roadmap(self.source_text())
        self.assertEqual(len(rm.plan_items()), 2)
        # Clearing the group's flag brings its items into the plan.
        found = self.roadmap("milestone", id="M2", stretch="false")
        self.assertEqual(found.status, "PASS")
        rm = parse_roadmap(self.source_text())
        self.assertEqual(len(rm.plan_items()), 4)
        self.assertEqual(len(rm.stretch_items()), 1)  # loose-stretch only

    def test_bad_stretch_value_is_a_problem(self):
        rm = parse_roadmap(
            "milestones:\n  M1: X\n\nitems:\n  - id: a\n    title: A\n"
            "    milestone: M1\n    stretch: maybe\n"
        )
        self.assertTrue(
            any("`stretch:` is 'maybe'" in p for p in roadmap_problems(rm))
        )


# ---------------------------------------------------------------------------
# v3 (#134): deadlines and pace. The clock is pinned by passing
# `today` explicitly — pace_lines / roadmap_doc take it as an
# argument, and build_roadmap threads an opts["today"] seam — so
# no test depends on the wall clock.
# ---------------------------------------------------------------------------

from datetime import date  # noqa: E402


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
# v3 (#134): the drift read in pillar mode — the label convention
# follows the mode (pillar:<id>), through the same read.
# ---------------------------------------------------------------------------

PILLAR_ISSUES_SOURCE = """\
mode: pillars

pillars:
  P1: Core

items:
  - id: claimed-piece
    title: Claimed piece
    pillar: P1
    issue: 11
    status: in-progress
"""


class PillarDriftReadTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", PILLAR_ISSUES_SOURCE)

    def test_pillar_labels_reconcile(self):
        gh = FakeGh(
            labelled={
                "pillar:P1": [gh_issue(11, "OPEN", ["pillar:P1"], "Claimed")]
            }
        )
        found = self.run_issues(gh)
        self.assertEqual(found.status, "PASS")
        # The drift read also runs one unfiltered taxonomy sweep
        # (#465) — a call with no --label at all; the labelled
        # reads are the ones this assertion is about.
        labels = {
            call[call.index("--label") + 1]
            for call in gh.calls if "--label" in call
        }
        self.assertEqual(labels, {"pillar:P1"})

    def test_unclaimed_pillar_label_drifts(self):
        gh = FakeGh(
            labelled={
                "pillar:P1": [
                    gh_issue(11, "OPEN", ["pillar:P1"], "Claimed"),
                    gh_issue(99, "OPEN", ["pillar:P1"], "Stray"),
                ]
            }
        )
        found = self.run_issues(gh)
        self.assertEqual(found.status, "FAIL")
        self.assertIn(
            "issue #99 (Stray) carries pillar:P1", "\n".join(found.lines)
        )


# ---------------------------------------------------------------------------
# #144: `sync` — the bridge that pulls GitHub state into the
# source: status pull, holding-pen import, reopen conflicts,
# dry-run, idempotence. Same fixture seams as the drift read
# (_gh / _gh_on_path); no test touches the network, and sync's
# only writes are to the local source.
# ---------------------------------------------------------------------------

class SyncTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", ISSUES_SOURCE)

    def test_clean_universe_changes_nothing(self):
        before = self.source_text()
        found = self.run_sync(clean_gh())
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["changed"], 0)
        self.assertIn("already in sync", found.lines[0])
        self.assertEqual(self.source_text(), before)

    def test_sync_only_reads_github(self):
        gh = clean_gh()
        self.run_sync(gh)
        self.assertTrue(gh.calls)
        for call in gh.calls:
            self.assertIn(call[:2], [("issue", "list"), ("issue", "view")])

    def test_closed_issue_pulls_item_to_done(self):
        gh = clean_gh()
        gh.labelled["milestone:M1"][0] = gh_issue(
            11, "CLOSED", ["milestone:M1"], "Claimed"
        )
        found = self.run_sync(gh)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["pulled"], 1)
        self.assertEqual(found.fields["changed"], 1)
        self.assertIn(
            "item claimed-piece: status in-progress -> done "
            "(issue #11 is closed)",
            "\n".join(found.lines),
        )
        rm = parse_roadmap(self.source_text())
        self.assertEqual(rm.item_by_id("claimed-piece").status, "done")
        # The comment discipline: only the status line moved.
        self.assertIn("milestone: M1\n    issue: 11\n    status: done",
                      self.source_text())

    def test_unclaimed_open_issue_imports_into_the_pen(self):
        gh = clean_gh()
        gh.labelled["milestone:M1"].append(
            gh_issue(99, "OPEN", ["milestone:M1"], "Stray piece")
        )
        found = self.run_sync(gh)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["imported"], 1)
        text = "\n".join(found.lines)
        self.assertIn("issue #99 (Stray piece) imported into the holding pen",
                      text)
        self.assertIn("suggested assignment: milestone M1 (label milestone:M1)",
                      text)
        rm = parse_roadmap(self.source_text())
        item = rm.item_by_id("stray-piece")
        self.assertIsNotNone(item)
        self.assertEqual(item.issue, "99")
        self.assertEqual(item.status, "planned")
        self.assertEqual(rm.group_id_of(item), "")

    def test_unclaimed_closed_issue_imports_as_done(self):
        gh = clean_gh()
        gh.labelled["milestone:M2"] = [
            gh_issue(98, "CLOSED", ["milestone:M2"], "Finished stray")
        ]
        found = self.run_sync(gh)
        self.assertEqual(found.status, "PASS")
        rm = parse_roadmap(self.source_text())
        item = rm.item_by_id("finished-stray")
        self.assertIsNotNone(item)
        self.assertEqual(item.status, "done")
        self.assertEqual(rm.group_id_of(item), "")

    def test_import_for_an_undeclared_group_still_lands_in_the_pen(self):
        gh = clean_gh()
        gh.labelled["milestone:M1"].append(
            gh_issue(97, "OPEN", ["milestone:M1", "milestone:M9"], "Far future")
        )
        found = self.run_sync(gh)
        self.assertEqual(found.status, "PASS")
        self.assertIn(
            "carries milestone:M9, a milestone the roadmap does not declare",
            "\n".join(found.lines),
        )
        rm = parse_roadmap(self.source_text())
        self.assertIsNotNone(rm.item_by_id("far-future"))

    def test_import_ids_disambiguate_and_fall_back(self):
        gh = clean_gh()
        gh.labelled["milestone:M1"].append(
            gh_issue(99, "OPEN", ["milestone:M1"], "Stray")
        )
        gh.labelled["milestone:M2"] = [
            gh_issue(100, "OPEN", ["milestone:M2"], "Stray")
        ]
        gh.labelled["milestone:M1"].append(
            gh_issue(101, "OPEN", ["milestone:M1"], "!!!")
        )
        found = self.run_sync(gh)
        self.assertEqual(found.status, "PASS")
        rm = parse_roadmap(self.source_text())
        self.assertEqual(rm.item_by_id("stray").issue, "99")
        self.assertEqual(rm.item_by_id("stray-100").issue, "100")
        self.assertEqual(rm.item_by_id("issue-101").issue, "101")

    def test_open_issue_under_done_item_is_a_conflict_not_a_flip(self):
        gh = clean_gh()
        gh.labelled["milestone:M1"][1] = gh_issue(
            12, "OPEN", ["milestone:M1"], "Done"
        )
        before = self.source_text()
        found = self.run_sync(gh)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["conflicts"], 1)
        self.assertEqual(found.fields["changed"], 0)
        self.assertIn(
            "item done-piece is done but issue #12 is open",
            "\n".join(found.lines),
        )
        self.assertEqual(self.source_text(), before)

    def test_unreadable_named_issue_is_a_conflict_and_changes_nothing(self):
        gh = clean_gh()
        gh.views = {}
        before = self.source_text()
        found = self.run_sync(gh)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["conflicts"], 1)
        self.assertIn(
            "item pen-piece names issue #13, which could not be read",
            "\n".join(found.lines),
        )
        self.assertEqual(self.source_text(), before)

    def test_dry_run_reports_and_writes_nothing(self):
        gh = clean_gh()
        gh.labelled["milestone:M1"][0] = gh_issue(
            11, "CLOSED", ["milestone:M1"], "Claimed"
        )
        gh.labelled["milestone:M1"].append(
            gh_issue(99, "OPEN", ["milestone:M1"], "Stray piece")
        )
        before = self.source_text()
        found = self.run_sync(gh, dry_run=True)
        self.assertEqual(found.status, "PASS")
        self.assertTrue(found.fields["dry_run"])
        self.assertEqual(found.fields["changed"], 2)
        self.assertIn("would be made (nothing was written)", found.lines[0])
        self.assertEqual(self.source_text(), before)

    def test_second_run_is_a_no_op(self):
        gh = clean_gh()
        gh.labelled["milestone:M1"][0] = gh_issue(
            11, "CLOSED", ["milestone:M1"], "Claimed"
        )
        gh.labelled["milestone:M1"].append(
            gh_issue(99, "OPEN", ["milestone:M1"], "Stray piece")
        )
        first = self.run_sync(gh)
        self.assertEqual(first.fields["changed"], 2)
        after_first = self.source_text()
        second = self.run_sync(gh)
        self.assertEqual(second.status, "PASS")
        self.assertEqual(second.fields["changed"], 0)
        self.assertIn("already in sync", second.lines[0])
        self.assertEqual(self.source_text(), after_first)

    def test_missing_gh_degrades_and_writes_nothing(self):
        before = self.source_text()
        with mock.patch.object(board_read_mod, "_gh_on_path", lambda: False):
            found = self.roadmap("sync", repo="Owner/Repo")
        self.assertEqual(found.status, "INFO")
        self.assertIn("not on PATH", found.lines[0])
        self.assertIn("nothing was written", found.lines[0])
        self.assertEqual(self.source_text(), before)

    def test_failed_read_degrades_and_writes_nothing(self):
        before = self.source_text()
        found = self.run_sync(FakeGh(fail_lists=True))
        self.assertEqual(found.status, "INFO")
        self.assertIn("could not read issues from Owner/Repo", found.lines[0])
        self.assertIn("nothing was written", found.lines[0])
        self.assertEqual(self.source_text(), before)

    def test_empty_universe_is_info_and_writes_nothing(self):
        self.write(
            "design/roadmap.yaml",
            "milestones:\n  M1: Core\n\nitems:\n"
            "  - id: plain\n    title: Plain\n    milestone: M1\n",
        )
        before = self.source_text()
        found = self.run_sync(FakeGh())
        self.assertEqual(found.status, "INFO")
        self.assertIn("nothing to pull", found.lines[0])
        self.assertEqual(self.source_text(), before)

    def test_no_origin_and_no_repo_is_info(self):
        before = self.source_text()
        with mock.patch.object(
            board_read_mod, "_git", lambda root, *a: (1, "", "")
        ):
            found = self.roadmap("sync")
        self.assertEqual(found.status, "INFO")
        self.assertIn("pass --repo owner/name", found.lines[0])
        self.assertEqual(self.source_text(), before)


class PillarSyncTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", PILLAR_ISSUES_SOURCE)

    def test_pillar_labels_drive_sync(self):
        gh = FakeGh(
            labelled={
                "pillar:P1": [
                    gh_issue(11, "CLOSED", ["pillar:P1"], "Claimed"),
                    gh_issue(99, "OPEN", ["pillar:P1"], "New pillar work"),
                ]
            }
        )
        found = self.run_sync(gh)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["pulled"], 1)
        self.assertEqual(found.fields["imported"], 1)
        self.assertIn(
            "suggested assignment: pillar P1 (label pillar:P1)",
            "\n".join(found.lines),
        )
        labels = {call[call.index("--label") + 1] for call in gh.calls}
        self.assertEqual(labels, {"pillar:P1"})
        rm = parse_roadmap(self.source_text())
        self.assertEqual(rm.item_by_id("claimed-piece").status, "done")
        item = rm.item_by_id("new-pillar-work")
        self.assertIsNotNone(item)
        self.assertEqual(rm.group_id_of(item), "")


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


class IssueCliTests(CliDispatchTests):
    def test_issue_flags_and_drift_read_via_cli(self):
        base = ["doc", "roadmap"]
        code, out = self.run_cli(base + ["init", "--root", str(self.root)])
        self.assertEqual(code, 0, out)
        code, out = self.run_cli(
            base + ["milestone", "--root", str(self.root),
                    "--id", "M1", "--title", "Core"]
        )
        self.assertEqual(code, 0, out)
        code, out = self.run_cli(
            base + ["add", "--root", str(self.root), "--id", "first",
                    "--title", "First", "--milestone", "M1", "--issue", "5"]
        )
        self.assertEqual(code, 0, out)
        gh = FakeGh(
            labelled={"milestone:M1": [gh_issue(5, "OPEN", ["milestone:M1"])]}
        )
        with mock.patch.object(found_mod, "_gh", gh), mock.patch.object(
            board_read_mod, "_gh_on_path", lambda: True
        ):
            code, out = self.run_cli(
                base + ["issues", "--root", str(self.root),
                        "--repo", "Owner/Repo"]
            )
        self.assertEqual(code, 0, out)
        self.assertIn("RESULT PASS", out)


class SyncCliTests(CliDispatchTests):
    def test_sync_and_dry_run_via_cli(self):
        base = ["doc", "roadmap"]
        code, out = self.run_cli(base + ["init", "--root", str(self.root)])
        self.assertEqual(code, 0, out)
        code, out = self.run_cli(
            base + ["milestone", "--root", str(self.root),
                    "--id", "M1", "--title", "Core"]
        )
        self.assertEqual(code, 0, out)
        code, out = self.run_cli(
            base + ["add", "--root", str(self.root), "--id", "first",
                    "--title", "First", "--milestone", "M1", "--issue", "5"]
        )
        self.assertEqual(code, 0, out)
        gh = FakeGh(
            labelled={
                "milestone:M1": [
                    gh_issue(5, "CLOSED", ["milestone:M1"], "First")
                ]
            }
        )
        with mock.patch.object(found_mod, "_gh", gh), mock.patch.object(
            board_read_mod, "_gh_on_path", lambda: True
        ):
            code, out = self.run_cli(
                base + ["sync", "--dry-run", "--root", str(self.root),
                        "--repo", "Owner/Repo"]
            )
            self.assertEqual(code, 0, out)
            self.assertIn("RESULT PASS", out)
            self.assertIn("would be made", out)
            self.assertEqual(
                parse_roadmap(self.source_text()).item_by_id("first").status,
                "planned",
            )
            code, out = self.run_cli(
                base + ["sync", "--root", str(self.root),
                        "--repo", "Owner/Repo"]
            )
        self.assertEqual(code, 0, out)
        self.assertIn("written to design/roadmap.yaml", out)
        self.assertEqual(
            parse_roadmap(self.source_text()).item_by_id("first").status,
            "done",
        )


# ---------------------------------------------------------------------------
# #260: derivation — a cited item's state is computed from its
# issues' live states at generation time (list / show / render /
# check); the stored status is the offline fallback, and a manual
# item's declared state. The gh side is the same FakeGh seam as
# the drift read's tests.
# ---------------------------------------------------------------------------

DERIVE_SOURCE = """\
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
"""


def derive_gh():
    """The board for DERIVE_SOURCE: #11 closed (landed-piece
    derives done), #12 closed + #13 open (half-piece derives
    in-progress), #14 open (open-piece derives planned)."""
    return FakeGh(
        labelled={"milestone:M1": []},
        views={
            11: gh_issue(11, "CLOSED", [], "Landed"),
            12: gh_issue(12, "CLOSED", [], "Half A"),
            13: gh_issue(13, "OPEN", [], "Half B"),
            14: gh_issue(14, "OPEN", [], "Open"),
        },
    )


class DerivationUnitTests(unittest.TestCase):
    def test_derived_status_rules(self):
        self.assertEqual(
            roadmap_mod._derived_status(["CLOSED", "CLOSED"]), "done"
        )
        self.assertEqual(
            roadmap_mod._derived_status(["CLOSED", "OPEN"]), "in-progress"
        )
        self.assertEqual(roadmap_mod._derived_status(["OPEN"]), "planned")
        self.assertEqual(roadmap_mod._derived_status(["CLOSED"]), "done")

    def test_multi_issue_field_parses_to_numbers(self):
        rm = parse_roadmap(DERIVE_SOURCE)
        self.assertEqual(rm.item_by_id("half-piece").issues, [12, 13])
        self.assertEqual(rm.item_by_id("landed-piece").issues, [11])
        self.assertEqual(rm.item_by_id("hand-piece").issues, [])
        self.assertIn("kept by hand", rm.item_by_id("hand-piece").manual)

    def test_bad_issue_list_is_a_problem(self):
        rm = parse_roadmap(
            "milestones:\n  M1: X\n\nitems:\n  - id: a\n    title: A\n"
            "    milestone: M1\n    issue: 12, x\n"
        )
        problems = roadmap_problems(rm)
        self.assertTrue(any("`issue:` is '12, x'" in p for p in problems),
                        problems)

    def test_citation_problems_cover_the_shapes(self):
        rm = parse_roadmap(
            "milestones:\n  M1: X\n\nitems:\n"
            "  - id: bare\n    title: Bare\n    milestone: M1\n"
            "  - id: both\n    title: Both\n    milestone: M1\n"
            "    issue: 7\n    manual: a reason\n"
            "  - id: reasonless\n    title: Reasonless\n"
            "    milestone: M1\n    manual:\n"
            "  - id: fine\n    title: Fine\n    milestone: M1\n"
            "    manual: kept by hand, stated\n"
        )
        problems = roadmap_mod.citation_problems(rm)
        joined = "\n".join(problems)
        self.assertIn("item bare cites no issue", joined)
        self.assertIn("item both cites issue(s) and is marked", joined)
        self.assertIn("item reasonless is marked `manual:` with no reason",
                      joined)
        self.assertNotIn("item fine", joined)


class DerivationSurfaceTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", DERIVE_SOURCE)
        self.write("README.md", README)

    def run_action(self, action, gh, **opts):
        opts.setdefault("repo", "Owner/Repo")
        with mock.patch.object(found_mod, "_gh", gh), mock.patch.object(
            board_read_mod, "_gh_on_path", lambda: True
        ):
            return self.roadmap(action, **opts)

    def test_render_carries_derived_state(self):
        found = self.run_action("render", derive_gh())
        self.assertEqual(found.status, "PASS")
        self.assertTrue(
            any("state derived live from GitHub issues" in ln
                and "landed-piece" in ln and "open-piece" in ln
                for ln in found.lines),
            found.lines,
        )
        doc = (self.root / "ROADMAP.md").read_text(encoding="utf-8")
        completed = doc.split("## Completed", 1)[1]
        self.assertIn("**Landed piece**", completed)
        self.assertNotIn("**Open piece**", completed)
        remains = doc.split("## What remains", 1)[1].split("## Completed")[0]
        self.assertIn("**Open piece**", remains)
        self.assertIn("**Half piece**", remains)

    def test_list_derives_and_names_the_changes(self):
        found = self.run_action("list", derive_gh())
        self.assertEqual(found.status, "PASS")
        text = "\n".join(found.lines)
        self.assertIn("M1 — Core: 1 of 4 done (In Progress)", text)
        self.assertIn(
            "open: half-piece — Half piece (in-progress) — #12, 13", text
        )
        self.assertIn(
            "open: open-piece — Open piece (planned) — #14", text
        )
        self.assertNotIn("open: landed-piece", text)
        self.assertIn(
            "state derived live from GitHub issues: 3 item(s) differ "
            "from the source's stored status "
            "(landed-piece, half-piece, open-piece)",
            text,
        )
        # The stored source is untouched by a read: derivation is
        # computed at generation, never written back.
        self.assertEqual(
            parse_roadmap(self.source_text())
            .item_by_id("landed-piece").status,
            "planned",
        )

    def test_check_passes_on_derived_artefacts(self):
        self.run_action("render", derive_gh())
        found = self.run_action("check", derive_gh())
        self.assertEqual(found.status, "PASS")
        self.assertTrue(
            any("state derived live" in ln for ln in found.lines),
            found.lines,
        )
        self.assertEqual(found.fields["done"], 1)
        self.assertEqual(found.fields["items"], 4)

    def test_check_passes_on_stored_state_artefacts_with_notes(self):
        # Render with the board unreachable: the artefacts carry
        # the stored fallback (open-piece done, landed-piece open).
        with mock.patch.object(board_read_mod, "_gh_on_path", lambda: False):
            rendered = self.roadmap("render", repo="Owner/Repo")
        self.assertEqual(rendered.status, "PASS")
        self.assertTrue(
            any("UNMEASURED" in ln for ln in rendered.lines),
            rendered.lines,
        )
        # Check with the board live: the artefacts disagree with
        # the DERIVED state. Since #733 that is a regeneration
        # note on the live judge's basis, not a failure — the
        # surfaces agree with the source as stored, so even the
        # landing regeneration leaves them standing; the lag is
        # the stored statuses'.
        found = self.run_action("check", derive_gh())
        self.assertEqual(found.status, "PASS")
        self.assertTrue(
            any(
                "ROADMAP.md is behind the board's derived state" in ln
                for ln in found.lines
            ),
            found.lines,
        )
        self.assertTrue(
            any("no hand-render is owed" in ln for ln in found.lines),
            found.lines,
        )

    def test_check_names_board_movement_as_the_note_cause(self):
        # #563, re-grounded by #733: artefacts rendered from
        # the source as stored, then the board moves (here it
        # simply becomes readable, with states the stored
        # fallback disagrees with). The surfaces still agree
        # with the source as stored, so the regeneration note
        # names the board as the cause — the branch did
        # nothing wrong, and no merge or re-render is
        # prescribed: the note names the stored statuses as
        # the lag and the sync bridge as its remedy.
        with mock.patch.object(board_read_mod, "_gh_on_path", lambda: False):
            self.roadmap("render", repo="Owner/Repo")
        found = self.run_action("check", derive_gh())
        self.assertEqual(found.status, "PASS")
        joined = "\n".join(found.lines)
        self.assertIn(
            "ROADMAP.md is behind the board's derived state",
            joined,
        )
        self.assertIn("the board moved since the render", joined)
        self.assertIn("the lag is the stored statuses'", joined)
        self.assertIn("render --sync-stored", joined)
        self.assertNotIn("merge the base branch in", joined)
        self.assertNotIn("rebase", joined)
        self.assertNotIn("this change's own source edits", joined)

    def test_check_names_own_source_change_as_the_note_cause(self):
        # #563, re-grounded by #733: render live, then the
        # branch's own source moves (an item's title — carried
        # by the source under both the stored and the derived
        # render). The surfaces now disagree with the source
        # itself, so the regeneration note names the change
        # as the cause — and the landing regeneration, not
        # this change, refreshes them.
        self.run_action("render", derive_gh())
        self.write(
            "design/roadmap.yaml",
            DERIVE_SOURCE.replace(
                "title: Open piece", "title: Open piece renamed"
            ),
        )
        found = self.run_action("check", derive_gh())
        self.assertEqual(found.status, "PASS")
        joined = "\n".join(found.lines)
        self.assertIn(
            "ROADMAP.md is behind the source as stored — "
            "this change's own source edits left it behind",
            joined,
        )
        self.assertIn("the landing regeneration", joined)
        self.assertNotIn("behind the board's derived state", joined)

    def test_check_offline_note_names_no_cause(self):
        # #563, re-grounded by #733: with the board unreadable
        # the two causes cannot be told apart, so the
        # regeneration note stays plain and states its
        # basis — source-state, UNMEASURED against the board.
        with mock.patch.object(board_read_mod, "_gh_on_path", lambda: False):
            self.roadmap("render", repo="Owner/Repo")
            doc_path = self.root / "ROADMAP.md"
            doc_path.write_text(
                doc_path.read_text(encoding="utf-8") + "hand edit\n",
                encoding="utf-8",
            )
            found = self.roadmap("check", repo="Owner/Repo")
        self.assertEqual(found.status, "INFO")
        joined = "\n".join(found.lines)
        self.assertIn(
            "ROADMAP.md is behind the source as stored "
            "(source-state, UNMEASURED against the board)",
            joined,
        )
        self.assertNotIn("the board moved since the render", joined)
        self.assertNotIn("this change's own source edits", joined)
        self.assertIn("state NOT derived", joined)
        self.assertIn("UNMEASURED against the board", joined)

    def test_gh_unavailable_degrades_check_to_info(self):
        with mock.patch.object(board_read_mod, "_gh_on_path", lambda: False):
            self.roadmap("render", repo="Owner/Repo")
            found = self.roadmap("check", repo="Owner/Repo")
        self.assertEqual(found.status, "INFO")
        joined = "\n".join(found.lines)
        self.assertIn("roadmap ok:", joined)
        self.assertIn("state NOT derived", joined)
        self.assertIn("not on PATH", joined)
        self.assertIn("UNMEASURED", joined)

    def test_unreadable_cited_issue_degrades_the_whole_derivation(self):
        gh = derive_gh()
        del gh.views[14]  # open-piece's issue does not answer
        with mock.patch.object(board_read_mod, "_gh_on_path", lambda: False):
            self.roadmap("render", repo="Owner/Repo")
        found = self.run_action("check", gh)
        self.assertEqual(found.status, "INFO")
        joined = "\n".join(found.lines)
        self.assertIn("state NOT derived", joined)
        self.assertIn("item open-piece (issue 14)", joined)
        self.assertIn("could not be read", joined)


class RenderStoredSyncTests(TreeCase):
    """#613: a render that publishes derived states over
    disagreeing stored statuses names the divergence on its
    own output — item by item, both states — and
    `render --sync-stored` brings the stored statuses along,
    after which the check passes under BOTH judges: the live
    derivation and the board-blind source-state judge (CI)
    that used to discover the divergence as a stale failure
    (since #733 it reads as a regeneration note at most)."""

    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", DERIVE_SOURCE)
        self.write("README.md", README)

    def run_action(self, action, gh, **opts):
        opts.setdefault("repo", "Owner/Repo")
        with mock.patch.object(found_mod, "_gh", gh), mock.patch.object(
            board_read_mod, "_gh_on_path", lambda: True
        ):
            return self.roadmap(action, **opts)

    def stored_statuses(self):
        rm = parse_roadmap(self.source_text())
        return {it.id: it.status for it in rm.items}

    def test_render_names_each_divergence_with_both_states(self):
        found = self.run_action("render", derive_gh())
        self.assertEqual(found.status, "PASS")
        joined = "\n".join(found.lines)
        self.assertIn("this render leaves 3 stored status(es) behind",
                      joined)
        self.assertIn(
            "- item landed-piece: stored 'planned' -> derived 'done'",
            joined,
        )
        self.assertIn(
            "- item half-piece: stored 'planned' -> derived "
            "'in-progress'",
            joined,
        )
        self.assertIn(
            "- item open-piece: stored 'done' -> derived 'planned'",
            joined,
        )
        self.assertIn("render --sync-stored", joined)
        # A plain render writes no stored status: the warning is
        # the whole intervention, the source stands as stored.
        self.assertEqual(
            self.stored_statuses(),
            {
                "landed-piece": "planned",
                "half-piece": "planned",
                "open-piece": "done",
                "hand-piece": "in-progress",
            },
        )

    def test_render_sync_stored_closes_the_divergence(self):
        found = self.run_action("render", derive_gh(), sync_stored=True)
        self.assertEqual(found.status, "PASS")
        joined = "\n".join(found.lines)
        self.assertIn("stored statuses brought along with the render",
                      joined)
        self.assertIn(
            "- item landed-piece: status planned -> done", joined
        )
        self.assertIn(
            "- item half-piece: status planned -> in-progress", joined
        )
        self.assertIn(
            "- item open-piece: status done -> planned", joined
        )
        self.assertEqual(
            self.stored_statuses(),
            {
                "landed-piece": "done",
                "half-piece": "in-progress",
                "open-piece": "planned",
                "hand-piece": "in-progress",
            },
        )
        # The live judge passes on the rendered tree...
        checked = self.run_action("check", derive_gh())
        self.assertEqual(checked.status, "PASS")
        self.assertEqual(checked.fields["problems"], 0)
        # ...and so does the board-blind judge: the check with
        # no board to read compares the surfaces against the
        # stored statuses and finds them in agreement (INFO for
        # the unmeasured derivation, zero problems) — the stale
        # failure this issue records cannot occur.
        with mock.patch.object(board_read_mod, "_gh_on_path", lambda: False):
            offline = self.roadmap("check", repo="Owner/Repo")
        self.assertEqual(offline.status, "INFO")
        self.assertEqual(offline.fields["problems"], 0)
        self.assertTrue(
            any("roadmap ok:" in ln for ln in offline.lines),
            offline.lines,
        )

    def test_render_sync_stored_offline_brings_nothing_and_names_it(self):
        before = self.source_text()
        with mock.patch.object(board_read_mod, "_gh_on_path", lambda: False):
            found = self.roadmap(
                "render", repo="Owner/Repo", sync_stored=True
            )
        self.assertEqual(found.status, "PASS")
        joined = "\n".join(found.lines)
        self.assertIn(
            "--sync-stored brought nothing along: the board could "
            "not be read",
            joined,
        )
        self.assertEqual(self.source_text(), before)

    def test_render_sync_stored_without_divergence_names_agreement(self):
        agreeing = FakeGh(
            labelled={"milestone:M1": []},
            views={
                11: gh_issue(11, "OPEN", [], "Landed"),
                12: gh_issue(12, "OPEN", [], "Half A"),
                13: gh_issue(13, "OPEN", [], "Half B"),
                14: gh_issue(14, "CLOSED", [], "Open"),
            },
        )
        before = self.source_text()
        found = self.run_action("render", agreeing, sync_stored=True)
        self.assertEqual(found.status, "PASS")
        joined = "\n".join(found.lines)
        self.assertIn(
            "--sync-stored had nothing to bring along", joined
        )
        self.assertEqual(self.source_text(), before)

    def test_render_sync_stored_inserts_a_missing_status_line(self):
        self.write(
            "design/roadmap.yaml",
            "milestones:\n  M1: Core\n\nitems:\n"
            "  - id: bare-piece\n    title: Bare piece\n"
            "    milestone: M1\n    issue: 31\n",
        )
        gh = FakeGh(
            labelled={"milestone:M1": []},
            views={31: gh_issue(31, "CLOSED", [], "Bare")},
        )
        found = self.run_action("render", gh, sync_stored=True)
        self.assertEqual(found.status, "PASS")
        self.assertIn(
            "- item bare-piece: status planned -> done",
            "\n".join(found.lines),
        )
        self.assertEqual(
            parse_roadmap(self.source_text())
            .item_by_id("bare-piece").status,
            "done",
        )
        self.assertIn("    status: done", self.source_text())


# ---------------------------------------------------------------------------
# #757: a stated state ahead of a single open issue — the
# `ahead:` mark names the evidence a cited item's stored status
# rests on when it stands ahead of the state its issues derive;
# derivation honors it as the item's state and names it apart
# from the board-moved divergence. `done` stays the board's
# word alone.
# ---------------------------------------------------------------------------

AHEAD_SOURCE = """\
milestones:
  M1: Core

items:
  - id: programme-piece
    title: Programme piece
    milestone: M1
    issue: 21
    ahead: >-
      two of the three batches stand landed; the issue
      closes when the last batch lands
    status: in-progress
  - id: twin-piece
    title: Twin piece
    milestone: M1
    issue: 22
    status: in-progress
  - id: done-piece
    title: Done piece
    milestone: M1
    issue: 23
    ahead: finished in every respect but the paperwork
    status: done
  - id: caught-piece
    title: Caught piece
    milestone: M1
    issue: 24
    ahead: stated while the work was in flight
    status: in-progress
"""

DERIVED_SOURCE = """\
milestones:
  M1: Core

items:
  - id: programme-piece
    title: Programme piece
    milestone: M1
    issue: 21
    ahead: >-
      two of the three batches stand landed; the issue
      closes when the last batch lands
    status: in-progress
"""


def ahead_gh():
    """The board for AHEAD_SOURCE: #21, #22 and #23 open,
    #24 closed. programme-piece's issue derives planned
    against its stated in-progress; twin-piece is the
    same shape with no mark; done-piece claims done over an
    open issue; caught-piece's board has caught up with it."""
    return FakeGh(
        labelled={"milestone:M1": []},
        views={
            21: gh_issue(21, "OPEN", [], "Programme"),
            22: gh_issue(22, "OPEN", [], "Twin"),
            23: gh_issue(23, "OPEN", [], "Done"),
            24: gh_issue(24, "CLOSED", [], "Caught"),
        },
    )


class DerivedUnitTests(unittest.TestCase):
    def test_the_predicate_honors_only_a_standing_lead(self):
        def mark(status, board, text="the evidence"):
            it = Item(fields={
                "status": status, "ahead": text, "issue": "21",
            })
            return roadmap_mod._derived(it, board)

        self.assertTrue(mark("in-progress", "planned"))
        self.assertTrue(mark("pending-verification", "in-progress"))
        self.assertTrue(mark("pending-verification", "planned"))
        # No lead, no honor: equal states and a board ahead of
        # the stored status derive as usual.
        self.assertFalse(mark("in-progress", "in-progress"))
        self.assertFalse(mark("in-progress", "done"))
        self.assertFalse(mark("planned", "planned"))
        # Done is the board's word alone, mark or no mark.
        self.assertFalse(mark("done", "planned"))
        self.assertFalse(mark("done", "in-progress"))
        # A mark with no text states nothing.
        self.assertFalse(mark("in-progress", "planned", text="  "))

    def test_citation_problems_cover_the_ahead_shapes(self):
        rm = parse_roadmap(
            "milestones:\n  M1: X\n\nitems:\n"
            "  - id: empty\n    title: Empty\n    milestone: M1\n"
            "    issue: 7\n    ahead:\n"
            "  - id: unmoored\n    title: Unmoored\n"
            "    milestone: M1\n    manual: kept by hand\n"
            "    ahead: evidence with nothing to stand ahead of\n"
            "  - id: fine\n    title: Fine\n    milestone: M1\n"
            "    issue: 9\n    ahead: the evidence, named\n"
        )
        problems = roadmap_mod.citation_problems(rm)
        joined = "\n".join(problems)
        self.assertIn(
            "item empty is marked `ahead:` with no stated evidence",
            joined,
        )
        self.assertIn(
            "item unmoored is marked `ahead:` but cites no issue",
            joined,
        )
        self.assertNotIn("item fine", joined)


class DerivedStateTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", AHEAD_SOURCE)
        self.write("README.md", README)

    def run_action(self, action, gh, **opts):
        opts.setdefault("repo", "Owner/Repo")
        with mock.patch.object(found_mod, "_gh", gh), mock.patch.object(
            board_read_mod, "_gh_on_path", lambda: True
        ):
            return self.roadmap(action, **opts)

    def stored(self, iid):
        return parse_roadmap(self.source_text()).item_by_id(iid)

    def test_list_honors_the_derived_state(self):
        found = self.run_action("list", ahead_gh())
        self.assertEqual(found.status, "PASS")
        text = "\n".join(found.lines)
        # The stated item carries its stored state; its
        # unmarked twin derives planned from the same board.
        self.assertIn(
            "open: programme-piece — Programme piece "
            "(in-progress) — #21",
            text,
        )
        self.assertIn(
            "open: twin-piece — Twin piece (planned) — #22", text
        )
        # Done over an open issue is not the mark's to settle:
        # done-piece derives planned like any cited item.
        self.assertIn(
            "open: done-piece — Done piece (planned) — #23", text
        )
        self.assertIn(
            "state derived live from GitHub issues: 3 item(s) "
            "differ from the source's stored status "
            "(twin-piece, done-piece, caught-piece); 1 item(s) "
            "stand ahead of the board's derivation on their "
            "`ahead:` stated evidence (programme-piece)",
            text,
        )
        # A read never writes: the source stands as stored.
        self.assertEqual(self.stored("programme-piece").status,
                         "in-progress")
        self.assertEqual(self.stored("twin-piece").status,
                         "in-progress")

    def test_check_passes_both_modes_with_the_derived_states_printed(self):
        self.write("design/roadmap.yaml", DERIVED_SOURCE)
        rendered = self.run_action("render", ahead_gh())
        self.assertEqual(rendered.status, "PASS")
        joined = "\n".join(rendered.lines)
        self.assertIn(
            "this render carries 1 stated state(s) "
            "standing ahead of the board",
            joined,
        )
        self.assertIn(
            "- item programme-piece: stored 'in-progress' "
            "stands ahead of the board's derived 'planned' on "
            "its stated evidence: two of the three batches stand "
            "landed; the issue closes when the last batch lands",
            joined,
        )
        doc = (self.root / "ROADMAP.md").read_text(encoding="utf-8")
        remains = doc.split("## What remains", 1)[1]
        self.assertIn("**Programme piece**", remains)
        # The live judge: PASS, the stated evidence printed, the
        # item counted as started (not done, not planned).
        found = self.run_action(
            "check", FakeGh(
                labelled={"milestone:M1": []},
                views={21: gh_issue(21, "OPEN", [], "Programme")},
            )
        )
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["problems"], 0)
        self.assertEqual(found.fields["derived"], 1)
        self.assertEqual(found.fields["done"], 0)
        joined = "\n".join(found.lines)
        self.assertIn(
            "1 stated state(s) stand ahead of the board "
            "on their stated evidence (standing, named, not a "
            "defect):",
            joined,
        )
        self.assertIn(
            "- item programme-piece: stored 'in-progress' "
            "stands ahead of the board's derived 'planned'",
            joined,
        )
        # The board-blind judge (CI's): the surfaces carry the
        # stored status the derivation honors, so nothing is
        # behind on its basis either — zero problems, the
        # standing INFO of an unmeasured derivation.
        with mock.patch.object(board_read_mod, "_gh_on_path",
                               lambda: False):
            offline = self.roadmap("check", repo="Owner/Repo")
        self.assertEqual(offline.status, "INFO")
        self.assertEqual(offline.fields["problems"], 0)
        self.assertFalse(
            any("is behind" in ln for ln in offline.lines),
            offline.lines,
        )

    def test_sync_stored_never_moves_a_derived_state(self):
        found = self.run_action(
            "render", ahead_gh(), sync_stored=True
        )
        self.assertEqual(found.status, "PASS")
        joined = "\n".join(found.lines)
        # The unmarked divergences sync as always...
        self.assertIn(
            "- item twin-piece: status in-progress -> planned",
            joined,
        )
        self.assertIn(
            "- item done-piece: status done -> planned", joined
        )
        self.assertIn(
            "- item caught-piece: status in-progress -> done",
            joined,
        )
        # ...the stated item is not among them, and its
        # mark and stored status both stand afterwards.
        self.assertNotIn("- item programme-piece: status", joined)
        self.assertEqual(self.stored("programme-piece").status,
                         "in-progress")
        self.assertIn(
            "two of the three batches",
            self.stored("programme-piece").ahead,
        )
        self.assertEqual(self.stored("twin-piece").status, "planned")
        self.assertEqual(self.stored("done-piece").status, "planned")
        self.assertEqual(self.stored("caught-piece").status, "done")

    def test_show_prints_the_stated_evidence(self):
        shown = self.run_action("show", ahead_gh(),
                                id="programme-piece")
        self.assertEqual(shown.status, "PASS")
        self.assertTrue(
            any(ln.startswith("ahead: two of the three batches")
                for ln in shown.lines),
            shown.lines,
        )

    def test_set_and_add_carry_the_mark(self):
        set_found = self.roadmap(
            "set", id="twin-piece",
            ahead="the twin's evidence, named late",
        )
        self.assertEqual(set_found.status, "PASS")
        self.assertEqual(
            self.stored("twin-piece").ahead,
            "the twin's evidence, named late",
        )
        cleared = self.roadmap("set", id="twin-piece", ahead="")
        self.assertEqual(cleared.status, "PASS")
        self.assertEqual(self.stored("twin-piece").ahead, "")
        added = self.roadmap(
            "add", id="late-piece", title="Late piece",
            milestone="M1", issue="31",
            ahead="named at adoption",
        )
        self.assertEqual(added.status, "PASS")
        self.assertEqual(
            self.stored("late-piece").ahead, "named at adoption"
        )


class CitationCheckTests(TreeCase):
    def test_no_issue_no_manual_fails_check(self):
        self.write(
            "design/roadmap.yaml",
            "milestones:\n  M1: Core\n\nitems:\n"
            "  - id: bare\n    title: Bare\n    milestone: M1\n",
        )
        found = self.roadmap("check")
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any("item bare cites no issue and is not marked `manual:`"
                in ln for ln in found.lines),
            found.lines,
        )

    def test_manual_with_reason_passes_and_keeps_its_state(self):
        self.write(
            "design/roadmap.yaml",
            "milestones:\n  M1: Core\n\nitems:\n"
            "  - id: hand\n    title: Hand\n    milestone: M1\n"
            "    manual: kept by hand — no board for this tree\n"
            "    status: in-progress\n",
        )
        self.write("README.md", README)
        self.assertEqual(self.roadmap("render").status, "PASS")
        found = self.roadmap("check")
        self.assertEqual(found.status, "PASS")
        listed = self.roadmap("list")
        self.assertIn(
            "open: hand — Hand (in-progress)", "\n".join(listed.lines)
        )
        shown = self.roadmap("show", id="hand")
        self.assertIn(
            "manual: kept by hand — no board for this tree", shown.lines
        )
        # No citation anywhere: no derivation note is owed.
        self.assertFalse(
            any("derived" in ln for ln in found.lines), found.lines
        )

    def test_set_manual_marks_then_clears(self):
        self.write(
            "design/roadmap.yaml",
            "milestones:\n  M1: Core\n\nitems:\n"
            "  - id: bare\n    title: Bare\n    milestone: M1\n",
        )
        self.assertEqual(self.roadmap("check").status, "FAIL")
        found = self.roadmap(
            "set", id="bare", manual="kept by hand — no board"
        )
        self.assertEqual(found.status, "PASS")
        self.assertIn("manual: >-", self.source_text())
        self.assertIn("kept by hand — no board", self.source_text())
        self.assertEqual(self.roadmap("check").status, "PASS")
        found = self.roadmap("set", id="bare", manual="")
        self.assertEqual(found.status, "PASS")
        self.assertNotIn("manual", self.source_text())
        self.assertEqual(self.roadmap("check").status, "FAIL")

    def test_set_issue_accepts_a_list_and_refuses_repeats(self):
        self.write("design/roadmap.yaml", DERIVE_SOURCE)
        found = self.roadmap("set", id="hand-piece", issue="20, 21")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(
            parse_roadmap(self.source_text())
            .item_by_id("hand-piece").issues,
            [20, 21],
        )
        found = self.roadmap("set", id="hand-piece", issue="22, 22")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("repeats", found.lines[0])
        found = self.roadmap("set", id="hand-piece", issue="11")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("already named by item landed-piece",
                      found.lines[0])


# ---------------------------------------------------------------------------
# "also cites #N" prose citations (#268): DepthDriver's recorded
# convention — model v3's `issue:` field named one issue, so an
# item's further citations stand as an "also cites #N" line in its
# want. Derivation reads the whole citation: a primary issue
# closed with an also-cited issue still open does NOT derive done.
# ---------------------------------------------------------------------------

ALSO_SOURCE = """\
milestones:
  M1: Core

items:
  - id: primary-only
    title: Primary only
    milestone: M1
    issue: 21
    status: planned
  - id: carried-piece
    title: Carried piece
    milestone: M1
    issue: 22
    status: planned
    want: >-
      Issue #22; also cites #23. Carries #24 (the grammar half),
      under #25's own design thread — mentions, not citations.
  - id: discharged-piece
    title: Discharged piece
    milestone: M1
    issue: 26
    status: planned
    want: >-
      Issue #26; also cites #27 and #28.
"""


def also_gh():
    """The board for ALSO_SOURCE: #21 closed; #22 closed with its
    also-cited #23 still OPEN (carried-piece derives in-progress,
    not done — field-only derivation derived done); #26/#27/#28
    all closed (discharged-piece derives done). #24 and #25 are
    prose mentions: no views exist for them, so if the collector
    wrongly read them as citations the read would degrade."""
    return FakeGh(
        labelled={"milestone:M1": []},
        views={
            21: gh_issue(21, "CLOSED", ["milestone:M1"], "Primary"),
            22: gh_issue(22, "CLOSED", ["milestone:M1"], "Carried"),
            23: gh_issue(23, "OPEN", [], "Design thread"),
            26: gh_issue(26, "CLOSED", ["milestone:M1"], "Discharged"),
            27: gh_issue(27, "CLOSED", [], "Carried A"),
            28: gh_issue(28, "CLOSED", [], "Carried B"),
        },
    )


class AlsoCitesUnitTests(unittest.TestCase):
    def parse_one(self, **fields):
        fields.setdefault("title", "A")
        lines = ["milestones:\n  M1: X\n\nitems:\n  - id: a\n"
                 "    milestone: M1\n"]
        for key, value in fields.items():
            lines.append(f"    {key}: {value}\n")
        return parse_roadmap("".join(lines)).item_by_id("a")

    def test_also_cites_collect_from_want(self):
        it = self.parse_one(
            issue="772",
            want="Issue #772; also cites #728. Template-only.",
        )
        self.assertEqual(it.issues, [772])
        self.assertEqual(it.also_cites, [728])
        self.assertEqual(it.cited_issues, [772, 728])

    def test_also_cites_multi_number_separators_and_case(self):
        it = self.parse_one(
            issue="1",
            want="Also cites #729 and #730; also cites #731, #732 & #733.",
        )
        self.assertEqual(it.also_cites, [729, 730, 731, 732, 733])
        self.assertEqual(
            it.cited_issues, [1, 729, 730, 731, 732, 733]
        )

    def test_also_cites_in_title_collect_too(self):
        it = self.parse_one(issue="9", title="A — also cites #10")
        self.assertEqual(it.also_cites, [10])

    def test_also_cites_dedup_against_field_and_repeats(self):
        it = self.parse_one(
            issue="728",
            want="also cites #728 and #729; also cites #729.",
        )
        self.assertEqual(it.also_cites, [728, 729])
        self.assertEqual(it.cited_issues, [728, 729])

    def test_mentions_are_not_citations(self):
        it = self.parse_one(
            issue="772",
            want=(
                "Carries #731 (employs), the #727 repair and the "
                "widened related, under #728's own design thread; "
                "the extension slices (#838-#841) ride along, and "
                "#728 stands open past this item."
            ),
        )
        self.assertEqual(it.also_cites, [])
        self.assertEqual(roadmap_mod.prose_citation_problems(it), [])

    def test_garbled_clauses_are_named(self):
        for want in (
            "also cites #729 and #abc — the design thread.",
            "also cites 728.",
            "also cites the design thread.",
            "also cites #",
        ):
            it = self.parse_one(issue="772", want=want)
            problems = roadmap_mod.prose_citation_problems(it)
            self.assertEqual(len(problems), 1, (want, problems))
            self.assertIn("item a", problems[0])
            self.assertIn("`want:`", problems[0])
            self.assertIn(
                "names issue(s) in a shape this tool cannot read",
                problems[0],
            )
            self.assertIn("also cites", problems[0])

    def test_prose_only_citation_counts_as_citing(self):
        rm = parse_roadmap(
            "milestones:\n  M1: X\n\nitems:\n  - id: a\n"
            "    title: A\n    milestone: M1\n"
            "    want: Carried by the thread — also cites #42.\n"
        )
        self.assertEqual(rm.item_by_id("a").cited_issues, [42])
        self.assertEqual(roadmap_mod.citation_problems(rm), [])


class AlsoCitesSurfaceTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", ALSO_SOURCE)
        self.write("README.md", README)

    def run_action(self, action, gh, **opts):
        opts.setdefault("repo", "Owner/Repo")
        with mock.patch.object(found_mod, "_gh", gh), mock.patch.object(
            board_read_mod, "_gh_on_path", lambda: True
        ):
            return self.roadmap(action, **opts)

    def test_derivation_reads_the_full_citation(self):
        found = self.run_action("list", also_gh())
        self.assertEqual(found.status, "PASS")
        text = "\n".join(found.lines)
        # 2 of 3 done: carried-piece's also-cited #23 stands open,
        # so it derives in-progress — field-only derivation read
        # its closed primary and derived it done.
        self.assertIn("M1 — Core: 2 of 3 done (In Progress)", text)
        self.assertIn(
            "open: carried-piece — Carried piece (in-progress) — #22",
            text,
        )
        self.assertNotIn("open: discharged-piece", text)
        self.assertNotIn("open: primary-only", text)

    def test_check_fails_on_a_garbled_also_cites(self):
        self.write(
            "design/roadmap.yaml",
            "milestones:\n  M1: Core\n\nitems:\n"
            "  - id: garbled\n    title: Garbled\n    milestone: M1\n"
            "    issue: 31\n"
            "    want: Issue #31; also cites #31 and #abc.\n",
        )
        found = self.roadmap("check")
        self.assertEqual(found.status, "FAIL")
        text = "\n".join(found.lines)
        self.assertIn("item garbled", text)
        self.assertIn("also cites #31 and #abc", text)
        self.assertIn(
            "names issue(s) in a shape this tool cannot read", text
        )
        self.assertIn("derivation would read only part", text)

    def test_drift_read_names_the_open_also_cited_issue(self):
        self.write(
            "design/roadmap.yaml",
            "milestones:\n  M1: Core\n\nitems:\n"
            "  - id: carried-piece\n    title: Carried piece\n"
            "    milestone: M1\n    issue: 22\n    status: done\n"
            "    want: Issue #22; also cites #23.\n",
        )
        found = self.run_action("issues", also_gh())
        self.assertEqual(found.status, "FAIL")
        self.assertIn(
            "item carried-piece derives not-done from issue #23, "
            "which is still open, but the source stores done",
            "\n".join(found.lines),
        )

    def test_drift_read_agrees_when_the_full_citation_closes(self):
        found = self.run_action("issues", also_gh())
        self.assertEqual(found.status, "FAIL")
        text = "\n".join(found.lines)
        self.assertIn(
            "issues #26, #27, #28 are closed, so item "
            "discharged-piece derives done, but the source stores "
            "planned",
            text,
        )
        # The also-cited #23 carries no milestone label, and no
        # label drift is named for it: label checks reason about
        # the `issue:` field's tie, not prose citations.
        self.assertNotIn("names issue #23", text)

    def test_sync_waits_for_the_also_cited_issue(self):
        found = self.run_action("sync", also_gh())
        self.assertEqual(found.status, "PASS")
        # primary-only and discharged-piece pull; carried-piece
        # does not — its also-cited #23 stands open.
        self.assertEqual(found.fields["pulled"], 2)
        rm = parse_roadmap(self.source_text())
        self.assertEqual(rm.item_by_id("carried-piece").status, "planned")
        self.assertEqual(rm.item_by_id("discharged-piece").status, "done")
        self.assertIn(
            "item discharged-piece: status planned -> done "
            "(issues #26, #27, #28 are closed)",
            "\n".join(found.lines),
        )

    def test_sync_pulls_once_the_also_cited_issue_closes(self):
        gh = also_gh()
        gh.views[23] = gh_issue(23, "CLOSED", [], "Design thread")
        found = self.run_action("sync", gh)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["pulled"], 3)
        rm = parse_roadmap(self.source_text())
        self.assertEqual(rm.item_by_id("carried-piece").status, "done")
        self.assertIn(
            "item carried-piece: status planned -> done "
            "(issues #22, #23 are closed)",
            "\n".join(found.lines),
        )


if __name__ == "__main__":
    unittest.main()
