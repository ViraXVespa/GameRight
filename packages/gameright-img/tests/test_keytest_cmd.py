"""img keytest: the demo's media keytest, restored as a command."""
from __future__ import annotations

import io
import json
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from gameright.core.cli import main

GOLDEN = Path(__file__).resolve().parent / "golden"


def _run(*argv: str) -> tuple[int, str]:
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = main(list(argv))
    return code, buf.getvalue()


class KeytestCommandTests(unittest.TestCase):
    def test_shipped_golden_set_passes(self) -> None:
        code, out = _run("img", "keytest")
        self.assertEqual(code, 0, out)
        self.assertIn("RESULT PASS", out)
        self.assertIn("checked=4", out)

    def test_only_picks_one_and_unknown_name_fails(self) -> None:
        code, out = _run("img", "keytest", "--only", "wisp")
        self.assertEqual(code, 0, out)
        self.assertIn("checked=1", out)
        code, out = _run("img", "keytest", "--only", "nope")
        self.assertEqual(code, 1, out)
        self.assertIn("unknown golden names", out)

    def test_tight_expectations_fail(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            exp = Path(tmp) / "expect.json"
            data = json.loads((GOLDEN / "keytest_expect.json").read_text(encoding="utf-8"))
            data["default"] = {**data["default"], "sad": -1}
            exp.write_text(json.dumps(data), encoding="utf-8")
            code, out = _run("img", "keytest", "--expect", str(exp), "--only", "wisp")
            self.assertEqual(code, 1, out)
            self.assertIn("sad", out)

    def test_missing_golden_or_expect_says_so(self) -> None:
        for argv in (("--golden", "/tmp/no-such-golden"), ("--expect", "/tmp/no-such-expect.json")):
            code, out = _run("img", "keytest", *argv)
            self.assertEqual(code, 1, out)
            self.assertIn("Nothing was checked", out)
            self.assertNotIn("RESULT PASS", out)

    def test_golden_folder_named_by_caller(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp) / "g"
            shutil.copytree(GOLDEN, dst)
            code, out = _run("img", "keytest", "--golden", str(dst), "--only", "crack")
            self.assertEqual(code, 0, out)


if __name__ == "__main__":
    unittest.main()
