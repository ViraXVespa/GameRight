from gateskit import *  # noqa: F401,F403
import json
import tempfile
import unittest
from pathlib import Path
from gameright.godot.gates import (
    GodotRun,
    _baseline_rows,
    _smoke_argv,
    _smoke_fatal,
    build_gate,
    gd_load,
    godot_bin,
    godot_import,
    parse_warn_log,
    smoke_fatal_lines,
    smoke_flag_pattern,
    smoke_phases_for,
    smokes,
    warnscan,
)
from gateskit import CUSTOM_MAIN_GD, GODOT, MAIN_GD, MAIN_TSCN, make_project, write


@unittest.skipUnless(GODOT, "no Godot binary on this machine")
class RealGodotTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def test_gd_load_good_and_broken(self):
        make_project(self.root)
        write(self.root, "broken.gd", "extends Node\nfunc f() -> int:\n\tvar x := 1)\n\treturn x\n")
        ok = gd_load(self.root, files=["good.gd"], timeout=120)
        self.assertEqual(ok.status, "PASS", ok.lines)
        bad = gd_load(self.root, files=["good.gd", "broken.gd"], timeout=120)
        self.assertEqual(bad.status, "FAIL")
        self.assertEqual(bad.fields["failed"], 1)
        self.assertTrue(any("broken.gd" in line for line in bad.lines))
        self.assertFalse(any(line.startswith("FAIL\tgood.gd") for line in bad.lines))

    def test_gd_load_all_and_changed(self):
        make_project(self.root)
        found = gd_load(self.root, all_files=True, timeout=120)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertGreaterEqual(found.fields["files"], 2)

    def test_import_catches_parse_error(self):
        make_project(self.root)
        write(self.root, "scripts/bad.gd", "extends Node\nfunc f() -> void:\n\tvar x :=\n")
        (self.root / "scripts").mkdir(exist_ok=True)
        found = godot_import(self.root, timeout=120)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["clean"], "false")

    def test_import_clean_project_passes(self):
        make_project(self.root)
        found = godot_import(self.root, timeout=120)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["clean"], "true")

    def test_smoke_phases_pass_and_fail(self):
        make_project(self.root, main=True)
        write(self.root, "main.gd", MAIN_GD)
        write(self.root, "main.tscn", MAIN_TSCN)
        ok = smokes(self.root, phases=[1], timeout=120)
        self.assertEqual(ok.status, "PASS", ok.lines)
        bad = smokes(self.root, phases=[2], timeout=120)
        self.assertEqual(bad.status, "FAIL")
        self.assertTrue(any("ok=false" in line for line in bad.lines))

    def test_smoke_custom_flag_pattern_end_to_end(self):
        # The game answers only its own flag spelling (the
        # default spelling draws ok=false). Undeclared, the gate
        # fails the tree — the seam issue #301 names. With the
        # tree's smoke_flag declaration, the same project passes.
        make_project(self.root, main=True)
        write(self.root, "main.gd", CUSTOM_MAIN_GD)
        write(self.root, "main.tscn", MAIN_TSCN)
        undeclared = smokes(self.root, phases=[1], timeout=120)
        self.assertEqual(undeclared.status, "FAIL")
        write(
            self.root,
            "design/routes.yaml",
            'smoke_flag: "--acme-phase{phase}-check"\n',
        )
        declared = smokes(self.root, phases=[1], timeout=120)
        self.assertEqual(declared.status, "PASS", declared.lines)

    def test_smoke_flag_without_placeholder_is_refused(self):
        make_project(self.root, main=True)
        write(self.root, "main.gd", MAIN_GD)
        write(self.root, "main.tscn", MAIN_TSCN)
        write(self.root, "design/routes.yaml", 'smoke_flag: "--acme-smoke"\n')
        found = smokes(self.root, phases=[1], timeout=120)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any("{phase}" in line for line in found.lines), found.lines
        )

    def test_smoke_flag_not_a_string_is_refused(self):
        make_project(self.root, main=True)
        write(self.root, "main.gd", MAIN_GD)
        write(self.root, "main.tscn", MAIN_TSCN)
        write(self.root, "design/routes.yaml", "smoke_flag:\n  nested: x\n")
        found = smokes(self.root, phases=[1], timeout=120)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any("one string" in line for line in found.lines), found.lines
        )

    def test_warnscan_baseline_roundtrip(self):
        make_project(self.root, main=True)
        write(
            self.root,
            "main.gd",
            "extends Node\n\nfunc _ready() -> void:\n"
            '\tpush_warning("fixture warning")\n\tget_tree().quit(0)\n',
        )
        write(self.root, "main.tscn", MAIN_TSCN)
        baseline = self.root / "baseline.json"
        first = warnscan(self.root, save_baseline=str(baseline), timeout=120)
        self.assertTrue(baseline.is_file(), first.lines)
        rows = json.loads(baseline.read_text(encoding="utf-8"))
        self.assertTrue(any(r["kind"] == "warning" for r in rows), rows)
        # A warning alone is not hard: no baseline -> PASS; with the
        # baseline -> still PASS (nothing new).
        self.assertEqual(first.status, "PASS", first.lines)
        second = warnscan(self.root, baseline=str(baseline), timeout=120)
        self.assertEqual(second.status, "PASS", second.lines)
        self.assertEqual(second.fields["new"], 0)

    def test_warnscan_new_finding_fails(self):
        make_project(self.root, main=True)
        write(self.root, "main.gd", "extends Node\n\nfunc _ready() -> void:\n\tget_tree().quit(0)\n")
        write(self.root, "main.tscn", MAIN_TSCN)
        baseline = self.root / "baseline.json"
        warnscan(self.root, save_baseline=str(baseline), timeout=120)
        write(
            self.root,
            "main.gd",
            "extends Node\n\nfunc _ready() -> void:\n"
            '\tpush_error("fixture boom")\n\tget_tree().quit(0)\n',
        )
        found = warnscan(self.root, baseline=str(baseline), timeout=120)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertGreaterEqual(found.fields["new"], 1)

    def test_warnscan_save_baseline_through_a_file_fails_plainly(self):
        # Round-12 audit F1 (sweep): saving the baseline prepared
        # its folder with the same unguarded mkdir shape as the
        # named writers — a path through an existing file died as
        # a raw traceback after an otherwise clean scan.
        make_project(self.root, main=True)
        write(self.root, "main.gd", MAIN_GD)
        write(self.root, "main.tscn", MAIN_TSCN)
        blocker = self.root / "blocker"
        blocker.write_text("a file, not a folder", encoding="utf-8")
        found = warnscan(
            self.root, save_baseline=str(blocker / "baseline.json"), timeout=120)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(any("baseline could not be saved" in line
                            for line in found.lines), found.lines)
        self.assertFalse(any("Traceback" in line for line in found.lines))

    def test_warnscan_baseline_not_json_fails_plainly(self):
        make_project(self.root, main=True)
        write(self.root, "main.gd", MAIN_GD)
        write(self.root, "main.tscn", MAIN_TSCN)
        baseline = self.root / "baseline.json"
        baseline.write_text("not json {", encoding="utf-8")
        found = warnscan(self.root, baseline=str(baseline), timeout=120)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(any("baseline is not readable JSON" in line
                            for line in found.lines), found.lines)

    def test_warnscan_baseline_not_a_list_fails_plainly(self):
        make_project(self.root, main=True)
        write(self.root, "main.gd", MAIN_GD)
        write(self.root, "main.tscn", MAIN_TSCN)
        baseline = self.root / "baseline.json"
        baseline.write_text('{"kind": "warning"}', encoding="utf-8")
        found = warnscan(self.root, baseline=str(baseline), timeout=120)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(any("baseline is not a list of findings" in line
                            for line in found.lines), found.lines)
