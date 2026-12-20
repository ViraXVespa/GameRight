"""The extracted gameright-media package (packages/gameright-media).

The behavioural check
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
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "packages" / "gameright-media"
CORE = ROOT / "packages" / "gameright-core"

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
