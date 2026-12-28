from generateallkit import *  # noqa: F401,F403
import io
import json
import unittest
from gameright.core import cli, commitrender, generategate
from gameright.core.generateall import generate_all_run
from gameright.core.registry import load_registry
from generateallkit import BASELINE_ROUTES, NOTES, README_WITH_MARKERS, SHOWCASE_SCRIPT, PlainTree, baselines_tree, commit_all, grow_big_py, roadmap_tree, roadmap_yaml


class RemakeTests(unittest.TestCase):
    """The remake over a branch-rendered surface — the
    baselines carry the specimen since GR #2027 moved the
    roadmap (this suite's former specimen) to the merge:
    the remake regenerates the surfaces a branch still
    carries, and names the merge-rendered ones as standing
    outside it."""

    def setUp(self):
        ids = {c.id for c in load_registry().commands()}
        if "prove baselines" not in ids:
            self.skipTest("prove toolset not installed in this environment")
        self.tree = baselines_tree()
        self.addCleanup(self.tree.close)

    def banked_bytes(self):
        records = json.loads(
            (self.tree.work / "design" / "file-cap-baseline.json").read_text(
                encoding="utf-8"
            )
        )
        return records[0]["bytes"]

    def test_remake_regenerates_a_drifted_surface_and_stages_it(self):
        grow_big_py(self.tree.work, 120)
        commit_all(self.tree.work, "The source moved; the bank did not")
        found = generate_all_run(self.tree.work, pull=False)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn("baselines", found.fields["remade"])
        self.assertEqual(self.banked_bytes(), 120)
        self.assertIn("design/file-cap-baseline.json", self.tree.staged())

    def test_a_second_run_over_a_composed_tree_changes_nothing(self):
        grow_big_py(self.tree.work, 120)
        commit_all(self.tree.work, "The source moved; the bank did not")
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
        grow_big_py(self.tree.work, 120)
        commit_all(self.tree.work, "The source moved; the bank did not")
        code, output = commitrender._render_surface(
            self.tree.work,
            "baselines",
            board_snapshot=None,
            board_pass=1,
            claims_ref="HEAD",
        )
        self.assertEqual(code, 0, output)
        self.assertEqual(self.tree.staged(), [])
        found = generate_all_run(self.tree.work, pull=False)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["remade"], "")
        self.assertIn("design/file-cap-baseline.json", found.fields["files"])
        self.assertIn("design/file-cap-baseline.json", self.tree.staged())

    def test_the_cli_form_runs_the_act(self):
        stream = io.StringIO()
        code = cli.main(
            ["setup", "generate", "--no-pull", "--root", str(self.tree.work)],
            stream=stream,
            log_root=self.tree.work,
        )
        self.assertEqual(code, 0, stream.getvalue())
        self.assertIn("RESULT PASS", stream.getvalue())


class MergeRenderedOutsideTests(unittest.TestCase):
    """GR #2027: a tree carrying only merge-rendered
    surfaces gives the remake nothing to remake — the act
    passes, names them as standing outside, and stages
    nothing, however far their committed copies stand
    behind their sources."""

    def setUp(self):
        ids = {c.id for c in load_registry().commands()}
        if "doc roadmap" not in ids:
            self.skipTest("doc toolset not installed in this environment")
        self.tree = roadmap_tree()
        self.addCleanup(self.tree.close)

    def test_a_drifted_merge_rendered_surface_is_not_remade(self):
        (self.tree.work / "design" / "roadmap.yaml").write_text(
            roadmap_yaml("Second piece"), encoding="utf-8", newline="\n"
        )
        commit_all(self.tree.work, "The source moved; the render did not")
        found = generate_all_run(self.tree.work, pull=False)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["remade"], "")
        self.assertEqual(found.fields["files"], "")
        self.assertEqual(self.tree.staged(), [])
        rendered = (self.tree.work / "ROADMAP.md").read_text(encoding="utf-8")
        self.assertNotIn("Second piece", rendered)
        self.assertTrue(
            any(
                line.startswith("Publish-rendered:") and "roadmap" in line
                for line in found.lines
            ),
            found.lines,
        )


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
        if "prove baselines" not in ids:
            self.skipTest("prove toolset not installed in this environment")
        # The baselines fixture's start, plus the showcase
        # generator and its ignored site. The file-cap sweep
        # measures the showcase script too (a .py standing in
        # the tree), so the bank carries its entry at its
        # standing size — recorded, not drift.
        baseline = json.dumps(
            [
                {
                    "path": "src/big.py",
                    "bytes": 150,
                    "raises": [
                        {
                            "from": None,
                            "to": 150,
                            "reason": "fixture start",
                            "issue": "#1",
                        }
                    ],
                },
                {
                    "path": "tools/showcase.py",
                    "bytes": len(SHOWCASE_SCRIPT.encode("utf-8")),
                    "raises": [
                        {
                            "from": None,
                            "to": len(SHOWCASE_SCRIPT.encode("utf-8")),
                            "reason": "fixture start",
                            "issue": "#1",
                        }
                    ],
                },
            ],
            indent=2,
        ) + "\n"
        self.tree = PlainTree(
            {
                "design/routes.yaml": BASELINE_ROUTES,
                "src/big.py": "# " + "x" * 147 + "\n",
                "design/file-cap-baseline.json": baseline,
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
        (site / "index.html").write_text("one\n", encoding="utf-8", newline="\n")

    def test_a_generate_over_an_ignored_output_stages_its_tracked_surfaces(self):
        grow_big_py(self.tree.work, 120)
        commit_all(self.tree.work, "The source moved; the bank did not")
        found = generate_all_run(self.tree.work, pull=False)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn("baselines", found.fields["remade"])
        self.assertIn("design/file-cap-baseline.json", self.tree.staged())
        self.assertNotIn("site/index.html", self.tree.staged())

    def test_a_change_to_a_merge_rendered_surface_remakes_nothing(self):
        # The showcase renders at the merge now (GR #2027):
        # a change to its source alone gives the remake
        # nothing — the site stands as it was, nothing is
        # staged, and the act names the surface as standing
        # outside the remake.
        (self.tree.work / "tools" / "showcase" / "banner.txt").write_text(
            "two\n", encoding="utf-8", newline="\n"
        )
        commit_all(self.tree.work, "The banner moved")
        found = generate_all_run(self.tree.work, pull=False)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertNotIn("showcase", found.fields["remade"])
        self.assertEqual(found.fields["files"], "")
        self.assertEqual(self.tree.staged(), [])
        rendered = (self.tree.work / "site" / "index.html").read_text(
            encoding="utf-8"
        )
        self.assertEqual(rendered, "one\n")
        self.assertTrue(
            any(
                line.startswith("Publish-rendered:") and "showcase" in line
                for line in found.lines
            ),
            found.lines,
        )


class GateTests(unittest.TestCase):
    """The gate (issue #1717): a surface whose inputs stand
    exactly as its last settled render left them is not
    regenerated; a moved source or a hand-edited output
    renders it again; --full renders regardless. The
    baselines carry the specimen since GR #2027."""

    def setUp(self):
        ids = {c.id for c in load_registry().commands()}
        if "prove baselines" not in ids:
            self.skipTest("prove toolset not installed in this environment")
        self.tree = baselines_tree()
        self.addCleanup(self.tree.close)

    def state_file(self):
        return self.tree.work / ".git" / "gameright-generate-gate.json"

    def test_first_run_records_and_second_run_gates(self):
        first = generate_all_run(self.tree.work, pull=False)
        self.assertEqual(first.status, "PASS", first.lines)
        self.assertTrue(self.state_file().is_file())
        second = generate_all_run(self.tree.work, pull=False)
        self.assertEqual(second.status, "PASS", second.lines)
        self.assertIn("baselines", second.fields["gated"])
        self.assertEqual(second.fields["remade"], "")
        self.assertTrue(
            any(line.startswith("Gated: the baselines") for line in second.lines),
            second.lines,
        )

    def test_a_changed_source_rerenders(self):
        first = generate_all_run(self.tree.work, pull=False)
        self.assertEqual(first.status, "PASS", first.lines)
        grow_big_py(self.tree.work, 120)
        commit_all(self.tree.work, "The source moved")
        second = generate_all_run(self.tree.work, pull=False)
        self.assertEqual(second.status, "PASS", second.lines)
        self.assertEqual(second.fields["gated"], "")
        self.assertIn("baselines", second.fields["remade"])

    def test_a_hand_edited_output_rerenders(self):
        first = generate_all_run(self.tree.work, pull=False)
        self.assertEqual(first.status, "PASS", first.lines)
        out = self.tree.work / "design" / "file-cap-baseline.json"
        records = json.loads(out.read_text(encoding="utf-8"))
        records[0]["bytes"] = 140
        out.write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8", newline="\n")
        second = generate_all_run(self.tree.work, pull=False)
        self.assertEqual(second.status, "PASS", second.lines)
        self.assertEqual(second.fields["gated"], "")
        self.assertIn("baselines", second.fields["remade"])
        settled = json.loads(out.read_text(encoding="utf-8"))
        self.assertEqual(settled[0]["bytes"], 150)

    def test_full_bypasses_the_gate(self):
        first = generate_all_run(self.tree.work, pull=False)
        self.assertEqual(first.status, "PASS", first.lines)
        second = generate_all_run(self.tree.work, pull=False, full=True)
        self.assertEqual(second.status, "PASS", second.lines)
        self.assertEqual(second.fields["gated"], "")
        self.assertIn("baselines", second.fields["fresh"])
