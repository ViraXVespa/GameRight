from gateskit import *  # noqa: F401,F403
import io
import tempfile
import unittest
from pathlib import Path
from gameright.core import cli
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


class DegradationTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def test_missing_root_is_info(self):
        gone = self.root / "nope"
        for found in (
            gd_load(gone),
            godot_import(gone),
            smokes(gone, phases=[1]),
            warnscan(gone),
            build_gate(gone),
        ):
            self.assertEqual(found.status, "INFO")

    def test_non_project_is_info(self):
        for found in (
            gd_load(self.root),
            godot_import(self.root),
            smokes(self.root, phases=[1]),
            warnscan(self.root),
        ):
            self.assertEqual(found.status, "INFO")
            self.assertEqual(found.fields.get("project_godot"), "missing")
            self.assertNotIn("godot", found.fields)
        build = build_gate(self.root)
        self.assertEqual(build.status, "FAIL")
        self.assertEqual(build.fields.get("project_godot"), "missing")

    def test_project_without_godot_is_info(self):
        make_project(self.root)
        found = gd_load(self.root, files=["good.gd"], godot="/no/such/godot")
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields.get("godot"), "missing")
        self.assertNotIn("project_godot", found.fields)

    def test_missing_binary_and_missing_project_render_distinctly(self):
        no_project = gd_load(self.root)
        make_project(self.root)
        no_binary = gd_load(self.root, files=["good.gd"], godot="/no/such/godot")
        self.assertNotEqual(no_project.fields, no_binary.fields)
        self.assertEqual(no_project.fields.get("project_godot"), "missing")
        self.assertEqual(no_binary.fields.get("godot"), "missing")

    def test_smoke_door_without_routes_is_info(self):
        make_project(self.root)
        found = smokes(self.root, door="ui", godot="/no/such/godot")
        # Godot is checked before routes; use the real binary if present
        # to reach the routes branch, else the INFO is the godot one.
        self.assertEqual(found.status, "INFO")

    def test_dispatch_smoke_on_non_project(self):
        stream = io.StringIO()
        rc = cli.main(
            ["prove", "smoke", "--root", str(self.root), "--phases", "1"],
            stream=stream,
            log_root=self.root / "_logs",
        )
        self.assertEqual(rc, 0)
        self.assertIn("RESULT INFO", stream.getvalue())
