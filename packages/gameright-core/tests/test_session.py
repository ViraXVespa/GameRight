"""Look summary tests: builders, the hard budget, degradation, CLI dispatch."""
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import cli
from gameright.core.registry import load_registry
from gameright.core.session import (
    MAX_SUMMARY_BYTES,
    build_summary,
    known_jobs,
    parse_index,
)

def _look_installed() -> bool:
    """The CLI dispatch tests below drive `look summary`, a
    gameright-look command: they need that toolset installed (the
    full-install CI job). In a core-only install — a supported
    configuration, exercised by the step-7 independence legs — the
    session builders above are still tested directly; only the
    dispatch through another toolset's command skips."""
    return any(c.group == "look" for c in load_registry().commands())


requires_look = unittest.skipUnless(
    _look_installed(), "needs the gameright-look toolset installed"
)

NEWEST = (
    "root=. skipImport=False\n"
    "\n"
    "--- import check exit=0 ---\n"
    "status=EXIT=0 ms=100 errBytes=0\n"
    "RESULT PASS files=191 issues=0\n"
    "\n"
    "--- gear sources exit=1 ---\n"
    "(no SCRIPT ERROR / WARNING highlights)\n"
    "SCRIPT ERROR: gear icon missing for sword\n"
    "FAIL signal: gear sources\n"
    "RESULT FAIL fail_signals=1 summary=_logs/demo/20261207-062007-demo.txt\n"
)

OLDER = (
    "an older, quieter run\n"
    "RESULT PASS checked=3\n"
)


def make_logs(root: Path) -> Path:
    job_dir = root / "_logs" / "demo"
    job_dir.mkdir(parents=True)
    (job_dir / "20261207-062007-demo.txt").write_text(NEWEST, encoding="utf-8")
    (job_dir / "20261206-114451-demo.txt").write_text(OLDER, encoding="utf-8")
    (job_dir / "index.txt").write_text(
        "# demo runs, newest first (last 20 kept; one summary per run, never overwritten)\n"
        "20261207-062007\tFAIL\t20261207-062007-demo.txt\tfail_signals=1\n"
        "20261206-114451\tPASS\t20261206-114451-demo.txt\tchecked=3\n",
        encoding="utf-8",
    )
    return root


class TreeCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_logs(Path(self._tmp.name))

    def tearDown(self):
        self._tmp.cleanup()


class ParseIndexTests(unittest.TestCase):
    def test_rows_skip_comments_and_pad_short_rows(self):
        rows = parse_index("# header\n\n20261207-062007\tFAIL\tf.txt\tnote\nshort\n")
        self.assertEqual(rows[0], ("20261207-062007", "FAIL", "f.txt", "note"))
        self.assertEqual(rows[1], ("short", "", "", ""))

    def test_stamp_when_formats_and_survives_garbage(self):
        from gameright.core.session import _stamp_when

        self.assertEqual(_stamp_when("20261207-062007"), "2026-12-07 06:20:07")
        self.assertEqual(_stamp_when("not-a-stamp"), "")


class SummaryTests(TreeCase):
    def test_newest_run_brief_carries_job_when_verdict_failures_tail(self):
        found = build_summary(self.root, "demo")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["verdict"], "FAIL")
        self.assertEqual(found.fields["runs"], 2)
        body = "\n".join(found.lines)
        self.assertIn("# summary: demo", body)
        self.assertIn("when=2026-12-07 06:20:07", body)
        self.assertIn("verdict: RESULT FAIL fail_signals=1", body)
        self.assertIn("results: 2 RESULT line(s), 1 FAIL", body)
        self.assertIn("SCRIPT ERROR: gear icon missing for sword", body)
        self.assertIn("failures (2 line(s) mention FAIL or ERROR):\n  SCRIPT ERROR", body)
        self.assertIn("index (newest first):", body)
        self.assertIn("never whole", body)

    def test_run_two_selects_the_older_run(self):
        found = build_summary(self.root, "demo", run=2)
        self.assertEqual(found.fields["verdict"], "PASS")
        self.assertIn("showing run 2", "\n".join(found.lines))

    def test_run_out_of_range_degrades_to_info(self):
        found = build_summary(self.root, "demo", run=9)
        self.assertEqual(found.status, "INFO")
        self.assertIn("outside 1-2", "\n".join(found.lines))

    def test_index_only_prints_the_index(self):
        found = build_summary(self.root, "demo", index_only=True)
        body = "\n".join(found.lines)
        self.assertIn("index (newest first):", body)
        self.assertNotIn("verdict:", body)

    def test_missing_job_lists_known_jobs_and_refuses(self):
        # The direct call the listing is rendered from: the fixture
        # tree's one known job is "demo".
        self.assertEqual(known_jobs(self.root), ["demo"])
        found = build_summary(self.root, "nope")
        self.assertEqual(found.status, "FAIL")
        body = "\n".join(found.lines)
        self.assertIn('No runs recorded for job "nope"', body)
        self.assertIn("Jobs with a summary: demo", body)

    def test_missing_root_and_no_logs_degrade_to_info(self):
        found = build_summary(self.root / "gone", "demo")
        self.assertEqual(found.status, "INFO")
        bare = Path(self._tmp.name) / "bare"
        bare.mkdir()
        found = build_summary(bare, "demo")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("No _logs folder", "\n".join(found.lines))

    def test_legacy_summary_txt_is_the_fallback(self):
        legacy_dir = self.root / "_logs" / "old"
        legacy_dir.mkdir()
        (legacy_dir / "summary.txt").write_text("legacy run\nRESULT PASS\n", encoding="utf-8")
        found = build_summary(self.root, "old")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["verdict"], "PASS")
        self.assertIn("legacy summary.txt", "\n".join(found.lines))

    def test_stamped_files_work_without_an_index(self):
        job_dir = self.root / "_logs" / "noidx"
        job_dir.mkdir()
        (job_dir / "20261207-010203-noidx.txt").write_text("run\nRESULT INFO\n", encoding="utf-8")
        found = build_summary(self.root, "noidx")
        self.assertEqual(found.status, "PASS")
        self.assertIn("no index", "\n".join(found.lines))

    def test_oversized_log_summary_stays_under_the_hard_cap(self):
        job_dir = self.root / "_logs" / "big"
        job_dir.mkdir()
        lines = ["run start"]
        for i in range(400):
            lines.append(f"FAIL detail line {i} " + "x" * 120)
        lines.append("RESULT FAIL fail_signals=400")
        (job_dir / "20261207-062007-big.txt").write_text(
            "\n".join(lines) + "\n", encoding="utf-8"
        )
        (job_dir / "index.txt").write_text(
            "20261207-062007\tFAIL\t20261207-062007-big.txt\tfail_signals=400\n",
            encoding="utf-8",
        )
        found = build_summary(self.root, "big")
        body = "\n".join(found.lines)
        self.assertLessEqual(len(body.encode("utf-8")), MAX_SUMMARY_BYTES)
        self.assertEqual(found.fields["verdict"], "FAIL")
        self.assertIn("verdict: RESULT FAIL fail_signals=400", body)
        self.assertIn("more in the full log", body)

    def test_huge_quiet_log_still_summarizes_briefly(self):
        job_dir = self.root / "_logs" / "quiet"
        job_dir.mkdir()
        body = "\n".join(f"noise line {i}" for i in range(5000)) + "\nRESULT PASS\n"
        (job_dir / "20261207-062007-quiet.txt").write_text(body, encoding="utf-8")
        found = build_summary(self.root, "quiet")
        self.assertEqual(found.fields["lines"], 5001)
        self.assertLessEqual(len("\n".join(found.lines).encode("utf-8")), MAX_SUMMARY_BYTES)


class CliTests(TreeCase):
    def run_cli(self, argv):
        stream = io.StringIO()
        code = cli.main(argv, stream=stream, log_root=Path(self._tmp.name) / "wdb-logs")
        return code, stream.getvalue()

    @requires_look
    def test_summary_dispatches_and_ends_with_result(self):
        code, out = self.run_cli(["look", "summary", "demo", "--root", str(self.root)])
        self.assertEqual(code, 0)
        last = out.splitlines()[-1]
        self.assertTrue(last.startswith("RESULT PASS"))
        self.assertIn("verdict=FAIL", last)
        self.assertIn("# summary: demo", out)

    @requires_look
    def test_missing_job_via_cli_refuses_non_zero(self):
        code, out = self.run_cli(["look", "summary", "nope", "--root", str(self.root)])
        self.assertNotEqual(code, 0)
        self.assertTrue(out.splitlines()[-1].startswith("RESULT FAIL"))


if __name__ == "__main__":
    unittest.main()
