"""Tests for the bench machinery's offline forms (issue
#1360): the environment contract, the declaration form, the
row reduction, the report assembly, the baseline comparison,
the health form, the desktop derivations, the load parse, the
bars checks, and the hitch sink. The live specimen (a fixture
subject run through the frame form) stands in
test_bench_live.py."""
from __future__ import annotations

import json
import sys
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.godot.bench import bars, declare, desktop, env, hitch, load, report, rows, web


def bench_row(gen=2, **over):
    row = {"ev": "bench", "bench_gen": gen, "vsync": 1, "max_fps": 0, "refresh_hz": 60,
           "paced": True, "renderer": "gl_compatibility", "win_w": 1152, "win_h": 648,
           "screen_w": 1920, "screen_h": 1080, "dt_p50_ms": 16.7, "dt_p95_ms": 17.9,
           "fps_pct": 100.0}
    row.update(over)
    return row


class EnvTests(unittest.TestCase):
    def test_unknown_fields_print_unknown_never_a_guess(self):
        line = env.env_line()
        self.assertTrue(line.startswith("env: "))
        self.assertIn('machine="', line)
        self.assertIn('browser="n/a"', line)

    def test_the_declared_machine_wins(self):
        self.assertEqual(env.machine("bench-box"), "bench-box")
        self.assertIn('machine="bench-box"', env.env_line("bench-box"))


class DeclareTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def test_a_missing_declaration_refuses_plainly(self):
        with self.assertRaises(declare.DeclRefusal) as caught:
            declare.load_decl(self.root)
        self.assertIn("no bench declaration", str(caught.exception))

    def test_subjects_read_and_unknown_ones_refuse(self):
        (self.root / "tools" / "data").mkdir(parents=True)
        (self.root / "tools" / "data" / "bench.json").write_text(json.dumps(
            {"subjects": {"hub": {"flag": "--acme-hub-bench"}}}), encoding="utf-8")
        decl, _ = declare.load_decl(self.root)
        self.assertEqual(declare.subject(decl, "hub")["flag"], "--acme-hub-bench")
        with self.assertRaises(declare.DeclRefusal):
            declare.subject(decl, "dungeon")


class RowsTests(unittest.TestCase):
    def test_only_the_latest_generation_reduces(self):
        data = [bench_row(gen=1, fps_pct=12.0), bench_row(gen=2),
                {"ev": "hitch", "bench_gen": 1, "dt_ms": 400.0},
                {"ev": "hitch", "bench_gen": 2, "dt_ms": 17.0, "frame": 3, "t": 0.05,
                 "script_ms": 4.0}]
        reduced = rows.reduce_rows(data)
        self.assertEqual(reduced["gen"], 2)
        self.assertEqual(reduced["fps_pct"], 100.0)
        self.assertEqual(reduced["hitches"], 1)
        self.assertEqual(reduced["shapes"]["edge"], 1)

    def test_shapes_against_the_refresh_interval(self):
        shaped = rows.classify(
            [{"dt_ms": 16.9}, {"dt_ms": 40.0}, {"dt_ms": 150.0},
             {"dt_ms": 300.0, "paused": True}, {"dt_ms": 5.0}], 60.0)
        self.assertEqual(shaped["counts"], {"edge": 1, "stutter": 1, "spike": 1})

    def test_clusters_need_four_in_a_row(self):
        shaped = [("stutter", {"dt_ms": 40.0, "frame": i, "t": i * 0.05}) for i in range(5)]
        found = rows.clusters(shaped)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["n"], 5)
        self.assertEqual(rows.clusters(shaped[:3]), [])

    def test_the_present_line_names_a_missing_key(self):
        row = bench_row()
        del row["refresh_hz"]
        self.assertIn("(missing: refresh_hz)", rows.present_line(row))

    def test_the_fps_bar(self):
        self.assertIsNone(rows.fps_fail(100.0))
        self.assertIsNotNone(rows.fps_fail(98.0))
        self.assertIsNotNone(rows.fps_fail(0))
        self.assertIsNotNone(rows.fps_fail(None))

    def test_the_report_form_assembles(self):
        reduced = rows.reduce_rows([bench_row(), {"ev": "hb", "line": "ok=1 frames=10"}])
        lines = report.report_lines("frame bench: hub", Path("hitch.jsonl"), reduced)
        self.assertEqual(lines[0], "== frame bench: hub ==")
        self.assertIn("present:", lines[2])
        self.assertTrue(any(ln.startswith("HB ok=1") for ln in lines))
        self.assertTrue(any(ln.startswith("slow shape:") for ln in lines))


class WebFormTests(unittest.TestCase):
    def test_worse_needs_both_the_percent_and_the_floor(self):
        base = {"f": {"load_ms": 1000, "avg_fps": 60.0}}
        self.assertEqual(web.worse_lines(base, {"f": {"load_ms": 1300, "avg_fps": 60.0}}), [])
        worse = web.worse_lines(base, {"f": {"load_ms": 4000, "avg_fps": 30.0}})
        self.assertEqual(len(worse), 2)

    def test_health_reads_the_declared_thresholds(self):
        spec = {"playtest": True, "play_expect": {"end_cond": "interrupted playtest"},
                "play_limits": {"kills": {"min": 1}, "stuck_t": {"max": 5.0}}}
        good = {"play": {"end_cond": "interrupted playtest", "kills": 3, "stuck_t": 1.0,
                         "time_scale": 1.0},
                "phases": {"x": {"max_ms": 100}}, "errors": []}
        self.assertEqual(web.health(good, spec), [])
        bad = {"play": {"end_cond": "interrupted playtest", "kills": 0, "stuck_t": 9.0,
                        "time_scale": 1.0},
               "phases": {}, "errors": ["boom"]}
        grounds = web.health(bad, spec)
        self.assertTrue(any("kills" in g for g in grounds))
        self.assertTrue(any("stuck_t" in g for g in grounds))
        self.assertTrue(any("console" in g for g in grounds))
        self.assertEqual(web.health({"play": None, "errors": []}, spec), ["no play result"])

    def test_flow_asserts_breach_on_the_totals(self):
        rep = {"name": "f", "phases": {}, "load_ms": 9000, "init_ms": 1,
               "heap_mb": 10, "errors": []}
        self.assertTrue(web.flow_asserts(rep, {"assert": {"load_ms": 5000}}))
        self.assertEqual(web.flow_asserts(rep, {"assert": {"load_ms": 99999}}), [])

    def test_median_report_takes_the_median_run(self):
        reps = [{"load_ms": 100}, {"load_ms": 300}, {"load_ms": 200}]
        self.assertEqual(web.median_report(reps)["load_ms"], 200)


class DesktopFormTests(unittest.TestCase):
    def test_samples_parse_and_phases_measure(self):
        text = "\n".join("Project FPS: 60 (%.2f mspf)" % v
                         for v in (16.7, 16.7, 30.0, 16.7, 16.7))
        samples = desktop.parse_samples(text, 0.0)
        self.assertEqual(len(samples), 5)
        stats = desktop.phase_stats(samples, {"idle": (0.0, 5.0)})
        self.assertEqual(stats["idle"]["n"], 4)
        self.assertEqual(stats["idle"]["worst"], 30.0)

    def test_load_seconds_lands_within_a_quarter_of_the_median(self):
        samples = [(0.0, 90.0), (1.0, 50.0), (2.0, 17.0), (3.0, 16.8)]
        self.assertEqual(desktop.load_seconds(samples, 0.0, 16.9), 2.0)
        self.assertIsNone(desktop.load_seconds(samples, 0.0, 3.0))

    def test_the_table_names_mean_and_worst(self):
        lines = desktop.table_lines({"rel": {"idle": {"mean": 16.7, "worst": 30.0}}}, ["idle"])
        self.assertIn("16.70 / 30.00", lines[-1])


class LoadFormTests(unittest.TestCase):
    def test_load_lines_parse(self):
        text = ("LOAD: total_ms=812 ok=true\n"
                "LOAD: mark=boot t=100 dt=100\nLOAD: mark=world t=812 dt=712\n")
        total, ok, marks = load.parse_loads(text)
        self.assertEqual(total, 812.0)
        self.assertTrue(ok)
        self.assertEqual(marks[-1], ("world", 812.0, 712.0))


class BarsTests(unittest.TestCase):
    def test_the_three_checks(self):
        lying = [{"t": 0.0, "ratio": 0.5, "pct": "100%"}, {"t": 0.1, "ratio": 0.5, "pct": "100%"}]
        self.assertTrue(any("100%" in p for p in bars.judge(lying)))
        backwards = [{"t": 0.0, "ratio": 0.8, "pct": "80%"}, {"t": 0.1, "ratio": 0.4, "pct": "40%"}]
        self.assertTrue(any("backwards" in p for p in bars.judge(backwards)))
        frozen = [{"t": i * 0.2, "ratio": 0.5, "pct": "50%"} for i in range(6)]
        self.assertTrue(any("frozen" in p for p in bars.judge(frozen)))
        clean = [{"t": 0.0, "ratio": 0.2, "pct": "20%"}, {"t": 0.1, "ratio": 0.99, "pct": "99%"}]
        self.assertEqual(bars.judge(clean), [])


class HitchTests(unittest.TestCase):
    def test_the_sink_takes_rows_and_reads_one_run_back(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            site = root / "site"
            site.mkdir()
            (site / "index.html").write_text("<html></html>", encoding="utf-8")
            server = hitch.make_server(site, 0, root / "logs", "/hitch")
            port = server.server_address[1]
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                req = urllib.request.Request(
                    "http://127.0.0.1:%d/hitch" % port,
                    data=json.dumps({"ev": "bench", "fps_pct": 100.0}).encode(),
                    headers={"Content-Type": "application/json"}, method="POST")
                urllib.request.urlopen(req, timeout=10).read()
            finally:
                server.shutdown()
            got = hitch.rows(root / "logs", "run1")
            self.assertEqual(len(got), 1)
            self.assertEqual(got[0]["fps_pct"], 100.0)


class RegistryTests(unittest.TestCase):
    def test_the_bench_group_stands_with_its_five_commands(self):
        from gameright.core.registry import Registry
        from gameright.godot.definitions import bench

        registry = Registry()
        bench.register(registry)
        commands = registry.commands("bench")
        self.assertEqual([c.name for c in commands],
                         ["bars", "desktop", "frame", "load", "web"])


if __name__ == "__main__":
    unittest.main()
