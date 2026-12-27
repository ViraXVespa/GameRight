from mergeregenkit import *  # noqa: F401,F403
import contextlib
import io
import unittest
from pathlib import Path
from unittest import mock
from gameright.core import cli, mergeregen
from gameright.core.mergeregen import (
    conflicted_paths,
    drive,
    install_driver,
    list_generated,
    resolve_merges,
    surface_generated,
)
from gameright.core.mergerender import merge_render_run
from mergeregenkit import MergeTree, commit_all, git, merge, render, roadmap_yaml
from test_mergeregen_2 import MergeDriver_part2  # noqa: F401


class MergeDriverTests(unittest.TestCase, MergeDriver_part2):
    def setUp(self):
        # The fixture renders its generated file through the doc
        # toolset's roadmap render; a core-only install has no such
        # command, and the witnesses skip there (the house pattern).
        from gameright.core.registry import load_registry

        ids = {c.id for c in load_registry().commands()}
        if "doc roadmap" not in ids:
            self.skipTest("doc toolset not installed in this environment")
        self.tree = MergeTree()
        self.addCleanup(self.tree.close)

    def test_declarations_come_from_the_surface_detection(self):
        declared, problems = surface_generated(self.tree.work)
        self.assertEqual(problems, [])
        self.assertIn("roadmap", declared)
        self.assertEqual(
            declared["roadmap"].paths, ("ROADMAP.md", "roadmap-badge.json")
        )
        self.assertEqual(declared["roadmap"].sources, ("design/roadmap.yaml",))

    def test_a_merge_of_two_rerendered_branches_stops_on_the_textual_conflict(self):
        # The fixture's branches both re-render the roadmap —
        # the pre-decoupling branch form — so their rendered
        # copies conflict as text. Under GR #2027 the surface
        # is not routed (the install writes no pattern for
        # it), so nothing regenerates the file mid-merge: the
        # merge stops on the genuine same-lines conflict, the
        # residual the decoupling keeps, and the resolver
        # test below walks the new form from here. (In the
        # decoupled branch form a branch carries no rendered
        # copy at all, and this conflict never forms.)
        found = install_driver(self.tree.work)
        self.assertEqual(found.status, "PASS", found.lines)
        attributes = (self.tree.work / ".gitattributes").read_text(encoding="utf-8")
        self.assertNotIn("ROADMAP.md", attributes)
        proc = self.tree.stop_merge()
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("ROADMAP.md", conflicted_paths(self.tree.work))
        self.assertIn("design/roadmap.yaml", conflicted_paths(self.tree.work))

    def test_drive_stands_down_for_a_merge_rendered_surface(self):
        # GR #2027: the roadmap renders at the merge, so its
        # files are not routed to the driver — a file that
        # still arrives here stands on a stale routing, and
        # the driver stands down: the standing copy is taken
        # (exit 0), the merge proceeds, and the merge act
        # re-renders the surface on the merged tree. git runs
        # a merge driver at the tree's top level; the direct
        # call stands in that place.
        stderr = io.StringIO()
        previous = Path.cwd()
        try:
            import os

            os.chdir(self.tree.work)
            with contextlib.redirect_stderr(stderr):
                code = drive(["base", "ours", "theirs", "7", "ROADMAP.md"])
        finally:
            os.chdir(previous)
        self.assertEqual(code, 0)
        text = stderr.getvalue()
        self.assertIn("ROADMAP.md", text)
        self.assertIn("the roadmap surface", text)
        self.assertIn("renders at the Pages publish", text)

    def test_resolver_refuses_a_merge_rendered_surface_then_the_merge_act_renders(self):
        # GR #2027's whole form in one merge: the roadmap's
        # rendered file conflicts, the resolver refuses it —
        # the surface carries no decisions for a regeneration
        # to adjudicate — the person takes a side by hand,
        # the merge lands, and the merge act renders the
        # surface correct on the merged tree.
        proc = self.tree.stop_merge()
        self.assertNotEqual(proc.returncode, 0)
        conflicts = conflicted_paths(self.tree.work)
        self.assertIn("ROADMAP.md", conflicts)
        self.assertIn("design/roadmap.yaml", conflicts)
        self.assertIn("notes.txt", conflicts)

        first = resolve_merges(self.tree.work)
        self.assertEqual(first.status, "FAIL", first.lines)
        text = "\n".join(first.lines)
        self.assertIn("renders at the Pages publish", text)
        self.assertIn("remove it rather than taking a side", text)
        self.assertIn("by hand: design/roadmap.yaml", text)
        self.assertIn("by hand: notes.txt", text)
        # The hand-authored file is never touched: its markers
        # stand exactly as the merge left them.
        notes = (self.tree.work / "notes.txt").read_text(encoding="utf-8")
        self.assertIn("<<<<<<<", notes)
        self.assertIn("ROADMAP.md", conflicted_paths(self.tree.work))

        # The person resolves the source and the hand file,
        # and takes a side for the rendered file — either
        # side, because the merge act re-renders it.
        (self.tree.work / "design" / "roadmap.yaml").write_text(
            roadmap_yaml("First piece, final"), encoding="utf-8"
        )
        git(self.tree.work, "add", "design/roadmap.yaml")
        (self.tree.work / "notes.txt").write_text(
            "alpha, settled\nbeta\ngamma\n", encoding="utf-8"
        )
        git(self.tree.work, "add", "notes.txt")
        git(self.tree.work, "checkout", "--ours", "ROADMAP.md")
        git(self.tree.work, "add", "ROADMAP.md")

        second = resolve_merges(self.tree.work)
        self.assertEqual(second.status, "PASS", second.lines)
        self.assertEqual(conflicted_paths(self.tree.work), {})
        commit_all(self.tree.work, "Merge branch two")
        self.assertEqual(
            git(self.tree.work, "log", "-1", "--format=%s").stdout.strip(),
            "Merge branch two",
        )

        # The merge act renders the surface on the merged
        # tree: the taken side's stale copy is replaced by
        # the merged sources' render.
        found = merge_render_run(self.tree.work)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["rendered"], "roadmap")
        rendered = (self.tree.work / "ROADMAP.md").read_text(encoding="utf-8")
        self.assertIn("First piece, final", rendered)
        self.assertNotIn("<<<<<<<", rendered)

    def test_resolver_noops_on_a_clean_tree(self):
        found = resolve_merges(self.tree.work)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn("No merge conflicts stand", found.lines[0])

    def test_baselines_render_names_its_missing_merge(self):
        code, output = mergeregen.run_surface_render(self.tree.work, "baselines")
        self.assertEqual(code, 1)
        self.assertIn("MERGE_HEAD", output)
