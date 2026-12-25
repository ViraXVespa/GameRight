from __future__ import annotations
import io
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core import cli






GOLDEN = Path(__file__).resolve().parent / "golden"


try:
    import cv2  # noqa: F401
    import numpy  # noqa: F401
    import PIL  # noqa: F401

    HAVE_DEPS = True
except ImportError:
    HAVE_DEPS = False


class _TempDirRunMixin:
    """Shared temp-dir teardown + CLI runner for the deps-present classes
    below: each class's setUp builds self._td (a TemporaryDirectory) and
    self.dir inside it; the mixin owns the identical tearDown/_run pair."""

    def tearDown(self):
        self._td.cleanup()

    def _run(self, argv: list[str]) -> tuple[int, str]:
        stream = io.StringIO()
        code = cli.main(argv, stream=stream)
        return code, stream.getvalue()
