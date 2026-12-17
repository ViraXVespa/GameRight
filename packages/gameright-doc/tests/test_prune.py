"""Doc prune tests: the size budget, oldest-first order, the newest-run
and legacy keeps, index rewrites, the symlink refusals, dry-run vs
--apply, degradation, and CLI dispatch as `gameright doc prune`."""
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core import cli
from gameright.doc.prune import _logs_total, build_prune
from gameright.core.session import build_summary


def _sized(path: Path, size: int, text: str = "") -> Path:
    body = text + "x" * max(0, size - len(text))
    path.write_text(body[:size] if len(body) > size else body, encoding="utf-8", newline="\n")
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
        encoding="utf-8", newline="\n",
    )
    beta = root / "_logs" / "beta"
    beta.mkdir(parents=True)
    _sized(beta / "20261202-010000-beta.txt", 500, "old beta\nRESULT PASS\n")
    _sized(beta / "20261206-010000-beta.txt", 200, "newest beta\nRESULT PASS\n")
    (beta / "index.txt").write_text(
        "20261206-010000\tPASS\t20261206-010000-beta.txt\tnewest\n"
        "20261202-010000\tPASS\t20261202-010000-beta.txt\told\n",
        encoding="utf-8", newline="\n",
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
            ["doc", "prune", "--root", str(self.root), "--max-mb", "0"]
        )
        self.assertEqual(code, 0)
        last = out.splitlines()[-1]
        self.assertTrue(last.startswith("RESULT PASS"))
        self.assertIn("mode=dry-run", last)
        self.assertTrue(self.alpha("20261201-010000-alpha.txt").is_file())

    def test_prune_negative_max_mb_refused_and_deletes_nothing(self):
        # Round-13 audit F11: --max-mb -5 was silently clamped to a
        # zero budget (max(0, ...)) and pruned against it. Negative
        # budgets refuse plainly and nothing is deleted.
        code, out = self.run_cli(
            ["doc", "prune", "--root", str(self.root), "--max-mb", "-5", "--apply"]
        )
        self.assertEqual(code, 1)
        last = out.splitlines()[-1]
        self.assertTrue(last.startswith("RESULT FAIL"))
        self.assertIn("error=negative-max-mb", last)
        self.assertTrue(self.alpha("20261201-010000-alpha.txt").is_file())
        self.assertTrue(self.alpha("20261205-010000-alpha.txt").is_file())

    def test_prune_apply_via_cli_deletes(self):
        code, out = self.run_cli(
            ["doc", "prune", "--root", str(self.root), "--max-mb", "0", "--apply"]
        )
        self.assertEqual(code, 0)
        self.assertTrue(out.splitlines()[-1].startswith("RESULT PASS"))
        self.assertFalse(self.alpha("20261201-010000-alpha.txt").exists())
        self.assertTrue(self.alpha("20261205-010000-alpha.txt").is_file())


if __name__ == "__main__":
    unittest.main()
