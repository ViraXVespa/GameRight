from roadmapkit import *  # noqa: F401,F403
import io
from gameright.core import cli, generate, mcp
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
from roadmapkit import SOURCE, TreeCase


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
        found = self.roadmap("list", all=True)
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
