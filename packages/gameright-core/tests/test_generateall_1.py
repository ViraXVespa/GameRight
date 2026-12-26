from generateallkit import *  # noqa: F401,F403
import io
import unittest
from gameright.core import cli, generategate
from gameright.core.generateall import generate_all_run
from gameright.core.registry import load_registry
from generateallkit import FixtureTree, NOTES, README_WITH_MARKERS, SHOWCASE_SCRIPT, commit_all, render_roadmap, roadmap_tree, roadmap_yaml


class RemakeTests(unittest.TestCase):
    def setUp(self):
        ids = {c.id for c in load_registry().commands()}
        if "doc roadmap" not in ids:
            self.skipTest("doc toolset not installed in this environment")
        self.tree = roadmap_tree()
        self.addCleanup(self.tree.close)

    def test_remake_regenerates_a_drifted_surface_and_stages_it(self):
        (self.tree.work / "design" / "roadmap.yaml").write_text(
            roadmap_yaml("Second piece"), encoding="utf-8"
        )
        commit_all(self.tree.work, "The source moved; the render did not")
        found = generate_all_run(self.tree.work, pull=False)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn("roadmap", found.fields["remade"])
        rendered = (self.tree.work / "ROADMAP.md").read_text(encoding="utf-8")
        self.assertIn("Second piece", rendered)
        self.assertIn("ROADMAP.md", self.tree.staged())

    def test_a_second_run_over_a_composed_tree_changes_nothing(self):
        (self.tree.work / "design" / "roadmap.yaml").write_text(
            roadmap_yaml("Second piece"), encoding="utf-8"
        )
        commit_all(self.tree.work, "The source moved; the render did not")
        first = generate_all_run(self.tree.work, pull=False)
        self.assertEqual(first.status, "PASS", first.lines)
        commit_all(self.tree.work, "Composed")
        second = generate_all_run(self.tree.work, pull=False)
        self.assertEqual(second.status, "PASS", second.lines)
        self.assertEqual(second.fields["remade"], "")
        self.assertEqual(second.fields["files"], "")

    def test_an_earlier_partial_runs_residue_stands_staged(self):
        # The failure-cure-rerun shape: a render already ran
        # (by hand, standing in for an earlier run of the act
        # that a refusal cut short), so this run's renders
        # change nothing — yet the remade file stands
        # unstaged against HEAD, and the composed set the
        # seat's commit carries must still stage it.
        (self.tree.work / "design" / "roadmap.yaml").write_text(
            roadmap_yaml("Second piece"), encoding="utf-8"
        )
        commit_all(self.tree.work, "The source moved; the render did not")
        render_roadmap(self.tree.work)
        self.assertEqual(self.tree.staged(), [])
        found = generate_all_run(self.tree.work, pull=False)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["remade"], "")
        self.assertIn("ROADMAP.md", found.fields["files"])
        self.assertIn("ROADMAP.md", self.tree.staged())

    def test_the_cli_form_runs_the_act(self):
        stream = io.StringIO()
        code = cli.main(
            ["setup", "generate", "--no-pull", "--root", str(self.tree.work)],
            stream=stream,
            log_root=self.tree.work,
        )
        self.assertEqual(code, 0, stream.getvalue())
        self.assertIn("RESULT PASS", stream.getvalue())


class IgnoredOutputTests(unittest.TestCase):
    """The ignored derived outputs (issue #1800): a tree
    carrying a derived output its ignore rules keep
    unversioned — here the showcase site, the fixture's
    stand-in for the baselines' JSON fold and the
    registry's machine-read catalogue — completes its
    staging without refusal, its composed tracked surfaces
    staged, the ignored output never named into the add."""

    def setUp(self):
        ids = {c.id for c in load_registry().commands()}
        if "doc roadmap" not in ids:
            self.skipTest("doc toolset not installed in this environment")
        self.tree = FixtureTree(
            {
                "design/roadmap.yaml": roadmap_yaml("First piece"),
                "README.md": README_WITH_MARKERS,
                "notes.txt": NOTES,
                ".gitignore": "site/\n",
                "tools/showcase.py": SHOWCASE_SCRIPT,
                "tools/showcase/banner.txt": "one\n",
            }
        )
        self.addCleanup(self.tree.close)
        # The derived output stands materialized, exactly
        # as its render leaves it — untracked and ignored.
        site = self.tree.work / "site"
        site.mkdir()
        (site / "index.html").write_text("one\n", encoding="utf-8")

    def test_a_generate_over_an_ignored_output_stages_its_tracked_surfaces(self):
        (self.tree.work / "design" / "roadmap.yaml").write_text(
            roadmap_yaml("Second piece"), encoding="utf-8"
        )
        commit_all(self.tree.work, "The source moved; the render did not")
        found = generate_all_run(self.tree.work, pull=False)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn("roadmap", found.fields["remade"])
        self.assertIn("ROADMAP.md", self.tree.staged())
        self.assertNotIn("site/index.html", self.tree.staged())

    def test_a_remake_of_only_the_ignored_output_stages_nothing(self):
        (self.tree.work / "tools" / "showcase" / "banner.txt").write_text(
            "two\n", encoding="utf-8"
        )
        commit_all(self.tree.work, "The banner moved")
        found = generate_all_run(self.tree.work, pull=False)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn("showcase", found.fields["remade"])
        self.assertEqual(found.fields["files"], "")
        self.assertEqual(self.tree.staged(), [])
        rendered = (self.tree.work / "site" / "index.html").read_text(
            encoding="utf-8"
        )
        self.assertEqual(rendered, "two\n")
        self.assertTrue(
            any("stand unversioned" in line for line in found.lines),
            found.lines,
        )


class GateTests(unittest.TestCase):
    """The gate (issue #1717): a surface whose inputs stand
    exactly as its last settled render left them is not
    regenerated; a moved source or a hand-edited output
    renders it again; --full renders regardless."""

    def setUp(self):
        ids = {c.id for c in load_registry().commands()}
        if "doc roadmap" not in ids:
            self.skipTest("doc toolset not installed in this environment")
        self.tree = roadmap_tree()
        self.addCleanup(self.tree.close)

    def state_file(self):
        return self.tree.work / ".git" / "gameright-generate-gate.json"

    def test_first_run_records_and_second_run_gates(self):
        first = generate_all_run(self.tree.work, pull=False)
        self.assertEqual(first.status, "PASS", first.lines)
        self.assertTrue(self.state_file().is_file())
        second = generate_all_run(self.tree.work, pull=False)
        self.assertEqual(second.status, "PASS", second.lines)
        self.assertIn("roadmap", second.fields["gated"])
        self.assertEqual(second.fields["remade"], "")
        self.assertTrue(
            any(line.startswith("Gated: the roadmap") for line in second.lines),
            second.lines,
        )

    def test_a_changed_source_rerenders(self):
        first = generate_all_run(self.tree.work, pull=False)
        self.assertEqual(first.status, "PASS", first.lines)
        (self.tree.work / "design" / "roadmap.yaml").write_text(
            roadmap_yaml("Second piece"), encoding="utf-8"
        )
        commit_all(self.tree.work, "The source moved")
        second = generate_all_run(self.tree.work, pull=False)
        self.assertEqual(second.status, "PASS", second.lines)
        self.assertEqual(second.fields["gated"], "")
        self.assertIn("roadmap", second.fields["remade"])

    def test_a_hand_edited_output_rerenders(self):
        first = generate_all_run(self.tree.work, pull=False)
        self.assertEqual(first.status, "PASS", first.lines)
        out = self.tree.work / "ROADMAP.md"
        out.write_text(
            out.read_text(encoding="utf-8") + "\nhand edit\n",
            encoding="utf-8",
        )
        second = generate_all_run(self.tree.work, pull=False)
        self.assertEqual(second.status, "PASS", second.lines)
        self.assertEqual(second.fields["gated"], "")
        self.assertIn("roadmap", second.fields["remade"])
        self.assertNotIn("hand edit", out.read_text(encoding="utf-8"))

    def test_full_bypasses_the_gate(self):
        first = generate_all_run(self.tree.work, pull=False)
        self.assertEqual(first.status, "PASS", first.lines)
        second = generate_all_run(self.tree.work, pull=False, full=True)
        self.assertEqual(second.status, "PASS", second.lines)
        self.assertEqual(second.fields["gated"], "")
        self.assertIn("roadmap", second.fields["fresh"])
