from prunekit import *  # noqa: F401,F403
from pathlib import Path
from gameright.doc.prune import _logs_total, build_prune
from gameright.core.session import build_summary
from prunekit import PruneCase, _sized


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
