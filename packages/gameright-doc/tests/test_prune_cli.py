from prunekit import *  # noqa: F401,F403
import io
import unittest
from pathlib import Path
from gameright.core import cli
from prunekit import PruneCase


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
