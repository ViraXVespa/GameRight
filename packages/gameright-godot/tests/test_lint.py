"""Lint group tests: the GDScript hygiene writers (split, move, requal, blanks).

The write paths are the point, as with doc patch: every refusal case
asserts the whole tree is byte-for-byte unchanged afterwards — a code
writer that writes on a refused op is worse than no writer. Fixtures
are small GDScript trees (plus git, where the op's semantics need it).
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-doc" / "src"))

from gameright.godot import gates
from gameright.godot.lint import build_blanks, build_move, build_requal, build_split, collapse_blanks, live_gd
from gameright.core.found import Found

import fixtures  # noqa: E402


class TreeCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def write(self, rel: str, text: str) -> Path:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))
        return path

    def write_bytes(self, rel: str, data: bytes) -> Path:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def read(self, rel: str) -> str:
        return (self.root / rel).read_bytes().decode("utf-8")

    def snapshot(self) -> dict[str, bytes]:
        out = {}
        for p in sorted(self.root.rglob("*")):
            if p.is_file() and ".git" not in p.parts and ".godot" not in p.parts:
                out[p.relative_to(self.root).as_posix()] = p.read_bytes()
        return out

    def git(self, *args: str) -> None:
        subprocess.run(
            ["git", "-C", str(self.root), "-c", "user.email=t@t", "-c", "user.name=t", *args],
            check=True,
            capture_output=True,
        )

    def git_init_commit(self) -> None:
        self.git("init", "-q")
        self.git("add", "-A")
        self.git("commit", "-qm", "fixture")


# ---------------------------------------------------------------------------
# requal
# ---------------------------------------------------------------------------

FACADE = (
    "extends Node\n\n"
    'const Help := preload("res://scripts/fac/help.gd")\n\n'
    "func go() -> void:\n"
    "\twalk()\n"
    "\tprint(NAME)\n"
    "\t# walk() is the mover\n"
)
HELPER = (
    "extends Object\n\n"
    'const NAME := "fac"\n\n'
    "static func walk() -> void:\n"
    "\tpass\n"
)


class LiveGdRootsTests(TreeCase):
    """Issue #64: the lint group's live set is the same code-roots
    universe the checks verdict over — a tree that declares its
    roots (design/routes.yaml code_roots) has its real code seen."""

    def test_default_roots_without_a_declaration(self):
        self.write("scripts/a.gd", "extends Node\n")
        self.write("src/b.gd", "extends Node\n")
        rels = [p.relative_to(self.root).as_posix() for p in live_gd(self.root)]
        self.assertEqual(rels, ["scripts/a.gd"])

    def test_declared_src_roots_are_the_live_set(self):
        self.write("design/routes.yaml", "code_roots: [src]\n")
        self.write("scripts/a.gd", "extends Node\n")
        self.write("src/b.gd", "extends Node\n")
        rels = [p.relative_to(self.root).as_posix() for p in live_gd(self.root)]
        self.assertEqual(rels, ["src/b.gd"])


class RequalTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("project.godot", "config_version=5\n")
        self.write("scripts/fac.gd", FACADE)
        self.write("scripts/fac/help.gd", HELPER)

    def requal(self, **opts):
        opts.setdefault("sym", [])
        return build_requal(self.root, "scripts/fac.gd", opts)

    def test_rewrite_qualifies_code_only(self):
        found = self.requal()
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["changed"], 1)
        text = self.read("scripts/fac.gd")
        self.assertIn("\tHelp.walk()\n", text)
        self.assertIn("\tprint(Help.NAME)\n", text)
        self.assertIn("\t# walk() is the mover\n", text)  # comment left as is

    def test_all_rewrites_comments_too(self):
        found = self.requal(all=True)
        self.assertEqual(found.status, "PASS")
        self.assertIn("# Help.walk() is the mover", self.read("scripts/fac.gd"))

    def test_check_fails_before_and_passes_after(self):
        before = self.snapshot()
        found = self.requal(check=True)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["problems"], 2)
        self.assertTrue(any(l.startswith("BARE scripts/fac.gd:") for l in found.lines))
        self.assertEqual(self.snapshot(), before)  # check edits nothing
        self.requal()
        self.assertEqual(self.requal(check=True).status, "PASS")

    def test_second_run_is_a_noop(self):
        self.requal()
        mid = self.snapshot()
        found = self.requal()
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["changed"], 0)
        self.assertEqual(self.snapshot(), mid)

    def test_dry_run_writes_nothing(self):
        before = self.snapshot()
        found = self.requal(dry_run=True)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["changed"], 1)
        self.assertEqual(self.snapshot(), before)

    def test_manual_sym(self):
        self.write("scripts/plain.gd", "extends Node\n\nfunc go() -> void:\n\twalk()\n")
        found = build_requal(self.root, "scripts/plain.gd", {"sym": ["walk=Help"]})
        self.assertEqual(found.status, "PASS")
        self.assertIn("\tHelp.walk()\n", self.read("scripts/plain.gd"))

    def test_bad_sym_is_refused(self):
        before = self.snapshot()
        found = self.requal(sym=["walkHelp"])
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(self.snapshot(), before)

    def test_missing_file_is_refused(self):
        before = self.snapshot()
        found = build_requal(self.root, "scripts/nope.gd", {"sym": []})
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(self.snapshot(), before)

    def test_ambiguous_name_is_noted_not_rewritten(self):
        self.write("scripts/fac/help2.gd", "extends Object\n\nstatic func walk() -> void:\n\tpass\n")
        self.write(
            "scripts/fac.gd",
            FACADE.replace(
                'const Help := preload("res://scripts/fac/help.gd")',
                'const Help := preload("res://scripts/fac/help.gd")\nconst Help2 := preload("res://scripts/fac/help2.gd")',
            ),
        )
        found = self.requal()
        self.assertEqual(found.status, "PASS")
        self.assertTrue(any("ambiguous walk" in l for l in found.lines))
        self.assertIn("\twalk()\n", self.read("scripts/fac.gd"))


class RequalBadCallerTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("project.godot", "config_version=5\n")
        self.write(
            "scripts/a.gd",
            "extends Node\n\nfunc foo() -> void:\n\tpass\n\nfunc bar() -> void:\n\tpass\n",
        )
        self.write(
            "scripts/b.gd",
            'extends Node\n\nconst A := preload("res://scripts/a.gd")\n\nfunc f() -> void:\n\tA.foo()\n',
        )
        self.git_init_commit()
        # foo is removed from a.gd after the commit; b.gd still calls it.
        self.write("scripts/a.gd", "extends Node\n\nfunc bar() -> void:\n\tpass\n")

    def test_check_reports_the_dangling_caller(self):
        found = build_requal(self.root, "scripts/a.gd", {"sym": [], "check": True})
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("BAD-CALLER scripts/b.gd" in l and "A.foo" in l for l in found.lines))


# ---------------------------------------------------------------------------
# split
# ---------------------------------------------------------------------------

STATIC_FACADE = (
    "extends RefCounted\n\n"
    "const LIMIT := 10\n\n"
    "static func walk() -> int:\n"
    "\treturn LIMIT\n\n"
    "static func stay() -> int:\n"
    "\treturn walk()\n"
)

NODE_FACADE = (
    "extends Node3D\n\n"
    "var dead := false\n\n"
    "func hit() -> void:\n"
    "\tif not dead:\n"
    "\t\t_die()\n\n"
    "func _ready() -> void:\n"
    "\tif not tree_entered.is_connected(_die):\n"
    "\t\ttree_entered.connect(_die)\n\n"
    "func _die() -> void:\n"
    "\tdead = true\n"
    '\tremove_from_group("x")\n'
    "\tprint(global_position)\n"
    "\tvar tw := create_tween()\n"
    "\ttw.finished.connect(queue_free)\n\n"
    "func _drop() -> void:\n"
    "\tvar host := get_parent()\n"
    "\tprint(host)\n\n"
    "func _constant() -> int:\n"
    "\treturn 1\n"
)


class SplitTests(TreeCase):
    def setUp(self):
        super().setUp()
        self.write("project.godot", "config_version=5\n")

    def plan(self, plan: dict) -> Path:
        return self.write("plan.json", json.dumps(plan))

    def split(self, plan: dict, **opts):
        opts.setdefault("plan", str(self.plan(plan)))
        return build_split(self.root, "scripts/brk.gd", opts)

    def test_list_mode(self):
        self.write("scripts/brk.gd", STATIC_FACADE)
        found = build_split(self.root, "scripts/brk.gd", {})
        self.assertEqual(found.status, "INFO")
        self.assertTrue(any(l.startswith("func  walk") for l in found.lines))

    def test_static_split(self):
        self.write("scripts/brk.gd", STATIC_FACADE)
        found = self.split({"brk_walk": ["walk", "LIMIT"]})
        self.assertEqual(found.status, "PASS", found.lines)
        # "walk" is a generic rest, so the cluster naming rule keeps the
        # qualifier: the helper is brk_walk.gd, not walk.gd.
        helper = self.read("scripts/brk/brk_walk.gd")
        self.assertIn("const LIMIT := 10", helper)
        self.assertIn("static func walk() -> int:", helper)
        facade = self.read("scripts/brk.gd")
        self.assertIn('const Walk := preload("res://scripts/brk/brk_walk.gd")', facade)
        self.assertIn("return Walk.walk()", facade)
        self.assertNotIn("const LIMIT := 10", facade)
        self.assertIn("static func stay() -> int:", facade)

    def test_split_dry_run_writes_nothing(self):
        self.write("scripts/brk.gd", STATIC_FACADE)
        plan = self.plan({"brk_walk": ["walk", "LIMIT"]})
        before = self.snapshot()
        found = build_split(self.root, "scripts/brk.gd", {"plan": str(plan), "dry_run": True})
        self.assertEqual(found.status, "PASS")
        self.assertTrue(found.fields["dry_run"])
        self.assertEqual(self.snapshot(), before)
        self.assertFalse((self.root / "scripts/brk").exists())

    def test_unknown_name_is_refused(self):
        self.write("scripts/brk.gd", STATIC_FACADE)
        plan = self.plan({"brk_walk": ["nope"]})
        before = self.snapshot()
        found = build_split(self.root, "scripts/brk.gd", {"plan": str(plan)})
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(self.snapshot(), before)

    def test_facade_only_use_is_refused(self):
        src = STATIC_FACADE + "\nstatic func uses_stay() -> int:\n\treturn stay()\n"
        self.write("scripts/brk.gd", src)
        plan = self.plan({"brk_walk": ["walk", "uses_stay"]})
        before = self.snapshot()
        found = build_split(self.root, "scripts/brk.gd", {"plan": str(plan)})
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(any("facade-only" in l for l in found.lines))
        self.assertEqual(self.snapshot(), before)

    def test_instance_split_gets_a_host_param(self):
        self.write("scripts/brk.gd", NODE_FACADE)
        found = self.split({"brk_die": ["_die"]})
        self.assertEqual(found.status, "PASS", found.lines)
        helper = self.read("scripts/brk/die.gd")
        self.assertIn("static func _die(host: Node3D)", helper)
        self.assertIn("host.remove_from_group", helper)
        self.assertIn("host.global_position", helper)
        self.assertIn("host.dead = true", helper)
        facade = self.read("scripts/brk.gd")
        self.assertIn("Die._die(self)", facade)

    def test_state_free_instance_func_gets_underscore_host(self):
        self.write("scripts/brk.gd", NODE_FACADE)
        found = self.split({"brk_constant": ["_constant"]})
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertIn("_host: Node3D", self.read("scripts/brk/constant.gd"))

    def test_local_named_host_is_refused(self):
        self.write("scripts/brk.gd", NODE_FACADE)
        plan = self.plan({"brk_drop": ["_drop"]})
        before = self.snapshot()
        found = build_split(self.root, "scripts/brk.gd", {"plan": str(plan)})
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(self.snapshot(), before)

    def test_compile_failure_rolls_everything_back(self):
        self.write("scripts/brk.gd", STATIC_FACADE)
        plan = self.plan({"brk_walk": ["walk", "LIMIT"]})
        before = self.snapshot()
        fake = Found(lines=["gd-load: 2 script(s), 1 failed"], status="FAIL", fields={})
        with mock.patch.object(gates, "godot_bin", return_value=Path("/fake/godot")), mock.patch.object(
            gates, "gd_load", return_value=fake
        ):
            found = build_split(self.root, "scripts/brk.gd", {"plan": str(plan)})
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["compile_fail"], 1)
        self.assertEqual(self.snapshot(), before)
        self.assertFalse((self.root / "scripts/brk").exists())


@unittest.skipUnless(gates.godot_bin(), "no Godot binary on this machine")
class SplitRealGodotTests(TreeCase):
    def test_split_result_compiles(self):
        self.write("project.godot", 'config_version=5\n[application]\nconfig/name="t"\n')
        self.write("scripts/brk.gd", STATIC_FACADE)
        plan = self.write("plan.json", json.dumps({"brk_walk": ["walk", "LIMIT"]}))
        found = build_split(self.root, "scripts/brk.gd", {"plan": str(plan)})
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["compile"], "pass")


# ---------------------------------------------------------------------------
# move
# ---------------------------------------------------------------------------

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


# ---------------------------------------------------------------------------
# blanks
# ---------------------------------------------------------------------------


class BlanksTests(TreeCase):
    def test_collapse_cases(self):
        cases = (
            (".py", 'X = """a\n\n\nb"""\n\n\n\ny = 1\n', 'X = """a\n\n\nb"""\n\ny = 1\n'),
            (".gd", 'const S := """\nx\n\n\ny\n"""\n\n\nvar z := 1\n', 'const S := """\nx\n\n\ny\n"""\n\nvar z := 1\n'),
            (".md", "# T\n\n\n```\na\n\n\nb\n```\n", "# T\n\n```\na\n\n\nb\n```\n"),
            (".md", "a\n\n\n\nb\n", "a\n\nb\n"),
        )
        for suffix, src, want in cases:
            with self.subTest(suffix=suffix):
                self.assertEqual(collapse_blanks(src, suffix), want)

    def test_blanks_run_and_idempotency(self):
        self.write("a.py", "x = 1\n\n\n\ny = 2\n")
        self.write("sub/b.md", "# T\n\n\n\nbody\n")
        self.write("design/changelog/old.md", "history\n\n\n\nkept\n")
        found = build_blanks(self.root, {})
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["changed"], 2)
        self.assertEqual(self.read("a.py"), "x = 1\n\ny = 2\n")
        self.assertEqual(self.read("design/changelog/old.md"), "history\n\n\n\nkept\n")
        again = build_blanks(self.root, {})
        self.assertEqual(again.fields["changed"], 0)

    def test_blanks_dry_run(self):
        self.write("a.py", "x = 1\n\n\n\ny = 2\n")
        before = self.snapshot()
        found = build_blanks(self.root, {"dry_run": True})
        self.assertEqual(found.fields["changed"], 1)
        self.assertEqual(self.snapshot(), before)

    def test_blanks_named_missing_path_fails_and_writes_nothing(self):
        # An explicitly named path that does not exist is a refusal
        # (the sibling writers fail the same situation plainly), not
        # a PASS over zero scanned files.
        self.write("a.py", "x = 1\n\n\n\ny = 2\n")
        before = self.snapshot()
        found = build_blanks(self.root, {"path": ["scripts/nope.gd"]})
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["changed"], 0)
        self.assertEqual(found.fields["scanned"], 0)
        self.assertIn("scripts/nope.gd", "\n".join(found.lines))
        self.assertEqual(self.snapshot(), before)

    def test_blanks_named_existing_path_still_runs(self):
        self.write("a.py", "x = 1\n\n\n\ny = 2\n")
        found = build_blanks(self.root, {"path": ["a.py"]})
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["changed"], 1)
        self.assertEqual(self.read("a.py"), "x = 1\n\ny = 2\n")

    def test_blanks_named_out_of_tree_file_fails_and_writes_nothing(self):
        # Round-12 audit F3: an explicitly named, EXISTING file
        # outside the tree (/etc/hostname in the audit) returned
        # PASS scanned=0 — the file was silently skipped, while a
        # missing path and a relative escape FAIL plainly. A named
        # path the command will not scan must FAIL the same way.
        self.write("a.py", "x = 1\n\n\n\ny = 2\n")
        outside = self.root.parent / "outside.py"
        outside.write_text("x = 1\n\n\n\ny = 2\n", encoding="utf-8")
        before = self.snapshot()
        found = build_blanks(self.root, {"path": [str(outside)]})
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["changed"], 0)
        self.assertEqual(found.fields["scanned"], 0)
        self.assertIn("named path is not in the tree", "\n".join(found.lines))
        self.assertEqual(self.snapshot(), before)
        # The out-of-tree file itself is untouched too.
        self.assertEqual(outside.read_text(encoding="utf-8"), "x = 1\n\n\n\ny = 2\n")

    def test_blanks_named_out_of_tree_directory_fails(self):
        # Round-12 audit F3, the directory half: a named directory
        # outside the tree was likewise scanned as zero files.
        found = build_blanks(self.root, {"path": [str(self.root.parent)]})
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["scanned"], 0)
        self.assertIn("named path is not in the tree", "\n".join(found.lines))

    def test_blanks_keeps_bom_and_crlf(self):
        self.write_bytes("c.gd", b"\xef\xbb\xbfextends Node\r\n\r\n\r\nfunc f() -> void:\r\n\tpass\r\n")
        found = build_blanks(self.root, {"path": ["c.gd"]})
        self.assertEqual(found.fields["changed"], 1)
        data = (self.root / "c.gd").read_bytes()
        self.assertTrue(data.startswith(b"\xef\xbb\xbf"))
        self.assertIn(b"\r\n\r\nfunc f()", data)
        self.assertNotIn(b"\r\n\r\n\r\n", data)


# ---------------------------------------------------------------------------
# CLI dispatch
# ---------------------------------------------------------------------------


class LintCliTests(TreeCase):
    def test_lint_group_lists_and_blanks_dispatches(self):
        self.write("a.py", "x = 1\n\n\n\ny = 2\n")
        code, lines = fixtures.run_cli(["lint"], self.root / "logs", lines=True)
        self.assertEqual(code, 0)
        self.assertTrue(any("gameright lint split" in l for l in lines))
        code, lines = fixtures.run_cli(["lint", "blanks", "--root", str(self.root)], self.root / "logs", lines=True)
        self.assertEqual(code, 0)
        self.assertTrue(lines[-1].startswith("RESULT PASS changed=1"))
        self.assertEqual(self.read("a.py"), "x = 1\n\ny = 2\n")

    # Issue #310: split, move and requal were named only by the godot
    # package guard's id list — their behaviour was carried by the
    # build_* tests above, but no test dispatched the commands
    # themselves. These three dispatch them over the same fixtures.

    def test_split_dispatches_with_a_plan(self):
        self.write("project.godot", "config_version=5\n")
        self.write("scripts/brk.gd", STATIC_FACADE)
        plan = self.write("plan.json", json.dumps({"brk_walk": ["walk", "LIMIT"]}))
        code, lines = fixtures.run_cli(
            ["lint", "split", "scripts/brk.gd", "--root", str(self.root), "--plan", str(plan)],
            self.root / "logs", lines=True)
        self.assertEqual(code, 0, lines)
        self.assertTrue(lines[-1].startswith("RESULT PASS"), lines)
        self.assertIn("const LIMIT := 10", self.read("scripts/brk/brk_walk.gd"))

    def test_move_dispatches_list_cluster(self):
        self.write("project.godot", "config_version=5\n")
        self.write("scripts/old/gear.gd", GEAR_FACADE)
        self.write("scripts/old/gear/turn.gd", GEAR_HELPER)
        code, lines = fixtures.run_cli(
            ["lint", "move", "--root", str(self.root), "--list-cluster", "scripts/old/gear.gd"],
            self.root / "logs", lines=True)
        self.assertEqual(code, 0, lines)
        self.assertIn("scripts/old/gear.gd", lines)
        self.assertIn("scripts/old/gear/turn.gd", lines)

    def test_requal_dispatches_and_rewrites(self):
        self.write("project.godot", "config_version=5\n")
        self.write("scripts/fac.gd", FACADE)
        self.write("scripts/fac/help.gd", HELPER)
        code, lines = fixtures.run_cli(
            ["lint", "requal", "scripts/fac.gd", "--root", str(self.root)],
            self.root / "logs", lines=True)
        self.assertEqual(code, 0, lines)
        self.assertTrue(lines[-1].startswith("RESULT PASS"), lines)
        self.assertIn("changed=1", lines[-1])
        self.assertIn("\tHelp.walk()\n", self.read("scripts/fac.gd"))


if __name__ == "__main__":
    unittest.main()
