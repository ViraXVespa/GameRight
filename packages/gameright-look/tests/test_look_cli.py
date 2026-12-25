from lookkit import *  # noqa: F401,F403
import io
import unittest
from pathlib import Path
from gameright.core import cli
from lookkit import TreeCase


class CliTests(TreeCase):
    def run_cli(self, argv):
        stream = io.StringIO()
        code = cli.main(argv, stream=stream, log_root=Path(self._tmp.name) / "_logs")
        return code, stream.getvalue()

    def test_look_commands_dispatch_and_end_with_result(self):
        code, out = self.run_cli(["look", "xref", "strike", "--path", "scripts", "--root", str(self.root)])
        self.assertEqual(code, 0)
        self.assertTrue(out.splitlines()[-1].startswith("RESULT PASS"))
        self.assertIn("hits=1", out.splitlines()[-1])
        code, out = self.run_cli(["look", "route", "--root", str(self.root)])
        self.assertEqual(code, 0)
        self.assertIn("door\tcombat", out)

    def test_missing_target_via_cli_refuses_nonzero(self):
        code, out = self.run_cli(["look", "func", "nope", "--root", str(self.root)])
        self.assertNotEqual(code, 0)
        self.assertIn("RESULT FAIL", out)


if __name__ == "__main__":
    unittest.main()
