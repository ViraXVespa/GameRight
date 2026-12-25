"""Prove runtime-gate tests: pure logic, degradation, dispatch, and —
when a Godot binary is available — real headless runs on fixture
projects (the demo's own gate selftests use the same pattern)."""
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-prove" / "src"))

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

GODOT = godot_bin()
REPO_ROOT = Path(__file__).resolve().parents[1]


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def make_project(root: Path, *, main: bool = False) -> Path:
    body = 'config_version=5\n[application]\nconfig/name="t"\n'
    if main:
        body += 'run/main_scene="res://main.tscn"\n'
    body += '[autoload]\nAuto="*res://auto.gd"\n'
    write(root, "project.godot", body)
    write(root, "auto.gd", "extends Node\nvar val := 1\n")
    write(root, "good.gd", "extends Node\nfunc f() -> int:\n\treturn Auto.val\n")
    return root


MAIN_GD = """extends Node

func _ready() -> void:
\tvar args := OS.get_cmdline_user_args()
\tif "--wdb-phase1-smoke" in args:
\t\tprint("P1: boot_ok=true")
\t\tget_tree().quit(0)
\telif "--wdb-phase2-smoke" in args:
\t\tprinterr("P2: boot_ok=false")
\t\tget_tree().quit(0)
"""

CUSTOM_MAIN_GD = """extends Node

func _ready() -> void:
\tvar args := OS.get_cmdline_user_args()
\tif "--acme-phase1-check" in args:
\t\tprint("P1: boot_ok=true")
\t\tget_tree().quit(0)
\telif "--wdb-phase1-smoke" in args:
\t\tprinterr("P1: boot_ok=false")
\t\tget_tree().quit(0)
"""

MAIN_TSCN = """[gd_scene load_steps=2 format=3]

[ext_resource type="Script" path="res://main.gd" id="1"]

[node name="Main" type="Node"]
script = ExtResource("1")
"""


class GodotBinTests(unittest.TestCase):
    def test_explicit_missing_is_none(self):
        self.assertIsNone(godot_bin("/no/such/godot"))

    def test_explicit_file_wins(self):
        with tempfile.TemporaryDirectory() as td:
            exe = write(Path(td), "godot", "")
            self.assertEqual(godot_bin(str(exe)), exe)

    def test_env_var(self):
        with tempfile.TemporaryDirectory() as td:
            exe = write(Path(td), "godot", "")
            # The consolidated finder is gameright-core's deps
            # resolver (step 5): its env step applies the deps
            # check's bar — the candidate must exist *and be
            # executable* — where this module's retired copy asked
            # only is-file. The fixture binary is made executable to
            # meet the shared bar.
            exe.chmod(0o755)
            with mock.patch.dict(os.environ, {"GODOT_BIN": str(exe)}):
                self.assertEqual(godot_bin(), exe)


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


class SmokeLogicTests(unittest.TestCase):
    # The demo bot_smokes selftest's own red/green line sets.
    RED = [
        "SCRIPT ERROR: x",
        "P5: extract_ok=false",
        "P5: campfire hp 1->2 ok=false",
        "P3: genF2 ok=false gate=true",
        "P6: bleed_chip closed=true leak=false fresh_ok=false",
    ]
    GREEN = [
        "P5: extract_ok=true",
        "P5: prompt_no_a=false",
        "SHOT: ok=false err=host_gone",
        "P6: leak=false",
    ]

    def test_fatal_classification(self):
        self.assertTrue(all(_smoke_fatal(line) for line in self.RED))
        self.assertFalse(any(_smoke_fatal(line) for line in self.GREEN))

    def test_fatal_lines_carry_at(self):
        text = "SCRIPT ERROR: boom\n   at: f (res://a.gd:3)\nP5: x_ok=false"
        self.assertEqual(
            smoke_fatal_lines(text),
            ["  SCRIPT ERROR: boom", "    at: f (res://a.gd:3)", "  P5: x_ok=false"],
        )

    def test_phases_for_job_wins_over_door(self):
        routes = {"smokes": {"default": "1", "ui": "7", "ui.pause": "5,6"}}
        self.assertEqual(smoke_phases_for(routes, job="ui.pause"), [5, 6])
        self.assertEqual(smoke_phases_for(routes, door="ui"), [7])
        self.assertEqual(smoke_phases_for(routes), [1])
        self.assertEqual(smoke_phases_for({}, door="ui"), [1])

    def test_flag_pattern_default_and_declared(self):
        # Undeclared is the original WDB spelling; a declared
        # pattern is the tree's own. A non-string declaration is
        # not a pattern (smokes() refuses it before running).
        default = "--wdb-phase{phase}-smoke"
        self.assertEqual(smoke_flag_pattern({}), default)
        self.assertEqual(smoke_flag_pattern({"smokes": {"default": "1"}}), default)
        self.assertEqual(smoke_flag_pattern({"smoke_flag": {"a": "b"}}), default)
        self.assertEqual(
            smoke_flag_pattern({"smoke_flag": "--acme-phase{phase}-check"}),
            "--acme-phase{phase}-check",
        )

    def test_smoke_argv_carries_the_flag_in_both_modes(self):
        exe, root = Path("/godot"), Path("/proj")
        for mode in ("headless", "display"):
            with mock.patch.dict(os.environ, {"DISPLAY": ":0"}):
                argv, _ = _smoke_argv(exe, root, 3, mode, "--wdb-phase3-smoke")
                self.assertEqual(argv[-1], "--wdb-phase3-smoke")
                argv, _ = _smoke_argv(exe, root, 3, mode, "--acme-phase3-check")
                self.assertEqual(argv[-1], "--acme-phase3-check")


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


@unittest.skipUnless(GODOT, "no Godot binary on this machine")
class RelativeRootTests(unittest.TestCase):
    """The gates run Godot with cwd=root AND --path str(root): a
    relative root was applied twice (proj1/proj1), so import, gd-load
    and build FAILed a healthy project while warnscan vacuously
    PASSed the dead run. A relative root must behave identically to
    the same root given absolutely."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.parent = Path(self._tmp.name)
        self.project = make_project(self.parent / "proj1", main=True)
        write(self.project, "main.gd", MAIN_GD)
        write(self.project, "main.tscn", MAIN_TSCN)
        self._cwd = os.getcwd()
        os.chdir(self.parent)
        self.addCleanup(os.chdir, self._cwd)
        self.rel = Path("proj1")

    def test_import_relative_root_passes_like_absolute(self):
        found = godot_import(self.rel, timeout=120)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["clean"], "true")

    def test_gd_load_relative_root_passes(self):
        found = gd_load(self.rel, all_files=True, timeout=120)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["failed"], 0)

    def test_build_relative_root_passes(self):
        # The audit's fixture shape — scripts under scripts/, no
        # autoload — so every build step can pass on the merits (the
        # make_project fixture's root-level scripts are script-cap
        # strays by layout, whatever the root's spelling).
        bare = self.parent / "proj2"
        write(bare, "project.godot",
              'config_version=5\n[application]\nconfig/name="t"\n')
        write(bare, "scripts/main.gd",
              "extends Node\n\nfunc _ready() -> void:\n\tpass\n")
        write(bare, "scripts/player.gd",
              "extends Node2D\n\nvar speed: float = 3.0\n")
        found = build_gate(Path("proj2"), timeout=120)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["failed"], 0)

    def test_warnscan_relative_root_passes(self):
        found = warnscan(self.rel, timeout=120)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertFalse(any("run failure" in line for line in found.lines))

    def test_smoke_relative_root_passes(self):
        found = smokes(self.rel, phases=[1], timeout=120)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_smoke_invocation_carries_the_resolved_root(self):
        # The constructed-invocation half of the smoke fix: the phase
        # run's cwd and its --path argument are the resolved root,
        # never the relative spelling doubled against itself.
        captured = {}

        def fake_run(argv, **kwargs):
            captured["argv"] = argv
            captured["kwargs"] = kwargs
            return mock.Mock(returncode=0, stdout="", stderr="")

        with mock.patch.object(gates_mod.subprocess, "run", fake_run):
            found = smokes(self.rel, phases=[1], timeout=120)
        self.assertEqual(found.status, "PASS", found.lines)
        resolved = str(self.project.resolve())
        argv = captured["argv"]
        self.assertEqual(argv[argv.index("--path") + 1], resolved)
        self.assertEqual(str(captured["kwargs"]["cwd"]), resolved)

    def test_cli_import_relative_root_passes(self):
        stream = io.StringIO()
        rc = cli.main(
            ["prove", "import", "--root", "proj1"],
            stream=stream,
            log_root=self.parent / "_logs",
        )
        self.assertEqual(rc, 0, stream.getvalue())
        self.assertIn("RESULT PASS", stream.getvalue())


class WarnscanDeadRunTests(unittest.TestCase):
    """A warnscan run that dies produced no output worth scanning:
    the scan must FAIL plainly instead of reporting the silence as a
    clean project (the vacuous PASS a dead import run used to get)."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = make_project(Path(self._tmp.name))
        self.fake_exe = str(Path(__file__).resolve())

    def _scan(self, **kw):
        dead = GodotRun(1, False, 3, "", "")
        with mock.patch.object(gates_mod.runner, "_run_godot", return_value=dead):
            return warnscan(self.root, godot=self.fake_exe, timeout=10, **kw)

    def test_dead_import_run_fails_without_baseline(self):
        found = self._scan()
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any("run failure: import EXIT=1" in line for line in found.lines),
            found.lines,
        )

    def test_dead_import_run_fails_even_with_a_matching_baseline(self):
        baseline = self.root / "baseline.json"
        baseline.write_text("[]", encoding="utf-8")
        found = self._scan(baseline=str(baseline))
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["new"], 0)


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


class WarnscanRunSelectionTests(unittest.TestCase):
    """The run-selection surface (issue #549, the demo's --areas /
    --list / --repeat / --out-md in this scan's own terms): the
    scan's areas are its runs (import, boot) — selectable, listable,
    repeatable — and the document output writes the findings as
    Markdown. The scoped-baseline edge is pinned too: a partial
    scan refreshes the areas it ran and keeps an existing
    baseline's rows for the areas it did not. Runs are faked at
    the _run_godot seam, like the scoped-baseline tests."""

    IMPORT_WARN = (
        "WARNING: unused local 'x' in function\n"
        "   at: GDScript::reload (res://scripts/a.gd:12)\n"
    )
    IMPORT_WARN_2 = (
        "WARNING: a different import warning\n"
        "   at: GDScript::reload (res://scripts/b.gd:3)\n"
    )
    BOOT_WARN = "WARNING: boot-time wobble\n   at: f (res://main.gd:7)\n"
    BOOT_ERROR = "ERROR: boot-time boom\n   at: f (res://main.gd:7)\n"

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.fake_exe = str(Path(__file__).resolve())

    def _project(self, name="proj", *, main=True):
        return make_project(Path(self._tmp.name) / name, main=main)

    @staticmethod
    def _run(text, exit_code=0):
        return GodotRun(exit_code, False, 1, text, "")

    def _scan(self, root, queue, **kw):
        results = list(queue)
        calls = []

        def fake_run(exe, root_, argv, timeout):
            calls.append(argv)
            return results.pop(0)

        with mock.patch.object(gates_mod.runner, "_run_godot", side_effect=fake_run):
            found = warnscan(root, godot=self.fake_exe, timeout=10, **kw)
        return found, calls

    def _no_run_scan(self, root, **kw):
        with mock.patch.object(
            gates_mod.runner, "_run_godot", side_effect=AssertionError("ran Godot")
        ):
            return warnscan(root, godot=self.fake_exe, timeout=10, **kw)

    # --list ------------------------------------------------------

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

    def test_repeat_zero_refuses_before_any_run(self):
        root = self._project()
        found = self._no_run_scan(root, repeat=0)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["error"], "bad-repeat")

    def test_repeat_merges_and_tags_intermittent_findings(self):
        root = self._project()
        queue = [
            self._run(""), self._run(self.BOOT_WARN),
            self._run(""), self._run(""),
            self._run(""), self._run(self.BOOT_WARN),
        ]
        found, calls = self._scan(root, queue, repeat=3)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(len(calls), 6)
        self.assertEqual(found.fields["repeat"], 3)
        self.assertEqual(found.fields["findings"], 1)
        self.assertTrue(
            any("intermittent: in 2 of 3 sweeps" in line for line in found.lines),
            found.lines,
        )
        self.assertTrue(
            any("0 finding(s) in every sweep, 1 intermittent" in line
                for line in found.lines),
            found.lines,
        )

    def test_repeat_hard_finding_in_one_sweep_fails(self):
        root = self._project()
        queue = [
            self._run(""), self._run(""),
            self._run(""), self._run(self.BOOT_ERROR),
        ]
        found, _ = self._scan(root, queue, repeat=2)
        self.assertEqual(found.status, "FAIL", found.lines)

    def test_repeat_fixed_only_when_absent_from_every_sweep(self):
        root = self._project()
        baseline = root / "baseline.json"
        saved, _ = self._scan(
            root, [self._run(""), self._run(self.BOOT_WARN)],
            save_baseline=str(baseline))
        self.assertEqual(saved.status, "PASS", saved.lines)
        still_there, _ = self._scan(
            root,
            [self._run(""), self._run(self.BOOT_WARN),
             self._run(""), self._run(""),
             self._run(""), self._run("")],
            repeat=3, baseline=str(baseline))
        self.assertEqual(still_there.status, "PASS", still_there.lines)
        self.assertEqual(still_there.fields["fixed"], 0)
        self.assertEqual(still_there.fields["new"], 0)
        gone, _ = self._scan(
            root,
            [self._run(""), self._run(""),
             self._run(""), self._run("")],
            repeat=2, baseline=str(baseline))
        self.assertEqual(gone.status, "PASS", gone.lines)
        self.assertEqual(gone.fields["fixed"], 1)

    def test_repeat_save_unions_and_names_intermittent_rows(self):
        root = self._project()
        baseline = root / "baseline.json"
        found, _ = self._scan(
            root,
            [self._run(""), self._run(self.BOOT_WARN),
             self._run(""), self._run("")],
            repeat=2, save_baseline=str(baseline))
        self.assertEqual(found.status, "PASS", found.lines)
        rows = json.loads(baseline.read_text(encoding="utf-8"))
        self.assertTrue(any(r["area"] == "boot" for r in rows), rows)
        self.assertTrue(
            any("intermittent" in line and "stand in the baseline" in line
                for line in found.lines),
            found.lines,
        )

    # scoped --save-baseline --------------------------------------

    def test_scoped_save_keeps_the_uncovered_areas_rows(self):
        root = self._project()
        baseline = root / "baseline.json"
        saved, _ = self._scan(
            root, [self._run(self.IMPORT_WARN), self._run(self.BOOT_WARN)],
            save_baseline=str(baseline))
        self.assertEqual(saved.status, "PASS", saved.lines)
        found, _ = self._scan(
            root, [self._run(self.IMPORT_WARN_2)],
            areas="import", save_baseline=str(baseline))
        self.assertEqual(found.status, "PASS", found.lines)
        rows = json.loads(baseline.read_text(encoding="utf-8"))
        boot_rows = [r for r in rows if r["area"] == "boot"]
        import_rows = [r for r in rows if r["area"] == "import"]
        self.assertEqual(len(boot_rows), 1, rows)
        self.assertIn("boot-time wobble", boot_rows[0]["norm"])
        self.assertEqual(len(import_rows), 1, rows)
        self.assertIn("a different import warning", import_rows[0]["norm"])
        self.assertTrue(
            any("scoped save" in line and "kept from the existing baseline" in line
                for line in found.lines),
            found.lines,
        )

    def test_scoped_save_to_a_fresh_path_names_the_missing_areas(self):
        root = self._project()
        baseline = root / "baseline.json"
        found, _ = self._scan(
            root, [self._run(self.IMPORT_WARN)],
            areas="import", save_baseline=str(baseline))
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue(
            any("scoped save" in line and "count as new" in line
                for line in found.lines),
            found.lines,
        )

    def test_scoped_save_over_an_unreadable_baseline_refuses(self):
        root = self._project()
        baseline = root / "baseline.json"
        baseline.write_text("not json {", encoding="utf-8")
        found, _ = self._scan(
            root, [self._run(self.IMPORT_WARN)],
            areas="import", save_baseline=str(baseline))
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any("Nothing was written" in line for line in found.lines),
            found.lines,
        )
        self.assertEqual(
            baseline.read_text(encoding="utf-8"), "not json {")

    # --out-md ----------------------------------------------------

    def test_out_md_writes_the_findings_document(self):
        root = self._project()
        doc = root / "findings.md"
        found, _ = self._scan(
            root, [self._run(""), self._run(self.BOOT_WARN)],
            out_md=str(doc))
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["document"], str(doc))
        text = doc.read_text(encoding="utf-8")
        self.assertIn("# warnscan findings", text)
        self.assertIn("verdict: PASS", text)
        self.assertIn("boot-time wobble", text)

    def test_out_md_through_a_file_fails_plainly(self):
        root = self._project()
        blocker = root / "blocker"
        blocker.write_text("a file, not a folder", encoding="utf-8")
        found, _ = self._scan(
            root, [self._run(""), self._run("")],
            out_md=str(blocker / "findings.md"))
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any("findings document could not be written" in line
                for line in found.lines),
            found.lines,
        )
        self.assertFalse(any("Traceback" in line for line in found.lines))


class NegativeTimeoutTests(unittest.TestCase):
    """Round-14 audit F1 sweep: a negative --timeout was accepted
    and expired instantly, so a gate reported a timeout that never
    happened. Every gate refuses it plainly, before Godot is even
    looked for; a sane timeout is the control (it reaches the
    ordinary missing-project degradation instead)."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def test_every_gate_refuses_a_negative_timeout(self):
        for gate in (gd_load, godot_import, warnscan, smokes, build_gate):
            found = gate(self.root, timeout=-1)
            self.assertEqual(found.status, "FAIL", (gate.__name__, found.lines))
            self.assertEqual(found.fields["error"], "negative-timeout")
            self.assertIn("--timeout must be 0 or more", found.lines[0])

    def test_sane_timeout_is_not_the_refusal(self):
        found = gd_load(self.root, timeout=10)
        self.assertNotEqual(found.fields.get("error"), "negative-timeout")


if __name__ == "__main__":
    unittest.main()
