"""The extracted imglib package (packages/imglib) stays a package.

Layout checks are stdlib-only and always run. The behavioural check —
imglib's own self-test, run against the package with only the package
on the path — needs imglib's dependencies (numpy, Pillow, OpenCV),
which the tools repo itself does not require. CI installs the package
(`pip install ./packages/imglib`), so the check runs there; on a
machine without the package's deps installed it skips. The package's
full suite lives in packages/imglib/tests (see its README) and CI
runs it as its own step.
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "packages" / "imglib"
MODULES = ("__init__", "band", "color", "compare", "geom", "glyphs", "grid",
           "imgio", "key", "look", "matte", "overlay", "selftest")

try:
    import cv2  # noqa: F401
    import numpy  # noqa: F401
    import PIL  # noqa: F401
    HAVE_DEPS = True
except ImportError:
    HAVE_DEPS = False


class PackageLayout(unittest.TestCase):
    def test_package_files_exist(self):
        for rel in ("pyproject.toml", "README.md", "src/imglib/__init__.py"):
            self.assertTrue((PKG / rel).is_file(), rel)
        for mod in MODULES:
            self.assertTrue((PKG / "src" / "imglib" / f"{mod}.py").is_file(), mod)

    def test_golden_set_present(self):
        for name in ("nail", "tree", "crack", "wisp"):
            self.assertTrue((PKG / "tests" / "golden" / "sources" / f"{name}.png").is_file(), name)
            self.assertTrue((PKG / "tests" / "golden" / "truth" / f"{name}.png").is_file(), name)
        self.assertTrue((PKG / "tests" / "golden" / "keytest_expect.json").is_file())

    def test_no_scunet_by_design(self):
        # scunet stayed behind (torch + weights download + demo-layout
        # cache path); the package README records why. Guard the line.
        self.assertFalse((PKG / "src" / "imglib" / "scunet.py").exists())


@unittest.skipUnless(HAVE_DEPS, "imglib dependencies (numpy, Pillow, OpenCV) not installed")
class PackageBehaviour(unittest.TestCase):
    def test_selftest_standalone(self):
        probe = (
            "from imglib import selftest\n"
            "res = selftest.run()\n"
            "bad = [n for n, ok, d in res if not ok]\n"
            "assert not bad, bad\n"
            "print('selftest ok', len(res))\n"
        )
        with tempfile.TemporaryDirectory() as td:
            r = subprocess.run(
                [sys.executable, "-c", probe],
                cwd=td,
                env={"PYTHONPATH": str(PKG / "src"), "PATH": "/usr/bin:/bin"},
                capture_output=True, text=True, timeout=300,
            )
        self.assertEqual(r.returncode, 0, f"stdout:\n{r.stdout}\nstderr:\n{r.stderr}")
        self.assertIn("selftest ok", r.stdout)


if __name__ == "__main__":
    unittest.main()
