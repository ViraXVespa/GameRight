from gateskit import *  # noqa: F401,F403
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from gameright.godot import gates as gates_mod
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
from gateskit import make_project


class WarnscanScopedBaselineTests(unittest.TestCase):
    """Per-area baselines + FIXED reporting (issue #280, the demo's
    non-leak diff): each finding is recorded against the run that
    produced it, the diff reports FIXED beside NEW and fails only on
    NEW, and rows from areas that did not run cleanly are not judged.
    Runs are faked at the _run_godot seam, like the dead-run tests."""

    IMPORT_WARN = (
        "WARNING: unused local 'x' in function\n"
        "   at: GDScript::reload (res://scripts/a.gd:12)\n"
    )
    BOOT_WARN = "WARNING: boot-time wobble\n   at: f (res://main.gd:7)\n"
    BOOT_WARN_2 = "WARNING: second boot wobble\n   at: g (res://main.gd:9)\n"
    BOOT_LEAK = "Leaked instance: Node:1234\n"

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.fake_exe = str(Path(__file__).resolve())

    def _project(self, name="proj", *, main=True):
        return make_project(Path(self._tmp.name) / name, main=main)

    def _scan(self, root, import_text="", boot_text="", boot_exit=0, **kw):
        def fake_run(exe, root_, argv, timeout):
            if "--import" in argv:
                return GodotRun(0, False, 1, import_text, "")
            return GodotRun(boot_exit, False, 1, boot_text, "")

        with mock.patch.object(gates_mod.runner, "_run_godot", side_effect=fake_run):
            return warnscan(root, godot=self.fake_exe, timeout=10, **kw)

    def _save(self, root, **scan_kw):
        baseline = root / "baseline.json"
        found = self._scan(root, save_baseline=str(baseline), **scan_kw)
        self.assertEqual(found.status, "PASS", found.lines)
        return baseline, json.loads(baseline.read_text(encoding="utf-8"))

    def test_saved_baseline_rows_are_scoped_per_area(self):
        root = self._project()
        _, rows = self._save(
            root, import_text=self.IMPORT_WARN, boot_text=self.BOOT_WARN)
        by_area = {}
        for row in rows:
            by_area.setdefault(row["area"], []).append(row)
        self.assertEqual(sorted(by_area), ["boot", "import"])
        self.assertTrue(any(r["kind"] == "warning" for r in by_area["import"]))
        self.assertTrue(any(r["kind"] == "warning" for r in by_area["boot"]))

    def test_roundtrip_scoped_baseline_passes(self):
        root = self._project()
        baseline, _ = self._save(
            root, import_text=self.IMPORT_WARN, boot_text=self.BOOT_WARN)
        found = self._scan(
            root, import_text=self.IMPORT_WARN, boot_text=self.BOOT_WARN,
            baseline=str(baseline))
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["new"], 0)
        self.assertEqual(found.fields["fixed"], 0)

    def test_fixed_rows_are_reported_and_never_fail(self):
        root = self._project()
        baseline, _ = self._save(
            root, import_text=self.IMPORT_WARN, boot_text=self.BOOT_WARN)
        found = self._scan(
            root, import_text=self.IMPORT_WARN, boot_text="",
            baseline=str(baseline))
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["new"], 0)
        self.assertEqual(found.fields["fixed"], 1)
        self.assertTrue(
            any(line.startswith("FIXED\tboot\twarning") for line in found.lines),
            found.lines,
        )

    def test_new_finding_in_a_scoped_area_still_fails(self):
        root = self._project(main=False)
        baseline, _ = self._save(root, import_text=self.IMPORT_WARN)
        found = self._scan(
            root,
            import_text=self.IMPORT_WARN
            + "WARNING: a brand new thing\n   at: h (res://scripts/c.gd:1)\n",
            baseline=str(baseline))
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["new"], 1)
        self.assertTrue(
            any(line.startswith("NEW\timport\twarning") for line in found.lines),
            found.lines,
        )

    def test_area_not_run_rows_are_not_judged(self):
        root = self._project(main=False)
        baseline = root / "baseline.json"
        baseline.write_text(json.dumps([
            {"area": "import", "kind": "warning",
             "norm": "WARNING: unused local 'x' in function",
             "site": "res://scripts/a.gd:12"},
            {"area": "boot", "kind": "warning",
             "norm": "WARNING: boot-time wobble", "site": "res://main.gd:7"},
        ]), encoding="utf-8")
        found = self._scan(
            root, import_text=self.IMPORT_WARN, baseline=str(baseline))
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["fixed"], 0)
        self.assertTrue(
            any("not judged" in line and "boot" in line for line in found.lines),
            found.lines,
        )

    def test_dead_area_rows_are_not_judged(self):
        root = self._project()
        baseline = root / "baseline.json"
        baseline.write_text(json.dumps([
            {"area": "boot", "kind": "warning",
             "norm": "WARNING: boot-time wobble", "site": "res://main.gd:7"},
        ]), encoding="utf-8")
        found = self._scan(
            root, import_text="", boot_text="", boot_exit=1,
            baseline=str(baseline))
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["fixed"], 0)
        self.assertTrue(
            any("not judged" in line and "boot" in line for line in found.lines),
            found.lines,
        )

    def test_legacy_unscoped_rows_match_any_area_and_are_never_fixed(self):
        root = self._project()
        baseline = root / "baseline.json"
        baseline.write_text(json.dumps([
            {"kind": "warning", "norm": "WARNING: boot-time wobble",
             "site": "res://main.gd:7"},
            {"kind": "warning", "norm": "WARNING: long gone", "site": ""},
        ]), encoding="utf-8")
        found = self._scan(
            root, import_text="", boot_text=self.BOOT_WARN,
            baseline=str(baseline))
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["new"], 0)
        self.assertEqual(found.fields["fixed"], 0)
        self.assertTrue(
            any("predate per-area scoping" in line for line in found.lines),
            found.lines,
        )

    def test_area_with_no_baseline_rows_counts_new_and_says_so(self):
        plain = self._project("plain", main=False)
        baseline, _ = self._save(plain, import_text=self.IMPORT_WARN)
        root = self._project("withmain")
        found = self._scan(
            root, import_text=self.IMPORT_WARN, boot_text=self.BOOT_WARN,
            baseline=str(baseline))
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["new"], 1)
        self.assertTrue(
            any("area 'boot' has no rows in the baseline" in line
                for line in found.lines),
            found.lines,
        )

    def test_leaks_never_enter_a_baseline_nor_fail_a_diff(self):
        root = self._project()
        _, rows = self._save(
            root, import_text="",
            boot_text=self.BOOT_WARN + self.BOOT_LEAK)
        self.assertFalse(any(r["kind"] == "leak" for r in rows), rows)
        baseline = root / "baseline.json"
        found = self._scan(
            root, import_text="",
            boot_text=self.BOOT_WARN + self.BOOT_LEAK,
            baseline=str(baseline))
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["new"], 0)

    def test_old_baseline_leak_rows_are_named_not_diffed(self):
        root = self._project()
        baseline = root / "baseline.json"
        baseline.write_text(json.dumps([
            {"area": "boot", "kind": "leak",
             "norm": "Leaked instance: Node:N", "site": ""},
            {"area": "boot", "kind": "warning",
             "norm": "WARNING: boot-time wobble", "site": "res://main.gd:7"},
        ]), encoding="utf-8")
        found = self._scan(
            root, import_text="", boot_text=self.BOOT_WARN,
            baseline=str(baseline))
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["fixed"], 0)
        self.assertTrue(
            any("never diffed" in line for line in found.lines), found.lines)
