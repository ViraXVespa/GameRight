from changelogkit import *  # noqa: F401,F403
import io
import tempfile
from pathlib import Path
from gameright.core import cli
from changelogkit import ENTRY_MINOR_SHIP, make_repo


class Handler_part2:
    def test_check_diff_missing_file_refused_plainly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.2.0-context-command.md": ENTRY_MINOR_SHIP})
            code, out = self._check_with_diff(root, Path(tmp) / "nope.diff")
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("is not readable", out)
            self.assertIn("RESULT FAIL", out)

    def test_check_diff_directory_refused_plainly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.2.0-context-command.md": ENTRY_MINOR_SHIP})
            code, out = self._check_with_diff(root, Path(tmp))
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("is not readable", out)

    def test_check_diff_non_utf8_refused_plainly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.2.0-context-command.md": ENTRY_MINOR_SHIP})
            diff = Path(tmp) / "bad.diff"
            diff.write_bytes(b"\xff\xfe not utf-8")
            code, out = self._check_with_diff(root, diff)
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("is not readable", out)

    def test_check_local_mode(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.2.0-context-command.md": ENTRY_MINOR_SHIP})
            stream = io.StringIO()
            code = cli.main(
                ["doc", "changelog", "check", "--root", str(root)], stream=stream
            )
            self.assertEqual(code, 0)
            self.assertIn("mode=local", stream.getvalue())
