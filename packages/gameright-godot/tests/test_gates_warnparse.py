from gateskit import *  # noqa: F401,F403
import unittest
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


class WarnParseTests(unittest.TestCase):
    LOG = "\n".join(
        [
            "Godot Engine v4.7.2.stable.official",
            "WARNING: unused local 'x' in function",
            "   at: GDScript::reload (res://scripts/a.gd:12)",
            "WARNING: unused local 'x' in function",
            "   at: GDScript::reload (res://scripts/a.gd:12)",
            "SCRIPT ERROR: Invalid access to property 'y'",
            "   at: f (res://scripts/b.gd:3)",
            "Leaked instance: Node:1234",
            "WARNING: Could not set V-Sync mode",
            "P5: extract_ok=true",
        ]
    )

    def test_kinds_and_dedupe(self):
        findings = parse_warn_log(self.LOG)
        kinds = {f.kind for f in findings}
        self.assertIn("warning", kinds)
        self.assertIn("script-error", kinds)
        self.assertIn("leak", kinds)
        self.assertIn("env-artifact", kinds)
        dupes = [f for f in findings if f.kind == "warning" and "unused" in f.msg]
        self.assertEqual(len(dupes), 1)
        self.assertEqual(dupes[0].count, 2)
        self.assertEqual(dupes[0].site, "res://scripts/a.gd:12")

    def test_benign_lines_are_not_findings(self):
        findings = parse_warn_log(self.LOG)
        self.assertFalse(any("extract_ok" in f.msg for f in findings))
        self.assertFalse(any("Godot Engine" in f.msg for f in findings))

    def test_baseline_rows_drop_env_artifacts(self):
        rows = _baseline_rows(parse_warn_log(self.LOG))
        self.assertFalse(any(r["kind"] == "env-artifact" for r in rows))
        self.assertTrue(any(r["kind"] == "warning" for r in rows))

    def test_baseline_rows_carry_the_area_and_drop_leaks(self):
        rows = _baseline_rows(parse_warn_log(self.LOG), "import")
        self.assertTrue(rows)
        self.assertTrue(all(r["area"] == "import" for r in rows))
        self.assertFalse(any(r["kind"] == "leak" for r in rows))
        self.assertFalse(any(r["kind"] == "env-artifact" for r in rows))
        self.assertTrue(any(r["kind"] == "warning" for r in rows))
