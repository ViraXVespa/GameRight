"""shot bake: declared bake steps, generalized from the demo's bake commands."""
from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from gameright.core.cli import main

MK = "import sys\nfrom pathlib import Path\nPath(sys.argv[1]).write_text('x')\n" + \
     "if len(sys.argv) > 2:\n    Path(sys.argv[2]).write_text('stray')\n"


def _run(*argv: str) -> tuple[int, str]:
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = main(list(argv))
    return code, buf.getvalue()


class Bake(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "mk.py").write_text(MK, encoding="utf-8")
        (self.root / "in.txt").write_text("src", encoding="utf-8")
        (self.root / "bake.json").write_text(json.dumps({"steps": [
            {"name": "camp", "script": "mk.py", "args": ["camp.out"], "group": "art", "inputs": ["in.txt"], "outputs": ["camp.out"]},
            {"name": "ground", "command": ["python", "mk.py", "ground.out"], "group": "art", "outputs": ["ground.out"]},
            {"name": "frames", "command": ["python", "mk.py", "frames.out", "stray.txt"], "outputs": ["frames.out"]},
            {"name": "soles", "command": ["python", "mk.py", "elsewhere.out"], "outputs": ["soles.json"]},
        ]}), encoding="utf-8")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _bake(self, *args: str) -> tuple[int, str]:
        return _run("shot", "bake", *args, "--root", str(self.root), "--config", "bake.json")

    def test_list_one_and_group(self) -> None:
        code, out = self._bake("--list")
        self.assertEqual(code, 0, out)
        self.assertIn("RESULT INFO steps=4", out)
        self.assertFalse((self.root / "camp.out").exists())
        code, out = self._bake("camp")
        self.assertEqual(code, 0, out)
        code, out = self._bake("--step-group", "art")
        self.assertEqual(code, 0, out)
        self.assertIn("RESULT PASS ran=2", out)

    def test_outside_change_and_missing_output_fail(self) -> None:
        code, out = self._bake("frames")
        self.assertNotEqual(code, 0)
        self.assertIn("outside its declared outputs: stray.txt", out)
        code, out = self._bake("soles")
        self.assertNotEqual(code, 0)
        self.assertIn("declared output not produced: soles.json", out)

    def test_missing_config_fails_plainly(self) -> None:
        code, out = _run("shot", "bake", "--root", str(self.root))
        self.assertNotEqual(code, 0)
        self.assertIn("Nothing was run", out)


if __name__ == "__main__":
    unittest.main()
