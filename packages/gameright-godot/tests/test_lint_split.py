from lintkit import *  # noqa: F401,F403
import json
import unittest
from pathlib import Path
from unittest import mock
from gameright.godot import gates
from gameright.godot.lint import build_blanks, build_move, build_requal, build_split, collapse_blanks, live_gd
from gameright.core.found import Found
from lintkit import TreeCase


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

    def stand_imported(self) -> None:
        # gd_load's compile check skips its editor pre-import when
        # .godot/imported stands; that run's return is discarded unread
        # and the script-load passes whole on these fixtures without it
        # (GR #2627 pricing). The pre-import's asserted end-to-end
        # exercise stands in SplitRealGodotTests below.
        (self.root / ".godot" / "imported").mkdir(parents=True, exist_ok=True)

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
        self.stand_imported()
        found = self.split({"brk_walk": ["walk", "LIMIT"]})
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["compile"], "pass")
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
        self.stand_imported()
        found = self.split({"brk_die": ["_die"]})
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["compile"], "pass")
        helper = self.read("scripts/brk/die.gd")
        self.assertIn("static func _die(host: Node3D)", helper)
        self.assertIn("host.remove_from_group", helper)
        self.assertIn("host.global_position", helper)
        self.assertIn("host.dead = true", helper)
        facade = self.read("scripts/brk.gd")
        self.assertIn("Die._die(self)", facade)

    def test_state_free_instance_func_gets_underscore_host(self):
        self.write("scripts/brk.gd", NODE_FACADE)
        self.stand_imported()
        found = self.split({"brk_constant": ["_constant"]})
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["compile"], "pass")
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
