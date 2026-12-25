"""Doc prune tests: the size budget, oldest-first order, the newest-run
and legacy keeps, index rewrites, the symlink refusals, dry-run vs
--apply, degradation, and CLI dispatch as `gameright doc prune`."""

import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.doc.prune import _logs_total, build_prune






def _sized(path: Path, size: int, text: str = "") -> Path:
    body = text + "x" * max(0, size - len(text))
    path.write_text(body[:size] if len(body) > size else body, encoding="utf-8", newline="\n")
    return path


def make_prune_tree(root: Path) -> Path:
    """Two jobs, five runs. Sizes: A1 600 (500 summary + 100 raw log),
    B1 500, A2 400, A3 300 (alpha's newest), B2 200 (beta's newest).
    Global oldest-first candidate order: A1, B1, A2."""
    alpha = root / "_logs" / "alpha"
    alpha.mkdir(parents=True)
    _sized(alpha / "20261201-010000-alpha.txt", 500, "oldest alpha\nRESULT PASS\n")
    _sized(alpha / "20261201-010000-alpha.log", 100)
    _sized(alpha / "20261203-010000-alpha.txt", 400, "middle alpha\nRESULT PASS\n")
    _sized(alpha / "20261205-010000-alpha.txt", 300, "newest alpha\nRESULT FAIL\n")
    (alpha / "index.txt").write_text(
        "# alpha runs, newest first\n"
        "20261205-010000\tFAIL\t20261205-010000-alpha.txt\tnewest\n"
        "20261203-010000\tPASS\t20261203-010000-alpha.txt\tmiddle\n"
        "20261201-010000\tPASS\t20261201-010000-alpha.txt\toldest\n",
        encoding="utf-8", newline="\n",
    )
    beta = root / "_logs" / "beta"
    beta.mkdir(parents=True)
    _sized(beta / "20261202-010000-beta.txt", 500, "old beta\nRESULT PASS\n")
    _sized(beta / "20261206-010000-beta.txt", 200, "newest beta\nRESULT PASS\n")
    (beta / "index.txt").write_text(
        "20261206-010000\tPASS\t20261206-010000-beta.txt\tnewest\n"
        "20261202-010000\tPASS\t20261202-010000-beta.txt\told\n",
        encoding="utf-8", newline="\n",
    )
    return root


class PruneCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_prune_tree(Path(self._tmp.name))
        self.total = _logs_total(self.root / "_logs")

    def tearDown(self):
        self._tmp.cleanup()

    def alpha(self, name: str) -> Path:
        return self.root / "_logs" / "alpha" / name

    def beta(self, name: str) -> Path:
        return self.root / "_logs" / "beta" / name
