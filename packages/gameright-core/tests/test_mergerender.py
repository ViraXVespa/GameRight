"""Merge render tests: the renders' decoupling (GR #2027).

The merge-rendered surfaces (registry, code map, roadmap,
showcase) render at the merge, on the merged tree, and only
there: a change to a surface's source lands with no rendered
copy in its payload, and the merge act — `setup merge-render`
— renders the surface correct on the merged tree. These
tests stand on the mergeregen kit's roadmap fixture: the
roadmap is the one merge-rendered surface a scratch tree
can carry whole.
"""
import contextlib
import io
import os
import unittest
from pathlib import Path
from gameright.core import cli, mergeregen
from gameright.core.mergeregen import (
    PUBLISH_RENDER_KEYS,
    GeneratedSurface,
    branch_rendered,
    publish_rendered,
    surface_generated,
)
from gameright.core.mergerender import merge_render_run
from mergeregenkit import MergeTree, commit_all, git, roadmap_yaml


def _require_doc_toolset(case: unittest.TestCase) -> None:
    """The fixture renders its generated file through the
    doc toolset's roadmap render; a core-only install has no
    such command, and the witnesses skip there (the house
    pattern, the mergeregen suite's own guard)."""
    from gameright.core.registry import load_registry

    ids = {c.id for c in load_registry().commands()}
    if "doc roadmap" not in ids:
        case.skipTest("doc toolset not installed in this environment")


class PlacementTests(unittest.TestCase):
    def test_the_publish_rendered_keys_are_the_decouplings_set(self):
        # The decoupling's set, extended by GR #2493: the
        # protocol docs render at the publish with the rest.
        self.assertEqual(
            PUBLISH_RENDER_KEYS,
            ("registry", "protocol", "code-map", "roadmap", "showcase"),
        )

    def test_the_split_follows_the_placement_stamp(self):
        declared = {
            "registry": GeneratedSurface(
                key="registry",
                paths=("generated/catalog.md",),
                patterns=("generated/catalog.md",),
                sources=(),
                placement="publish",
            ),
            "baselines": GeneratedSurface(
                key="baselines",
                paths=("design/file-cap-baseline.json",),
                patterns=("design/file-cap-baseline.json",),
                sources=(),
                placement="branch",
            ),
            "workflows": GeneratedSurface(
                key="workflows",
                paths=(".github/workflows/gameright.yml",),
                patterns=(".github/workflows/gameright.yml",),
                sources=(),
            ),
        }
        self.assertEqual(sorted(publish_rendered(declared)), ["registry"])
        self.assertEqual(
            sorted(branch_rendered(declared)), ["baselines", "workflows"]
        )

    def test_a_declared_roadmap_surface_stamps_publish(self):
        _require_doc_toolset(self)
        tree = MergeTree()
        try:
            declared, problems = surface_generated(tree.work)
            self.assertEqual(problems, [])
            self.assertEqual(declared["roadmap"].placement, "publish")
        finally:
            tree.close()


class MergeActTests(unittest.TestCase):
    def setUp(self):
        _require_doc_toolset(self)
        self.tree = MergeTree()
        self.work = self.tree.work

    def tearDown(self):
        self.tree.close()

    def land_source_change(self, title: str) -> None:
        """A change to the roadmap's source, committed with
        no rendered surface in its payload — the PR form the
        decoupling gives every merge-rendered surface."""
        (self.work / "design" / "roadmap.yaml").write_text(
            roadmap_yaml(title), encoding="utf-8"
        )
        commit_all(self.work, f"Source: {title}")
        self.assertNotIn(
            title, (self.work / "ROADMAP.md").read_text(encoding="utf-8")
        )

    def test_the_act_renders_the_landed_change(self):
        self.land_source_change("First piece, renamed at the merge")
        found = merge_render_run(self.work)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["rendered"], "roadmap")
        self.assertIn(
            "First piece, renamed at the merge",
            (self.work / "ROADMAP.md").read_text(encoding="utf-8"),
        )

    def test_the_act_settles_fresh_on_a_second_run(self):
        self.land_source_change("First piece, renamed at the merge")
        merge_render_run(self.work)
        found = merge_render_run(self.work)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["rendered"], "")
        self.assertTrue(
            any(line.startswith("Fresh: the roadmap") for line in found.lines),
            found.lines,
        )

    def test_the_commit_form_commits_only_the_acts_outputs(self):
        self.land_source_change("First piece, renamed at the merge")
        found = merge_render_run(self.work, commit=True)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue(found.fields["committed"])
        author = git(self.work, "log", "-1", "--format=%an").stdout.strip()
        self.assertEqual(author, "gameright setup ci")
        files = git(
            self.work, "show", "--name-only", "--format=", "HEAD"
        ).stdout.split()
        self.assertIn("ROADMAP.md", files)
        self.assertLessEqual(
            set(files), {"ROADMAP.md", "README.md", "roadmap-badge.json"}
        )
        status = git(self.work, "status", "--porcelain").stdout
        self.assertEqual(status, "")

    def test_the_commit_form_refuses_a_dirty_tree(self):
        (self.work / "notes.txt").write_text("standing change\n", encoding="utf-8")
        found = merge_render_run(self.work, commit=True)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "commit-over-dirty-tree")

    def test_the_act_refuses_a_merge_in_progress(self):
        proc = self.tree.stop_merge()
        self.assertNotEqual(proc.returncode, 0)
        found = merge_render_run(self.work)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "merge-in-progress")

    def test_the_cli_dispatches_the_act(self):
        self.land_source_change("First piece, renamed at the merge")
        stream = io.StringIO()
        code = cli.main(
            ["setup", "merge-render", "--root", str(self.work)],
            stream=stream,
            log_root=self.work,
        )
        self.assertEqual(code, 0, stream.getvalue())
        self.assertIn(
            "First piece, renamed at the merge",
            (self.work / "ROADMAP.md").read_text(encoding="utf-8"),
        )


class DriverStandDownTests(unittest.TestCase):
    def test_the_driver_stands_down_for_a_merge_rendered_surface(self):
        # git runs a merge driver at the tree's top level; the
        # direct call stands in that place (the mergeregen
        # suite's own form). A merge-rendered surface's file
        # routed to the driver is a stale routing: the driver
        # takes the standing copy and exits 0, so the merge
        # proceeds and the merge act re-renders the surface.
        _require_doc_toolset(self)
        tree = MergeTree()
        try:
            stderr = io.StringIO()
            previous = Path.cwd()
            try:
                os.chdir(tree.work)
                with contextlib.redirect_stderr(stderr):
                    code = mergeregen.drive(
                        ["base", "ours", "theirs", "7", "ROADMAP.md"]
                    )
            finally:
                os.chdir(previous)
            self.assertEqual(code, 0)
            text = stderr.getvalue()
            self.assertIn("the roadmap surface", text)
            self.assertIn("renders at the Pages publish", text)
        finally:
            tree.close()


if __name__ == "__main__":
    unittest.main()
