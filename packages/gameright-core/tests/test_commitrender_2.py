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


class VerifyTests(unittest.TestCase):
    """The verify-only read (issue #1307): the committed
    files checked against their sources, authoring nothing.
    The baselines are the stale-form witness (a tree-input
    surface the branch still carries); the roadmap is the
    merge-rendered witness since GR #2027 — named by the
    read, never judged by it."""

    def setUp(self):
        ids = {c.id for c in load_registry().commands()}
        if "doc roadmap" not in ids:
            self.skipTest("doc toolset not installed in this environment")
        self._trees = []
        self.addCleanup(self._close_trees)

    def _close_trees(self):
        for tree in self._trees:
            tree.close()

    def make_tree(self, files):
        tree = FixtureTree(files)
        self._trees.append(tree)
        return tree

    def roadmap_tree(self):
        return self.make_tree(
            {
                "design/roadmap.yaml": roadmap_yaml("First piece"),
                "README.md": README_WITH_MARKERS,
            }
        )

    def test_a_clean_tree_passes_and_the_judged_tree_is_untouched(self):
        tree = baselines_tree()
        self._trees.append(tree)
        before = git(tree.work, "status", "--porcelain").stdout
        found = verify_generated(tree.work)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["stale"], "")
        self.assertIn("baselines", found.fields["surfaces"].split(","))
        # Nothing was written: the tree stands exactly as
        # committed, and the scratch worktree is gone.
        self.assertEqual(git(tree.work, "status", "--porcelain").stdout, before)
        worktrees = git(tree.work, "worktree", "list", "--porcelain").stdout
        self.assertEqual(worktrees.count("worktree "), 1)

    def test_the_verify_command_runs_through_the_cli(self):
        tree = baselines_tree()
        self._trees.append(tree)
        stream = io.StringIO()
        code = cli.main(
            ["setup", "verify", "--root", str(tree.work)],
            stream=stream,
            log_root=tree.work,
        )
        self.assertEqual(code, 0, stream.getvalue())
        self.assertIn("RESULT PASS", stream.getvalue())

    def test_a_roadmap_behind_its_render_is_named_merge_rendered_not_judged(self):
        # GR #2027: the roadmap renders at the merge, so a
        # committed copy standing behind its source is the
        # expected state of a branch — the read names the
        # surface merge-rendered and judges nothing for it.
        # (The note form this replaces stood on the render
        # taking the live board; the decoupling retires the
        # question from this read entirely — the merge act's
        # read-back is the surface's verdict.)
        tree = self.roadmap_tree()
        render_roadmap(tree.work)
        commit_all(tree.work, "Render the roadmap")
        (tree.work / "design" / "roadmap.yaml").write_text(
            roadmap_yaml("First piece, renamed"), encoding="utf-8", newline="\n"
        )
        commit_all(tree.work, "Rename without regenerating")
        found = verify_generated(tree.work)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["stale"], "")
        self.assertEqual(found.fields["surfaces"], "")
        report = "\n".join(found.lines)
        self.assertIn("publish-rendered: the roadmap surface", report)
        self.assertNotIn("stale: the roadmap", report)

    def test_an_unversioned_baseline_is_materialized_not_stale(self):
        # The records form (issue #1747): the baseline's
        # decisions stand as record files and its JSON is
        # their unversioned fold — no committed copy stands
        # in the tree. The read renders the fold in its
        # scratch tree and names it materialized; there is
        # no committed copy to stand behind its render.
        try:
            from gameright.prove import baselinerecords
        except ImportError:
            self.skipTest("prove toolset not installed in this environment")
        entry = {
            "path": "src/big.py",
            "bytes": 150,
            "raises": [
                {"from": None, "to": 150, "reason": "fixture start", "issue": "#1"}
            ],
        }
        record = {
            "baseline": "design/file-cap-baseline.json",
            "kind": "bank",
            "key": {"path": "src/big.py"},
            "after": [],
            "entry": entry,
        }
        filename = baselinerecords.record_filename(record)
        tree = self.make_tree(
            {
                "design/routes.yaml": (
                    "code_roots: [src]\n"
                    "file_types:\n"
                    "  python:\n"
                    "    extensions: [.py]\n"
                    "    limit: 100\n"
                    "    dupes: off\n"
                ),
                "src/big.py": "# " + "x" * 147 + "\n",
                f"state/baseline-records/file-cap-baseline/{filename}": (
                    json.dumps(record, indent=2) + "\n"
                ),
            }
        )
        found = verify_generated(tree.work)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["stale"], "")
        report = "\n".join(found.lines)
        self.assertIn("materialized: the baselines surface", report)
        self.assertIn("design/file-cap-baseline.json", report)
        # The judged tree is untouched: no fold was written
        # into it, and the scratch worktree is gone.
        self.assertFalse(
            (tree.work / "design" / "file-cap-baseline.json").is_file()
        )
        worktrees = git(tree.work, "worktree", "list", "--porcelain").stdout
        self.assertEqual(worktrees.count("worktree "), 1)

    def test_a_change_read_measures_a_raise_alone_refusal(self):
        # Issue #2841: the baselines witness in the scoped
        # (change) form — the measured file grows beyond its
        # record with no claim under it, so the derivation
        # refuses on the raise alone. In a change read that
        # growth is measurement for the weekly consolidation
        # act, not the head's failure: the read stands PASS,
        # names the surface measured, and writes nothing.
        # The unscoped read of the same tree keeps today's
        # form — it stands in the tree's own course, not a
        # change's, and the refusal fails it in its own words.
        try:
            from gameright.prove import baselinerecords  # noqa: F401
        except ImportError:
            self.skipTest("prove toolset not installed in this environment")
        tree = baselines_tree()
        self._trees.append(tree)
        (tree.work / "src" / "big.py").write_text(
            "# " + "x" * 257 + "\n", encoding="utf-8", newline="\n"
        )
        commit_all(tree.work, "Grow beyond the record, unclaimed")
        found = verify_generated(tree.work, changed=["src/big.py"])
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["stale"], "")
        report = "\n".join(found.lines)
        self.assertIn("measured: the baselines surface", report)
        self.assertIn("src/big.py", report)
        self.assertEqual(git(tree.work, "status", "--porcelain").stdout, "")
        worktrees = git(tree.work, "worktree", "list", "--porcelain").stdout
        self.assertEqual(worktrees.count("worktree "), 1)
        unscoped = verify_generated(tree.work)
        self.assertEqual(unscoped.status, "FAIL", unscoped.lines)
        self.assertEqual(unscoped.fields["error"], "render-failed")
        self.assertEqual(unscoped.fields["surface"], "baselines")

    def test_a_stale_tree_input_surface_fails_by_name(self):
        # The baselines witness: shrink the measured file
        # below its cap and commit the change without
        # re-deriving — the committed baseline now stands
        # behind its derivation, and the read fails naming
        # the surface and the stale path.
        tree = baselines_tree()
        self._trees.append(tree)
        (tree.work / "src" / "big.py").write_text(
            "# " + "x" * 47 + "\n", encoding="utf-8", newline="\n"
        )
        commit_all(tree.work, "Shrink without re-deriving")
        found = verify_generated(tree.work)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["error"], "surfaces-stale")
        self.assertEqual(found.fields["stale"], "baselines")
        self.assertIn("design/file-cap-baseline.json", found.fields["files"])
        report = "\n".join(found.lines)
        self.assertIn("stale: the baselines surface", report)
        # The judged tree is untouched and the scratch is gone.
        self.assertEqual(git(tree.work, "status", "--porcelain").stdout, "")
        worktrees = git(tree.work, "worktree", "list", "--porcelain").stdout
        self.assertEqual(worktrees.count("worktree "), 1)
