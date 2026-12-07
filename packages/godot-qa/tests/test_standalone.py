"""The package stands alone: only the package on the path, an unrelated
working directory, no wdbtools anywhere in the process — and both
checkers plus the `python -m godot_qa` entry run (the imglib pattern)."""
from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PKG_SRC = Path(__file__).resolve().parents[1] / "src"

PROBE = r"""
import sys
assert not any(m == "wdbtools" or m.startswith("wdbtools.") for m in sys.modules), "wdbtools leaked in"
from pathlib import Path
from godot_qa import checkers
root = Path(sys.argv[1])
for name in checkers.names():
    rep = checkers.get(name).run(root)
    print(name, rep.status, rep.counts)
print("standalone ok")
"""


class Standalone(unittest.TestCase):
    def _run(self, argv, cwd):
        return subprocess.run(
            [sys.executable, *argv], cwd=cwd,
            env={"PYTHONPATH": str(PKG_SRC), "PATH": "/usr/bin:/bin"},
            capture_output=True, text=True, timeout=300,
        )

    def test_import_and_run_isolated(self):
        import fixtures

        with tempfile.TemporaryDirectory() as td:
            root = fixtures.unused_tree(Path(td) / "proj")
            fixtures.dupes_tree(root)
            r = self._run(["-c", PROBE, str(root)], cwd=td)
        self.assertEqual(r.returncode, 0, f"stdout:\n{r.stdout}\nstderr:\n{r.stderr}")
        self.assertIn("standalone ok", r.stdout)

    def test_module_entry_point(self):
        import fixtures

        with tempfile.TemporaryDirectory() as td:
            root = fixtures.dupes_tree(Path(td) / "proj")
            r = self._run(["-m", "godot_qa", "dupes", "--root", str(root)], cwd=td)
        self.assertEqual(r.returncode, 0, f"stdout:\n{r.stdout}\nstderr:\n{r.stderr}")
        self.assertIn("RESULT INFO", r.stdout)


if __name__ == "__main__":
    unittest.main()
