import io
import unittest

from tidepool.cli import main
from tidepool.pool import PoolRegistry
from tidepool.samples import SampleLog


class TestCli(unittest.TestCase):
    def _run(self, argv):
        out = io.StringIO()
        code = main(argv, PoolRegistry(), SampleLog(), out=out)
        return code, out.getvalue()

    def test_register_ok(self):
        code, text = self._run(["register", "north-cove", "54.1,-5.5"])
        self.assertEqual(code, 0)
        self.assertIn("registered north-cove", text)

    def test_usage_error_exits_2(self):
        code, _text = self._run(["frobnicate"])
        self.assertEqual(code, 2)
        code, _text = self._run([])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
