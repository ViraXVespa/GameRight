"""The extracted gameright-img package (packages/gameright-img).

Layout checks are stdlib-only and always run. The behavioural checks
run the img toolset in a subprocess with only gameright-img and
gameright-core on the path: the img commands must import and work
without wdbtools — a toolset distribution stands on core alone,
never back on the root distribution it was extracted from. (Its
commands reach the registry only through the ``gameright.commands``
entry point — see gameright.img.definitions — never by core
importing it.)

The package also carries the folded imglib library (steps 4+6: the
formerly standalone ``packages/imglib`` dist folded into this one,
the ``imglib`` import name kept). The library checks below are the
old imglib bridge test's, moved with the library: layout, the golden
set, the no-scunet line, and the standalone self-test — the last
needs the library's dependencies (numpy, Pillow, OpenCV), which the
tools repo itself does not require; CI installs the package, so the
check runs there, and it skips where the deps are absent.
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "packages" / "gameright-img"
CORE = ROOT / "packages" / "gameright-core"
MODULES = ("__init__", "definitions", "img")
IMGLIB_MODULES = ("__init__", "band", "color", "compare", "geom", "glyphs",
                  "grid", "imgio", "key", "look", "matte", "overlay", "selftest")

try:
    import cv2  # noqa: F401
    import numpy  # noqa: F401
    import PIL  # noqa: F401
    HAVE_DEPS = True
except ImportError:
    HAVE_DEPS = False

STANDALONE_SCRIPT = r"""
import sys

from gameright.core import definitions as core_definitions
from gameright.core.registry import Registry
from gameright.img import definitions

assert "wdbtools" not in sys.modules, "gameright-img imported wdbtools at import time"

registry = Registry()
core_definitions.register(registry)
definitions.register(registry)
ids = sorted(c.id for c in registry.commands())
assert ids == [
    "doc changelog", "doc mcp", "doc mcp-verify", "doc routes", "doc skills", "flow about", "flow check",
    "flow gather", "flow implement", "flow prove", "flow review", "flow steps",
    "flow understand", "img about", "img compare", "img info", "img key",
    "img matte", "img remap", "prove deps", "setup about", "setup ci", "setup install-check", "setup proof", "setup starter", "status about", "status active-check", "status bullets-gather", "status claim", "status claims-check", "status closure-sweep", "status decisions-check", "status dispatch", "status dispatch-check", "status friction-scrape", "status gates-check", "status gauges-check", "status lag-check", "status landing-check", "status mechanism-check", "status orient", "status packet", "status pr-sweep", "status pr-verify", "status receipts-check", "status receipts-draft", "status report", "status rows-check", "status scripture-check", "status signal", "status verify-check", "sweep about", "sweep surface",
    "watch about", "watch label-check", "watch list", "watch queue", "watch reconcile", "watch reconcile-act", "watch register",
    "watch serve", "watch unregister", "watch verdict",
], ids

# Every handler in the partial registry resolves from core + this
# package alone.
import importlib

for command in registry.commands():
    module_name, _, attr = command.handler.partition(":")
    handler = getattr(importlib.import_module(module_name), attr)
    assert callable(handler), command.handler

print("STANDALONE OK")
"""


class PackageLayout(unittest.TestCase):
    def test_package_files_exist(self):
        for rel in ("pyproject.toml", "README.md", "src/gameright/img/__init__.py"):
            self.assertTrue((PKG / rel).is_file(), rel)
        for mod in MODULES:
            self.assertTrue((PKG / "src" / "gameright" / "img" / f"{mod}.py").is_file(), mod)

    def test_namespace_package_has_no_init(self):
        # gameright is a PEP 420 namespace so toolsets can install
        # side by side under it; only gameright.img is a package.
        self.assertFalse((PKG / "src" / "gameright" / "__init__.py").exists())

    def test_pyproject_declares_the_entry_point_core_and_library_deps(self):
        data = tomllib.loads((PKG / "pyproject.toml").read_text(encoding="utf-8"))
        self.assertEqual(data["project"]["name"], "gameright-img")
        # The unified version line: this package's version is whatever
        # the root's is (agreement across every version file is the
        # lockstep test in core's suite).
        root_version = tomllib.loads(
            (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        )["project"]["version"]
        self.assertEqual(data["project"]["version"], root_version)
        self.assertEqual(
            data["project"]["dependencies"],
            ["gameright-core", "Pillow>=10", "numpy>=1.24",
             "opencv-python-headless>=4.8"],
        )
        entry_points = data["project"]["entry-points"]["gameright.commands"]
        self.assertEqual(entry_points, {"img": "gameright.img.definitions:register"})

    def test_the_old_imglib_dist_is_gone(self):
        # The fold is real: no separate imglib distribution remains.
        self.assertFalse((ROOT / "packages" / "imglib").exists())


class FoldedLibraryLayout(unittest.TestCase):
    def test_library_files_exist_beside_the_surface(self):
        self.assertTrue((PKG / "src" / "imglib" / "__init__.py").is_file())
        for mod in IMGLIB_MODULES:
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


class StandaloneImg(unittest.TestCase):
    def test_img_toolset_runs_without_wdbtools(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run(
                [sys.executable, "-c", STANDALONE_SCRIPT],
                env={
                    "PYTHONPATH": f"{PKG / 'src'}:{CORE / 'src'}",
                    "PATH": "/usr/bin:/bin",
                },
                cwd=tmp,
                capture_output=True,
                text=True,
                timeout=60,
            )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("STANDALONE OK", result.stdout)


@unittest.skipUnless(HAVE_DEPS, "imglib dependencies (numpy, Pillow, OpenCV) not installed")
class FoldedLibraryBehaviour(unittest.TestCase):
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
