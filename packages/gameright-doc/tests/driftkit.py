"""Doc drift tests: the four restatement kinds (value, set, copy,
links), the anti-vacuity rules (a source that states nothing, a
class with too few homes), declaration refusals, degradation when
nothing is declared, and CLI dispatch as `gameright doc drift`."""

import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.doc.drift import build_drift






def _write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _declare(root: Path, body: str) -> None:
    _write(root, "design/drift.toml", body)


VALUE_AGREE = """
[[class]]
name = "starter types"
kind = "value"
[[class.source]]
count = "types/*.yaml"
owner = true
[[class.source]]
file = "README.md"
pattern = "(\\\\d+) starter types"
"""


SET_AGREE = """
[[class]]
name = "event kinds"
kind = "set"
[[class.source]]
file = "code.py"
pattern = "report\\\\(\\"([a-z_]+)\\""
[[class.source]]
file = "docs/EVENTS.md"
pattern = "^- `([a-z_]+)`"
section = "## What is sent"
"""


class DriftCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def build(self):
        return build_drift(self.root)
