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

    def test_installed_driver_stops_the_merge_on_the_generated_file(self):
        # On a stock git the installed config makes git invoke
        # the driver mid-merge, and its finding stands on the
        # merge's stderr (witnessed directly in
        # test_drive_names_the_surface_and_never_merges). This
        # VM's git wrapper strips merge.*.driver config before
        # git acts, so here the same merge stops on the textual
        # conflict instead; the stop and the standing conflict
        # are what both environments share, and they are what
        # this test pins.
        found = install_driver(self.tree.work)
        self.assertEqual(found.status, "PASS", found.lines)
        proc = self.tree.stop_merge()
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("ROADMAP.md", conflicted_paths(self.tree.work))
        self.assertIn("design/roadmap.yaml", conflicted_paths(self.tree.work))

    def test_drive_names_the_surface_and_never_merges(self):
        # git runs a merge driver at the tree's top level; the
        # direct call stands in that place.
        stderr = io.StringIO()
        previous = Path.cwd()
        try:
            import os

            os.chdir(self.tree.work)
            with contextlib.redirect_stderr(stderr):
                code = drive(["base", "ours", "theirs", "7", "ROADMAP.md"])
        finally:
            os.chdir(previous)
        self.assertEqual(code, 1)
        text = stderr.getvalue()
        self.assertIn("ROADMAP.md", text)
        self.assertIn("the roadmap surface", text)
        self.assertIn("will not be merged as text", text)

    def test_resolver_refuses_over_a_conflicted_source_then_resolves(self):
        proc = self.tree.stop_merge()
        self.assertNotEqual(proc.returncode, 0)
        conflicts = conflicted_paths(self.tree.work)
        self.assertIn("ROADMAP.md", conflicts)
        self.assertIn("design/roadmap.yaml", conflicts)
        self.assertIn("notes.txt", conflicts)

        first = resolve_merges(self.tree.work)
        self.assertEqual(first.status, "FAIL", first.lines)
        text = "\n".join(first.lines)
        self.assertIn("still conflicted", text)
        self.assertIn("design/roadmap.yaml", text)
        self.assertIn("by hand: notes.txt", text)
        # The hand-authored file is never touched: its markers
        # stand exactly as the merge left them.
        notes = (self.tree.work / "notes.txt").read_text(encoding="utf-8")
        self.assertIn("<<<<<<<", notes)
        self.assertIn("ROADMAP.md", conflicted_paths(self.tree.work))

        # The person resolves the source and the hand file;
        # the generated file is then the resolver's.
        (self.tree.work / "design" / "roadmap.yaml").write_text(
            roadmap_yaml("First piece, final"), encoding="utf-8"
        )
        git(self.tree.work, "add", "design/roadmap.yaml")
        (self.tree.work / "notes.txt").write_text(
            "alpha, settled\nbeta\ngamma\n", encoding="utf-8"
        )
        git(self.tree.work, "add", "notes.txt")

        second = resolve_merges(self.tree.work)
        self.assertEqual(second.status, "PASS", second.lines)
        self.assertEqual(conflicted_paths(self.tree.work), {})
        rendered = (self.tree.work / "ROADMAP.md").read_text(encoding="utf-8")
        self.assertIn("First piece, final", rendered)
        self.assertNotIn("<<<<<<<", rendered)
        commit_all(self.tree.work, "Merge branch two")
        self.assertEqual(
            git(self.tree.work, "log", "-1", "--format=%s").stdout.strip(),
            "Merge branch two",
        )

    def test_resolver_refuses_a_delete_against_a_change(self):
        git(self.tree.work, "checkout", "-q", "-b", "one", "main")
        (self.tree.work / "design" / "roadmap.yaml").write_text(
            roadmap_yaml("First piece, renamed"), encoding="utf-8"
        )
        render(self.tree.work)
        commit_all(self.tree.work, "Rename and render")
        git(self.tree.work, "checkout", "-q", "-b", "two", "main")
        git(self.tree.work, "rm", "-q", "ROADMAP.md")
        commit_all(self.tree.work, "Delete the rendered file")
        git(self.tree.work, "checkout", "-q", "one")
        proc = merge(self.tree.work, "two")
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("ROADMAP.md", conflicted_paths(self.tree.work))
        found = resolve_merges(self.tree.work)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertIn("deleted a file", "\n".join(found.lines))
        self.assertIn("ROADMAP.md", conflicted_paths(self.tree.work))

    def _stopped_merge_with_sources_settled(self):
        self.tree.stop_merge()
        (self.tree.work / "design" / "roadmap.yaml").write_text(
            roadmap_yaml("First piece, final"), encoding="utf-8"
        )
        git(self.tree.work, "add", "design/roadmap.yaml")
        (self.tree.work / "notes.txt").write_text(
            "alpha, settled\nbeta\ngamma\n", encoding="utf-8"
        )
        git(self.tree.work, "add", "notes.txt")

    def test_resolver_refuses_a_failed_render(self):
        self._stopped_merge_with_sources_settled()
        with mock.patch.object(
            mergeregen, "run_surface_render", return_value=(1, "kaboom\n")
        ):
            found = resolve_merges(self.tree.work)
        self.assertEqual(found.status, "FAIL", found.lines)
        text = "\n".join(found.lines)
        self.assertIn("render failed", text)
        self.assertIn("kaboom", text)
        self.assertIn("ROADMAP.md", conflicted_paths(self.tree.work))

    def test_resolver_refuses_a_regeneration_that_never_settles(self):
        self._stopped_merge_with_sources_settled()
        target = self.tree.work / "ROADMAP.md"

        def unsettling_render(root, key):
            with target.open("a", encoding="utf-8") as handle:
                handle.write("another line\n")
            return 0, ""

        with mock.patch.object(
            mergeregen, "run_surface_render", side_effect=unsettling_render
        ):
            found = resolve_merges(self.tree.work)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertIn("did not converge", "\n".join(found.lines))
        self.assertIn("ROADMAP.md", conflicted_paths(self.tree.work))

    def test_resolver_noops_on_a_clean_tree(self):
        found = resolve_merges(self.tree.work)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn("No merge conflicts stand", found.lines[0])

    def test_baselines_render_names_its_missing_merge(self):
        code, output = mergeregen.run_surface_render(self.tree.work, "baselines")
        self.assertEqual(code, 1)
        self.assertIn("MERGE_HEAD", output)
