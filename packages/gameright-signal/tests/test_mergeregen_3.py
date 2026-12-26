from __future__ import annotations
from mergeregenkit import *  # noqa: F401,F403
import io
import json
import tempfile
import unittest
from pathlib import Path
from gameright.signal.journal import SqliteJournal  # noqa: E402
from mergeregenkit import R, merged_event


class CliDispatchTests(unittest.TestCase):
    """The command through the real CLI surface: the argv
    pair dispatches, the report names the standing fire,
    and the refusal names itself."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.journal_path = self.tmp / "journal.db"
        journal = SqliteJournal(self.journal_path)
        journal.append(merged_event(7))
        journal.close()
        self.targets_path = self.tmp / "targets.json"
        self.targets_path.write_text(json.dumps({R: {
            "branches": ["main"], "checkout": "/tmp/co"}}),
            encoding="utf-8")

    def tearDown(self):
        self._tmp.cleanup()

    def dispatch(self, argv):
        from gameright.core import cli

        stream = io.StringIO()
        code = cli.main(argv, stream=stream,
                        log_root=self.tmp / "_logs")
        return code, stream.getvalue()

    def test_the_report_run_dispatches(self):
        code, out = self.dispatch(
            ["signal", "merge-regen", "--journal",
             str(self.journal_path), "--targets",
             str(self.targets_path)])
        self.assertEqual(code, 0, out)
        self.assertIn("standing due", out)
        self.assertIn("RESULT PASS", out)

    def test_no_targets_refuses_in_plain_words(self):
        code, out = self.dispatch(
            ["signal", "merge-regen", "--journal",
             str(self.journal_path)])
        self.assertNotEqual(code, 0, out)
        self.assertIn("no regen targets", out)


if __name__ == "__main__":
    unittest.main()
