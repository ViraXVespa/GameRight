"""`look output` dispatch tests: the output store's reader, end to end
through the CLI (issue #744). The store is seeded directly; the
command under test is the registered `look output`."""
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core import cli  # noqa: E402
from gameright.core.outputstore import OutputStore, store_dir  # noqa: E402


class OutputDispatchTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tree = Path(self._tmp.name) / "tree"
        self.tree.mkdir()
        self.log_root = Path(self._tmp.name) / "_logs"
        store = OutputStore(store_dir(self.tree))
        self.handle = store.put(
            [f"body line {i}" for i in range(60)] + ["check core: FAIL"],
            "prove prove",
        )

    def run_cli(self, argv):
        stream = io.StringIO()
        code = cli.main(argv, stream=stream, log_root=self.log_root)
        return code, stream.getvalue()

    def test_no_handle_lists_the_store(self):
        code, output = self.run_cli(["look", "output", "--root", str(self.tree)])
        self.assertEqual(code, 0)
        self.assertIn(f"{self.handle} ", output)
        self.assertIn("prove prove  61 lines", output)
        self.assertTrue(output.rstrip().endswith("entries=1"), output)

    def test_page_and_match_by_handle(self):
        code, output = self.run_cli(
            ["look", "output", self.handle, "--root", str(self.tree),
             "--start", "58", "--count", "10"]
        )
        self.assertEqual(code, 0)
        self.assertIn("body line 59", output)
        self.assertIn("check core: FAIL", output)
        code, output = self.run_cli(
            ["look", "output", self.handle, "--root", str(self.tree),
             "--match", "FAIL"]
        )
        self.assertEqual(code, 0)
        self.assertIn("61: check core: FAIL", output)
        self.assertNotIn("body line 3", output)

    def test_missing_handle_degrades_to_info(self):
        code, output = self.run_cli(
            ["look", "output", "q99", "--root", str(self.tree)]
        )
        self.assertEqual(code, 0)
        self.assertIn("No stored output q99.", output)
        self.assertIn("found=0", output)


if __name__ == "__main__":
    unittest.main()
