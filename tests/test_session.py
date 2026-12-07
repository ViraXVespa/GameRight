"""Look summary tests: builders, the hard budget, degradation, CLI dispatch."""
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from wdbtools import cli
from wdbtools.session import (
    MAX_SUMMARY_BYTES,
    _logs_total,
    build_prune,
    build_summary,
    known_jobs,
    parse_index,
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
        from wdbtools.session import _stamp_when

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

    def test_missing_job_lists_known_jobs_as_info(self):
        found = build_summary(self.root, "nope")
        self.assertEqual(found.status, "INFO")
        body = "\n".join(found.lines)
        self.assertIn('No runs recorded for job "nope"', body)
        self.assertIn("Jobs with a summary: demo", body)

    def test_missing_root_and_no_logs_degrade_to_info(self):
        found = build_summary(self.root / "gone", "demo")
        self.assertEqual(found.status, "INFO")
        bare = Path(self._tmp.name) / "bare"
        bare.mkdir()
        found = build_summary(bare, "demo")
        self.assertEqual(found.status, "INFO")
        self.assertIn("No _logs folder", "\n".join(found.lines))

    def test_known_jobs_finds_the_fixture_job(self):
        self.assertEqual(known_jobs(self.root), ["demo"])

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

    def test_summary_dispatches_and_ends_with_result(self):
        code, out = self.run_cli(["look", "summary", "demo", "--root", str(self.root)])
        self.assertEqual(code, 0)
        last = out.splitlines()[-1]
        self.assertTrue(last.startswith("RESULT PASS"))
        self.assertIn("verdict=FAIL", last)
        self.assertIn("# summary: demo", out)

    def test_missing_job_via_cli_is_info_exit_zero(self):
        code, out = self.run_cli(["look", "summary", "nope", "--root", str(self.root)])
        self.assertEqual(code, 0)
        self.assertTrue(out.splitlines()[-1].startswith("RESULT INFO"))


def _sized(path: Path, size: int, text: str = "") -> Path:
    body = text + "x" * max(0, size - len(text))
    path.write_text(body[:size] if len(body) > size else body, encoding="utf-8")
    return path


def make_prune_tree(root: Path) -> Path:
    """Two jobs, five runs. Sizes: A1 600 (500 summary + 100 raw log),
    B1 500, A2 400, A3 300 (alpha's newest), B2 200 (beta's newest).
    Global oldest-first candidate order: A1, B1, A2."""
    alpha = root / "_logs" / "alpha"
    alpha.mkdir(parents=True)
    _sized(alpha / "20261201-010000-alpha.txt", 500, "oldest alpha\nRESULT PASS\n")
    _sized(alpha / "20261201-010000-alpha.log", 100)
    _sized(alpha / "20261203-010000-alpha.txt", 400, "middle alpha\nRESULT PASS\n")
    _sized(alpha / "20261205-010000-alpha.txt", 300, "newest alpha\nRESULT FAIL\n")
    (alpha / "index.txt").write_text(
        "# alpha runs, newest first\n"
        "20261205-010000\tFAIL\t20261205-010000-alpha.txt\tnewest\n"
        "20261203-010000\tPASS\t20261203-010000-alpha.txt\tmiddle\n"
        "20261201-010000\tPASS\t20261201-010000-alpha.txt\toldest\n",
        encoding="utf-8",
    )
    beta = root / "_logs" / "beta"
    beta.mkdir(parents=True)
    _sized(beta / "20261202-010000-beta.txt", 500, "old beta\nRESULT PASS\n")
    _sized(beta / "20261206-010000-beta.txt", 200, "newest beta\nRESULT PASS\n")
    (beta / "index.txt").write_text(
        "20261206-010000\tPASS\t20261206-010000-beta.txt\tnewest\n"
        "20261202-010000\tPASS\t20261202-010000-beta.txt\told\n",
        encoding="utf-8",
    )
    return root


class PruneCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_prune_tree(Path(self._tmp.name))
        self.total = _logs_total(self.root / "_logs")

    def tearDown(self):
        self._tmp.cleanup()

    def alpha(self, name: str) -> Path:
        return self.root / "_logs" / "alpha" / name

    def beta(self, name: str) -> Path:
        return self.root / "_logs" / "beta" / name


class PruneTests(PruneCase):
    def test_under_budget_is_info_and_deletes_nothing(self):
        found = build_prune(self.root, max_bytes=self.total, apply=True)
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["deleted"], 0)
        self.assertIn("Nothing to prune", "\n".join(found.lines))
        self.assertTrue(self.alpha("20261201-010000-alpha.txt").is_file())

    def test_dry_run_lists_oldest_first_and_deletes_nothing(self):
        found = build_prune(self.root, max_bytes=self.total - 600, apply=False)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["mode"], "dry-run")
        self.assertEqual(found.fields["runs"], 1)
        self.assertEqual(found.fields["deleted"], 2)  # summary + raw companion
        self.assertEqual(found.fields["freed_bytes"], 600)
        body = "\n".join(found.lines)
        self.assertIn("would delete (oldest runs first", body)
        self.assertIn("20261201-010000-alpha.txt", body)
        self.assertIn("20261201-010000-alpha.log", body)
        self.assertTrue(self.alpha("20261201-010000-alpha.txt").is_file())
        self.assertTrue(self.alpha("20261201-010000-alpha.log").is_file())

    def test_apply_deletes_oldest_first_across_jobs_and_rewrites_index(self):
        found = build_prune(self.root, max_bytes=self.total - 1100, apply=True)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["freed_bytes"], 1100)
        self.assertEqual(found.fields["after_bytes"], self.total - 1100)
        # A1 (600) and B1 (500) are gone; A2 survives — budget met exactly.
        self.assertFalse(self.alpha("20261201-010000-alpha.txt").exists())
        self.assertFalse(self.alpha("20261201-010000-alpha.log").exists())
        self.assertFalse(self.beta("20261202-010000-beta.txt").exists())
        self.assertTrue(self.alpha("20261203-010000-alpha.txt").is_file())
        self.assertTrue(self.alpha("20261205-010000-alpha.txt").is_file())
        self.assertTrue(self.beta("20261206-010000-beta.txt").is_file())
        # On disk it lands at or under the projection (rewritten indexes
        # shrink a little further).
        self.assertLessEqual(_logs_total(self.root / "_logs"), self.total - 1100)
        # Indexes keep comments and only rows whose file still exists.
        alpha_index = (self.alpha("index.txt")).read_text(encoding="utf-8")
        self.assertIn("# alpha runs, newest first", alpha_index)
        self.assertIn("20261205-010000", alpha_index)
        self.assertIn("20261203-010000", alpha_index)
        self.assertNotIn("20261201-010000", alpha_index)
        beta_index = (self.beta("index.txt")).read_text(encoding="utf-8")
        self.assertIn("20261206-010000", beta_index)
        self.assertNotIn("20261202-010000", beta_index)

    def test_summary_still_reads_a_pruned_job(self):
        build_prune(self.root, max_bytes=self.total - 1100, apply=True)
        found = build_summary(self.root, "alpha")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["runs"], 2)
        self.assertEqual(found.fields["verdict"], "FAIL")

    def test_newest_runs_kept_even_when_they_alone_exceed_the_budget(self):
        found = build_prune(self.root, max_bytes=10, apply=True)
        self.assertEqual(found.status, "PASS")
        self.assertGreater(found.fields["after_bytes"], 10)
        self.assertIn("Still over the budget", "\n".join(found.lines))
        self.assertTrue(self.alpha("20261205-010000-alpha.txt").is_file())
        self.assertTrue(self.beta("20261206-010000-beta.txt").is_file())
        self.assertFalse(self.alpha("20261203-010000-alpha.txt").exists())

    def test_legacy_summary_is_never_deleted(self):
        old = self.root / "_logs" / "old"
        old.mkdir()
        _sized(old / "summary.txt", 5000, "legacy\nRESULT PASS\n")
        total = _logs_total(self.root / "_logs")
        build_prune(self.root, max_bytes=10, apply=True)
        self.assertTrue((old / "summary.txt").is_file())
        self.assertLess(_logs_total(self.root / "_logs"), total)

    def test_missing_root_and_no_logs_degrade_to_info(self):
        found = build_prune(self.root / "gone", max_bytes=1, apply=True)
        self.assertEqual(found.status, "INFO")
        bare = Path(self._tmp.name) / "bare"
        bare.mkdir()
        found = build_prune(bare, max_bytes=1, apply=True)
        self.assertEqual(found.status, "INFO")
        self.assertIn("No _logs folder", "\n".join(found.lines))

    def test_symlinked_logs_folder_is_refused_and_untouched(self):
        outside = Path(self._tmp.name) / "outside"
        (outside / "job").mkdir(parents=True)
        _sized(outside / "job" / "20261201-010000-job.txt", 900, "outside\nRESULT PASS\n")
        link_root = Path(self._tmp.name) / "linkroot"
        link_root.mkdir()
        (link_root / "_logs").symlink_to(outside, target_is_directory=True)
        found = build_prune(link_root, max_bytes=1, apply=True)
        self.assertEqual(found.status, "INFO")
        self.assertIn("Refused", "\n".join(found.lines))
        self.assertTrue((outside / "job" / "20261201-010000-job.txt").is_file())

    def test_symlinked_run_file_is_never_a_candidate(self):
        outside_file = Path(self._tmp.name) / "outside-run.txt"
        _sized(outside_file, 900, "outside\nRESULT PASS\n")
        link = self.alpha("20261101-010000-alpha.txt")
        link.symlink_to(outside_file)
        build_prune(self.root, max_bytes=10, apply=True)
        self.assertTrue(outside_file.is_file())
        self.assertTrue(link.is_symlink())


class PruneCliTests(PruneCase):
    def run_cli(self, argv):
        stream = io.StringIO()
        code = cli.main(argv, stream=stream, log_root=Path(self._tmp.name) / "wdb-logs")
        return code, stream.getvalue()

    def test_prune_dispatches_dry_run_by_default(self):
        code, out = self.run_cli(
            ["look", "prune", "--root", str(self.root), "--max-mb", "0"]
        )
        self.assertEqual(code, 0)
        last = out.splitlines()[-1]
        self.assertTrue(last.startswith("RESULT PASS"))
        self.assertIn("mode=dry-run", last)
        self.assertTrue(self.alpha("20261201-010000-alpha.txt").is_file())

    def test_prune_apply_via_cli_deletes(self):
        code, out = self.run_cli(
            ["look", "prune", "--root", str(self.root), "--max-mb", "0", "--apply"]
        )
        self.assertEqual(code, 0)
        self.assertTrue(out.splitlines()[-1].startswith("RESULT PASS"))
        self.assertFalse(self.alpha("20261201-010000-alpha.txt").exists())
        self.assertTrue(self.alpha("20261205-010000-alpha.txt").is_file())


if __name__ == "__main__":
    unittest.main()
