from commitrenderkit import *  # noqa: F401,F403
import io
import json
import unittest
from gameright.core import cli, commitrender
from gameright.core.commitrender import (
    commit_render_run,
    install_hook,
    verify_generated,
)
from gameright.core.registry import load_registry
from commitrenderkit import FixtureTree, README_WITH_MARKERS, baselines_tree, commit_all, git, render_roadmap, roadmap_yaml


class ScopedVerifyTests(unittest.TestCase):
    """The scoped verify read (issue #1399): handed a
    change set, the read renders only the surfaces the
    change triggers — the hook's triggering discipline
    over the same declarations — and names the rest as
    not triggered, so a scoped pass never reads as a
    full one."""

    def setUp(self):
        ids = {c.id for c in load_registry().commands()}
        if "doc roadmap" not in ids:
            self.skipTest("doc toolset not installed in this environment")
        self._trees = []
        self.addCleanup(self._close_trees)

    def _close_trees(self):
        for tree in self._trees:
            tree.close()

    def roadmap_tree(self):
        tree = FixtureTree(
            {
                "design/roadmap.yaml": roadmap_yaml("First piece"),
                "README.md": README_WITH_MARKERS,
            }
        )
        self._trees.append(tree)
        render_roadmap(tree.work)
        commit_all(tree.work, "Render the roadmap")
        return tree

    def stale_baselines_tree(self):
        tree = baselines_tree()
        self._trees.append(tree)
        (tree.work / "src" / "big.py").write_text(
            "# " + "x" * 47 + "\n", encoding="utf-8", newline="\n"
        )
        commit_all(tree.work, "Shrink without re-deriving")
        return tree

    def test_a_change_touching_no_input_renders_nothing_and_names_it(self):
        tree = self.roadmap_tree()
        found = verify_generated(tree.work, changed=["LICENSE"])
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["verified"], 0)
        self.assertEqual(found.fields["surfaces"], "")
        self.assertEqual(found.fields["untriggered"], "")
        report = "\n".join(found.lines)
        # GR #2027: the roadmap is not an untriggered branch
        # surface — it stands outside the read entirely,
        # named merge-rendered.
        self.assertIn("publish-rendered: the roadmap surface", report)
        self.assertNotIn("not triggered: the roadmap surface", report)

    def test_a_change_touching_the_source_verifies_the_surface(self):
        tree = baselines_tree()
        self._trees.append(tree)
        found = verify_generated(tree.work, changed=["src/big.py"])
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn("baselines", found.fields["surfaces"].split(","))
        self.assertEqual(found.fields["untriggered"], "")

    def test_a_change_touching_a_merge_rendered_source_judges_nothing(self):
        # The scoped form of the decoupling: a change that
        # touches only a merge-rendered surface's source
        # triggers no judgement — the surface renders at the
        # merge, and this read names it and moves on.
        tree = self.roadmap_tree()
        found = verify_generated(tree.work, changed=["design/roadmap.yaml"])
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["verified"], 0)
        self.assertEqual(found.fields["surfaces"], "")
        report = "\n".join(found.lines)
        self.assertIn("publish-rendered: the roadmap surface", report)

    def test_a_triggered_stale_surface_still_fails_by_name(self):
        tree = self.stale_baselines_tree()
        found = verify_generated(tree.work, changed=["src/big.py"])
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["error"], "surfaces-stale")
        self.assertEqual(found.fields["stale"], "baselines")

    def test_an_unrelated_change_does_not_judge_a_stale_surface(self):
        # The baselines copy stands stale in this tree, but
        # the change under judgement touches none of its
        # inputs — the staleness is not this change's, and
        # the scoped read names the surface not triggered
        # instead of failing the change for it (or passing
        # over it in silence).
        tree = self.stale_baselines_tree()
        found = verify_generated(tree.work, changed=["LICENSE"])
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn("baselines", found.fields["untriggered"].split(","))
        self.assertEqual(found.fields["stale"], "")

    def test_the_scoped_read_runs_through_the_cli(self):
        tree = baselines_tree()
        self._trees.append(tree)
        diff = tree.work / "change.diff"
        diff.write_text("M\tsrc/big.py\n", encoding="utf-8", newline="\n")
        stream = io.StringIO()
        code = cli.main(
            ["setup", "verify", "--root", str(tree.work), "--diff", str(diff)],
            stream=stream,
            log_root=tree.work,
        )
        self.assertEqual(code, 0, stream.getvalue())
        self.assertIn("RESULT PASS", stream.getvalue())
        self.assertIn("surfaces=baselines", stream.getvalue())

    def test_a_missing_diff_file_refuses_in_plain_words(self):
        tree = self.roadmap_tree()
        stream = io.StringIO()
        code = cli.main(
            [
                "setup", "verify", "--root", str(tree.work),
                "--diff", str(tree.work / "no-such.diff"),
            ],
            stream=stream,
            log_root=tree.work,
        )
        self.assertNotEqual(code, 0, stream.getvalue())
        self.assertIn("could not be read", stream.getvalue())

    def test_an_empty_diff_refuses_rather_than_passing_in_silence(self):
        tree = self.roadmap_tree()
        diff = tree.work / "change.diff"
        diff.write_text("", encoding="utf-8", newline="\n")
        stream = io.StringIO()
        code = cli.main(
            ["setup", "verify", "--root", str(tree.work), "--diff", str(diff)],
            stream=stream,
            log_root=tree.work,
        )
        self.assertNotEqual(code, 0, stream.getvalue())
        self.assertIn("names no changed path", stream.getvalue())

    def test_a_rename_in_the_diff_names_both_paths(self):
        tree = self.roadmap_tree()
        diff = tree.work / "change.diff"
        diff.write_text(
            "R100\tdesign/old.yaml\tdesign/roadmap.yaml\n", encoding="utf-8", newline="\n"
        )
        paths, problem = commitrender._diff_paths(str(diff))
        self.assertIsNone(problem)
        self.assertEqual(paths, ["design/old.yaml", "design/roadmap.yaml"])


class BaselinesTests(unittest.TestCase):
    def setUp(self):
        ids = {c.id for c in load_registry().commands()}
        if "prove baselines" not in ids:
            self.skipTest("prove toolset not installed in this environment")
        self.tree = baselines_tree()
        self.addCleanup(self.tree.close)

    def grow(self, size):
        (self.tree.work / "src" / "big.py").write_text(
            "# " + "x" * (size - 3) + "\n", encoding="utf-8", newline="\n"
        )
        git(self.tree.work, "add", "--", "src/big.py")

    def test_an_unstaged_input_refuses_the_commit(self):
        # Ported from the roadmap specimen at GR #2027: the
        # refusal guards the hook's render against reading
        # inputs standing outside the commit, and the
        # baselines — branch-rendered — carry it now.
        self.grow(180)
        (self.tree.work / "src" / "big.py").write_text(
            "# " + "x" * 197 + "\n", encoding="utf-8", newline="\n"
        )
        found = commit_render_run(self.tree.work)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "inputs-outside-the-commit")
        self.assertIn("src/big.py", "\n".join(found.lines))

    def test_undeclared_growth_is_refused_by_the_derivation(self):
        self.grow(200)
        found = commit_render_run(self.tree.work)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["error"], "render-failed")
        self.assertEqual(found.fields["surface"], "baselines")
        joined = "\n".join(found.lines)
        self.assertIn("would rise 150 -> 200", joined)

    def test_a_declared_raise_is_honoured_and_the_commit_stands(self):
        self.grow(200)
        stream = io.StringIO()
        code = cli.main(
            [
                "prove", "file-cap", "--root", str(self.tree.work),
                "--save-baseline", "design/file-cap-baseline.json",
                "--allow-raise", "fixture growth, declared",
                "--raise-issue", "#1213",
            ],
            stream=stream,
            log_root=self.tree.work,
        )
        self.assertEqual(code, 0, stream.getvalue())
        git(self.tree.work, "add", "--", "design/file-cap-baseline.json")
        found = commit_render_run(self.tree.work)
        self.assertEqual(found.status, "PASS", found.lines)
        git(
            self.tree.work,
            "-c", "user.name=Fixture", "-c", "user.email=fixture@localhost",
            "commit", "-q", "-m", "Grow with its declared raise",
        )
        records = json.loads(
            git(self.tree.work, "show", "HEAD:design/file-cap-baseline.json").stdout
        )
        self.assertEqual(records[0]["bytes"], 200)
        self.assertEqual(len(records[0]["raises"]), 2)


if __name__ == "__main__":
    unittest.main()
