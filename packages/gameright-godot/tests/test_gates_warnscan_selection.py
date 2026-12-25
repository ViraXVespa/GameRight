from gateskit import *  # noqa: F401,F403
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from gameright.core import cli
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


from gateskit import WarnscanSelectionCase  # noqa: E402


class WarnscanRunSelectionTests(WarnscanSelectionCase):
    def test_list_areas_names_both_and_runs_nothing(self):
        root = self._project()
        found = self._no_run_scan(root, list_areas=True)
        self.assertEqual(found.status, "INFO", found.lines)
        self.assertTrue(any(line.startswith("import —") for line in found.lines))
        self.assertTrue(any(line.startswith("boot —") for line in found.lines))
        self.assertFalse(any("will not run" in line for line in found.lines))

    def test_list_areas_names_boot_unavailable_without_a_main_scene(self):
        root = self._project(main=False)
        found = self._no_run_scan(root, list_areas=True)
        self.assertEqual(found.status, "INFO", found.lines)
        self.assertTrue(
            any("boot will not run on this tree" in line for line in found.lines),
            found.lines,
        )

    def test_list_areas_via_the_cli(self):
        root = self._project()
        stream = io.StringIO()
        rc = cli.main(
            ["prove", "warnscan", "--list", "--root", str(root)],
            stream=stream,
            log_root=Path(self._tmp.name) / "_logs",
        )
        self.assertEqual(rc, 0, stream.getvalue())
        self.assertIn("RESULT INFO", stream.getvalue())
        self.assertIn("import —", stream.getvalue())

    # --areas -----------------------------------------------------

    def test_unknown_area_refuses_before_any_run(self):
        root = self._project()
        found = self._no_run_scan(root, areas="p3")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["error"], "unknown-area")
        self.assertTrue(any("p3" in line and "--list" in line
                            for line in found.lines), found.lines)

    def test_empty_areas_spec_refuses_before_any_run(self):
        root = self._project()
        found = self._no_run_scan(root, areas="")
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["error"], "unknown-area")

    def test_areas_boot_only_never_runs_import(self):
        root = self._project()
        found, calls = self._scan(
            root, [self._run(self.BOOT_WARN)], areas="boot")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(len(calls), 1)
        self.assertNotIn("--import", calls[0])
        self.assertEqual(found.fields["areas"], "boot")
        self.assertEqual(found.fields["findings"], 1)
        self.assertTrue(
            any(line.startswith("areas: boot") for line in found.lines),
            found.lines,
        )

    def test_areas_import_only_never_runs_boot(self):
        root = self._project()
        found, calls = self._scan(
            root, [self._run(self.IMPORT_WARN)], areas="import")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(len(calls), 1)
        self.assertIn("--import", calls[0])
        self.assertEqual(found.fields["findings"], 1)

    def test_boot_selected_without_a_main_scene_is_named_not_silent(self):
        root = self._project(main=False)
        found, calls = self._scan(root, [], areas="boot")
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(calls, [])
        self.assertTrue(
            any("area boot did not run" in line for line in found.lines),
            found.lines,
        )

    def test_scoped_diff_leaves_the_unrun_areas_rows_unjudged(self):
        root = self._project()
        baseline = root / "baseline.json"
        baseline.write_text(json.dumps([
            {"area": "import", "kind": "warning",
             "norm": "WARNING: unused local 'x' in function",
             "site": "res://scripts/a.gd:12"},
            {"area": "boot", "kind": "warning",
             "norm": "WARNING: boot-time wobble", "site": "res://main.gd:7"},
        ]), encoding="utf-8")
        found, _ = self._scan(
            root, [self._run(self.IMPORT_WARN)],
            areas="import", baseline=str(baseline))
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["fixed"], 0)
        self.assertTrue(
            any("not judged" in line and "boot" in line for line in found.lines),
            found.lines,
        )

    # --repeat ----------------------------------------------------
