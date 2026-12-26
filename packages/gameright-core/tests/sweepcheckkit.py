import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from types import SimpleNamespace




class _Out:
    def __init__(self):
        self.lines = []

    def line(self, text=""):
        self.lines.append(text)


def run(handler, **args):
    ctx = SimpleNamespace(args=SimpleNamespace(**args), out=_Out())
    return handler(ctx), ctx


class HandlerFixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, text):
        path = self.root / name
        path.write_text(text, encoding="utf-8")
        return str(path)
