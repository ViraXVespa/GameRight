"""The extracted gameright-media package (packages/gameright-media).

Layout checks are stdlib-only and always run. The behavioural check
runs the media toolset's modules in a subprocess with only
gameright-media and gameright-core on the path: the media group must
import and work without wdbtools — a toolset distribution stands on
core alone, never back on the root distribution it was extracted
from. (Its commands reach the registry only through the
``gameright.commands`` entry point — see gameright.media.definitions
— never by core importing it.)
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "packages" / "gameright-media"
CORE = ROOT / "packages" / "gameright-core"
MODULES = (
    "__init__", "book", "clip", "compose", "definitions", "definitions_book",
    "lettering", "panelbook", "panelbook_draw", "promo", "sfx", "track",
)
MOVED_FROM_WDBTOOLS = ("media_clip", "media_compose", "media_promo", "media_sfx", "media_track")

STANDALONE_SCRIPT = r"""
import sys

from gameright.core.registry import Registry
from gameright.media import book, clip, compose, definitions, lettering
from gameright.media import panelbook, panelbook_draw, promo, sfx, track

assert "wdbtools" not in sys.modules, "gameright-media imported wdbtools at import time"

registry = Registry()
definitions.register(registry)
ids = sorted(c.id for c in registry.commands())
assert ids == ["media about", "media animatic", "media audiocheck", "media book", "media capture-review-media", "media clip", "media composite", "media frames", "media freezescan", "media joincheck", "media letter", "media seqextract", "media sfx"], ids

assert len(sfx.sine(440, 0.1)) == 2205
assert len(sfx.noise(0.1, seed=0.0)) == 2205
assert set(track.JOINS) == {"fade", "cut", "dip", "whip"}

print("STANDALONE OK")
"""


class PackageLayout(unittest.TestCase):
    def test_package_files_exist(self):
        for rel in ("pyproject.toml", "README.md", "src/gameright/media/__init__.py"):
            self.assertTrue((PKG / rel).is_file(), rel)
        for mod in MODULES:
            self.assertTrue((PKG / "src" / "gameright" / "media" / f"{mod}.py").is_file(), mod)

    def test_namespace_package_has_no_init(self):
        # gameright is a PEP 420 namespace so toolsets can install
        # side by side under it; only gameright.media is a package.
        self.assertFalse((PKG / "src" / "gameright" / "__init__.py").exists())

    def test_pyproject_declares_the_entry_point_and_core_dep(self):
        data = tomllib.loads((PKG / "pyproject.toml").read_text(encoding="utf-8"))
        self.assertEqual(data["project"]["name"], "gameright-media")
        # The unified version line: this package's version is whatever
        # the root's is (agreement across every version file is the
        # lockstep test in core's suite).
        root_version = tomllib.loads(
            (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        )["project"]["version"]
        self.assertEqual(data["project"]["version"], root_version)
        self.assertEqual(
            data["project"]["dependencies"], ["gameright-core", "Pillow>=12.1"]
        )
        entry_points = data["project"]["entry-points"]["gameright.commands"]
        self.assertEqual(entry_points, {"media": "gameright.media.definitions:register"})

    def test_modules_moved_not_copied(self):
        for mod in MOVED_FROM_WDBTOOLS:
            self.assertFalse(
                (ROOT / "src" / "wdbtools" / f"{mod}.py").exists(),
                f"src/wdbtools/{mod}.py still exists — move, don't copy",
            )
        self.assertFalse(
            (ROOT / "src" / "wdbtools" / "definitions" / "media.py").exists(),
            "src/wdbtools/definitions/media.py still exists — move, don't copy",
        )


class StandaloneMedia(unittest.TestCase):
    def test_media_toolset_runs_without_wdbtools(self):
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


if __name__ == "__main__":
    unittest.main()
