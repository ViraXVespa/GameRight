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


class WarnscanRepeatAndSaveTests(WarnscanSelectionCase):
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


if __name__ == "__main__":
    unittest.main()
