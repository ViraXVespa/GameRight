"""The bench machinery's live specimen (issue #1360): a
fixture Godot project declares its subjects through the
form, and the machinery runs them. The fixture is a
specimen subject; its numbers certify nothing beyond the
machinery carrying them."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import benchlivekit
from gameright.godot.bench import frame, load
from gameright.godot.gates.runner import godot_bin


@unittest.skipUnless(godot_bin() is not None, "no Godot binary stands on this machine")
class LiveSpecimenTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.rows_path = self.root / "rows.jsonl"
        self.decl = benchlivekit.stand_fixture(self.root)

    def test_the_frame_form_runs_a_declared_subject(self):
        # The specimen proves the carriage: the declared subject
        # runs, its rows are read back, reduced and reported, and
        # the bar judges the subject's own fps_pct — the verdict
        # asserted is the bar's faithfulness to the row, whichever
        # way it falls on this host's software rendering.
        from gameright.godot.bench import rows as rows_mod

        lines, status, fields = frame.desktop_leg(self.root, self.decl, "fixture",
                                                  display=True)
        self.assertTrue(self.rows_path.exists())
        bench = rows_mod.bench_row(rows_mod.read_rows(self.rows_path))
        self.assertIsNotNone(bench)
        self.assertEqual(fields["fps_pct"], bench["fps_pct"])
        self.assertEqual(status, "PASS" if bench["fps_pct"] >= 99.0 else "FAIL")
        self.assertTrue(any(ln.startswith("present:") for ln in lines), lines)
        self.assertTrue(any(ln.startswith("HB ok=1") for ln in lines), lines)
        self.assertTrue(any(ln.startswith("slow shape:") for ln in lines), lines)

    def test_the_load_form_reads_a_declared_leg(self):
        lines, status, fields = load.run_leg(self.root, self.decl, "smoke-load")
        self.assertEqual(status, "PASS", lines)
        self.assertEqual(fields["total_ms"], 180.0)
        self.assertTrue(any("slowest mark world" in ln for ln in lines), lines)


def _browser_stands() -> bool:
    from gameright.godot.bench import weblib

    if weblib.playwright_missing():
        return False
    import os

    cached = Path.home() / ".cache" / "ms-playwright"
    chromes = sorted(cached.glob("chromium-*/chrome-linux*/chrome")) if cached.exists() else []
    if chromes:
        os.environ.setdefault("CHROME_BIN", str(chromes[-1]))
    return weblib.find_browser() is not None


def _site_fingerprint(site: Path) -> list:
    """(path, size, mtime) rows for the site's files: an export
    wipes and recreates the folder, so a re-export fired inside
    a test moves the rows (issue #2647)."""
    return sorted((str(p.relative_to(site)), p.stat().st_size, p.stat().st_mtime_ns)
                  for p in site.rglob("*") if p.is_file())


@unittest.skipUnless(godot_bin() is not None and _browser_stands(),
                     "the web forms need Godot, playwright and a browser on this machine")
class WebSpecimenTests(unittest.TestCase):
    """The web forms over one standing site (issue #2647): the
    class exports its fixture once — the advisory form's
    contract names a standing site its precondition, and a
    second export re-buys the first's product whole."""

    @classmethod
    def setUpClass(cls):
        from gameright.godot.bench import frameweb

        case = LiveSpecimenTests("test_the_load_form_reads_a_declared_leg")
        case.setUp()
        cls.addClassCleanup(case._tmp.cleanup)
        cls._case = case
        made, problems = frameweb.export_site(case.root, case.decl, "fixture")
        if made is None:
            raise AssertionError("the fixture's web export produced no site: %s" % (problems,))
        cls.site = made

    def setUp(self):
        self.root = self._case.root
        self.decl = self._case.decl

    def test_the_frame_web_leg_takes_rows_through_the_sink(self):
        from gameright.godot.bench import frameweb

        before = _site_fingerprint(self.site)
        lines, status, fields = frameweb.web_leg(self.root, self.decl, "fixture",
                                                 site_arg="_out/web-bench-fixture")
        self.assertIn("fps_pct", fields, lines)
        self.assertEqual(status, "PASS" if fields["fps_pct"] >= 99.0 else "FAIL")
        self.assertEqual(_site_fingerprint(self.site), before)

    def test_the_advisory_web_form_writes_its_report(self):
        from gameright.godot.bench import frameweb, web

        before = _site_fingerprint(self.site)
        site = self.root / "_out" / "web-bench-fixture"
        if not (site / "index.html").exists():
            made, problems = frameweb.export_site(self.root, self.decl, "fixture")
            self.assertIsNotNone(made, problems)
        lines, status, fields = web.run(self.root, self.decl, ["title"],
                                        site_arg="_out/web-bench-fixture")
        self.assertEqual(status, "INFO", lines)
        self.assertEqual(fields["flows"], 1)
        self.assertTrue(Path(fields["report"]).exists())
        self.assertEqual(_site_fingerprint(self.site), before)


if __name__ == "__main__":
    unittest.main()
