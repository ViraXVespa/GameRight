from roadmapkit import *  # noqa: F401,F403
from roadmapkit import README, SOURCE, TreeCase


class RenderCheckTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("design/roadmap.yaml", SOURCE)

    def test_render_without_markers_renders_document_and_badge_alone(self):
        # GR #2027: a README carrying no markers has retired
        # its block — the render writes the document and the
        # badge alone, names the block's stand-down, and
        # leaves the README untouched.
        self.write("README.md", "# Demo\n\nno markers here\n")
        found = self.roadmap("render")
        self.assertEqual(found.status, "PASS")
        self.assertTrue((self.root / "ROADMAP.md").exists())
        self.assertTrue((self.root / "roadmap-badge.json").exists())
        self.assertEqual(
            (self.root / "README.md").read_text(encoding="utf-8"),
            "# Demo\n\nno markers here\n",
        )
        self.assertTrue(
            any("the block stands retired" in ln for ln in found.lines)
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
            any("the Pages publish" in ln for ln in found.lines)
        )

    def test_check_states_the_vanished_markers_beside_surfaces(self):
        # GR #3037: the markers' absence is authored content
        # standing in the tree — a markerless README has
        # retired its block (GR #2027) and the render writes
        # the document and the badge alone. The leg this
        # replaces failed the check whenever a rendered
        # surface stood in the checkout, so the same tree
        # passed before a render and failed after one: a
        # verdict on the operator's local residue, not on
        # the tree. The fact is stated, never judged.
        self.write("README.md", README)
        self.roadmap("render")
        readme_path = self.root / "README.md"
        readme_path.write_text("# Demo\n\nmarkers gone\n", encoding="utf-8")
        found = self.roadmap("check")
        self.assertEqual(found.status, "PASS")
        joined = "\n".join(found.lines)
        self.assertIn("has no <!-- roadmap:begin -->", joined)
        self.assertIn("stated, not judged", joined)
        self.assertFalse(
            any(line.startswith("FAIL") for line in found.lines),
            found.lines,
        )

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
