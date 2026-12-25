from lintkit import *  # noqa: F401,F403
import json
from gameright.godot.lint import build_blanks, build_move, build_requal, build_split, collapse_blanks, live_gd
from lintkit import TreeCase


GEAR_FACADE = "extends Node\n\nfunc gear() -> void:\n\tpass\n"


GEAR_HELPER = "extends Object\n\nstatic func turn() -> void:\n\tpass\n"


CALLER = (
    "extends Node\n\n"
    'const Gear := preload("res://scripts/old/gear.gd")\n\n'
    "func go() -> void:\n"
    "\tGear.gear()\n"
)


class MoveTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("project.godot", "config_version=5\n")
        self.write("scripts/old/gear.gd", GEAR_FACADE)
        self.write("scripts/old/gear/turn.gd", GEAR_HELPER)
        self.write("scripts/main.gd", CALLER)
        self.write("NOTES.md", "see `scripts/old/gear.gd` for the gear cluster\n")

    def move(self, **opts):
        return build_move(self.root, opts)

    def test_list_cluster(self):
        found = self.move(list_cluster="scripts/old/gear.gd")
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.lines, ["scripts/old/gear.gd", "scripts/old/gear/turn.gd"])

    def test_move_cluster_with_git(self):
        self.git_init_commit()
        found = self.move(stem="gear", from_dir="scripts/old", to_dir="scripts/new")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue((self.root / "scripts/new/gear.gd").is_file())
        self.assertTrue((self.root / "scripts/new/gear/turn.gd").is_file())
        self.assertFalse((self.root / "scripts/old/gear.gd").exists())
        self.assertIn('preload("res://scripts/new/gear.gd")', self.read("scripts/main.gd"))
        self.assertIn("`scripts/new/gear.gd`", self.read("NOTES.md"))
        # the run report lands in the tree's _logs, readable by look summary
        logs = list((self.root / "_logs/move-cluster").glob("*-move-cluster.txt"))
        self.assertEqual(len(logs), 1)
        from gameright.core.session import _index_rows

        rows = _index_rows(self.root / "_logs/move-cluster")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][1], "PASS")

    def test_move_files_may_be_bare_cluster_names(self):
        # The demo's cluster workflow: --files names files bare,
        # relative to the cluster dir given by --from-dir.
        found = self.move(
            stem="gear",
            from_dir="scripts/old/gear",
            files=["turn.gd"],
            to_dir="scripts/new/gear",
            dry_run=True,
        )
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue(any("turn.gd" in line for line in found.lines), found.lines)

    def test_move_dry_run_changes_nothing(self):
        self.git_init_commit()
        before = self.snapshot()
        found = self.move(stem="gear", from_dir="scripts/old", to_dir="scripts/new", dry_run=True)
        self.assertEqual(found.status, "PASS")
        self.assertTrue(found.fields["dry_run"])
        self.assertEqual(self.snapshot(), before)

    def test_destination_exists_is_refused(self):
        self.write("scripts/new/gear.gd", "extends Node\n")
        self.git_init_commit()
        before = self.snapshot()
        found = self.move(stem="gear", from_dir="scripts/old", to_dir="scripts/new")
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("destination exists" in l for l in found.lines))
        self.assertEqual(self.snapshot(), before)

    def test_relative_preload_left_behind_is_refused(self):
        self.write("scripts/a/x.gd", "extends Node\n")
        self.write("scripts/a/y.gd", 'extends Node\n\nconst X := preload("x.gd")\n')
        self.git_init_commit()
        before = self.snapshot()
        found = self.move(files=["scripts/a/x.gd"], to_dir="scripts/b")
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("no longer resolves" in l for l in found.lines))
        self.assertEqual(self.snapshot(), before)

    def test_map_rename_rewrites_bare_basenames(self):
        self.write("scripts/a/x.gd", "extends Node\n")
        self.write("design/notes.md", "the row for `x.gd` lives here\n")
        self.git_init_commit()
        plan = self.write("map.json", json.dumps({"scripts/a/x.gd": "scripts/a/renamed.gd"}))
        found = self.move(map=str(plan))
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue((self.root / "scripts/a/renamed.gd").is_file())
        self.assertIn("`renamed.gd`", self.read("design/notes.md"))

    def test_plan_with_non_list_value_is_refused(self):
        plan = self.write("plan.json", json.dumps({"scripts/new": 5}))
        before = self.snapshot()
        found = self.move(plan=str(plan))
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any("plan must be a JSON object of {to_dir: [file, ...]}" in l for l in found.lines),
            found.lines)
        self.assertEqual(self.snapshot(), before)

    def test_plan_with_non_string_entry_is_refused(self):
        plan = self.write("plan.json", json.dumps({"scripts/new": [5]}))
        before = self.snapshot()
        found = self.move(plan=str(plan))
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any("plan must be a JSON object of {to_dir: [file, ...]}" in l for l in found.lines),
            found.lines)
        self.assertEqual(self.snapshot(), before)

    def test_plan_moves_the_listed_files(self):
        # Control beside the refusals: a well-formed plan still applies.
        self.git_init_commit()
        plan = self.write("plan.json", json.dumps({"scripts/new": ["scripts/old/gear.gd"]}))
        found = self.move(plan=str(plan))
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue((self.root / "scripts/new/gear.gd").is_file())
        self.assertFalse((self.root / "scripts/old/gear.gd").exists())

    def test_no_git_tree_needs_no_git_flag(self):
        before = self.snapshot()
        found = self.move(stem="gear", from_dir="scripts/old", to_dir="scripts/new")
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("--no-git" in l for l in found.lines))
        self.assertEqual(self.snapshot(), before)
        found = self.move(stem="gear", from_dir="scripts/old", to_dir="scripts/new", no_git=True)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue((self.root / "scripts/new/gear.gd").is_file())

    def test_wrapper_left_at_old_path(self):
        self.git_init_commit()
        found = self.move(files=["scripts/old/gear.gd"], to_dir="scripts/new", wrapper=True)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(self.read("scripts/old/gear.gd"), 'extends "res://scripts/new/gear.gd"\n')

    def test_escape_is_refused(self):
        self.git_init_commit()
        before = self.snapshot()
        found = self.move(files=["scripts/old/gear.gd"], to_dir="../outside")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(self.snapshot(), before)
