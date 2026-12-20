"""The extracted gameright-godot-shot package (packages/gameright-godot-shot).

Layout checks are stdlib-only and always run. The behavioural checks
run the shot toolset in a subprocess with only gameright-godot-shot
and its declared foundation (gameright-core) on the path: the shot
commands must import and work without wdbtools — a toolset
distribution stands on its declared dependencies alone, never back
on the root distribution it was extracted from. (Its commands reach
the registry only through the ``gameright.commands`` entry point —
see gameright.godot_shot.definitions — never by core importing it.)

The package also carries the group's own stdlib PNG codec
(``gameright.godot_shot.pngimg``): the probe below proves the codec
stands alone and never reaches for imglib — the shot group's
deliberate duplication, kept by the step-4 img split and by this
extraction.
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "packages" / "gameright-godot-shot"
CORE = ROOT / "packages" / "gameright-core"
PROVE = ROOT / "packages" / "gameright-prove"
MODULES = (
    "__init__", "definitions", "definitions_record", "protocol", "driver", "flows",
    "record", "timeline", "timeline_data", "images", "imgops", "parse", "pngimg",
    "campaign", "campaign_data",
)

STANDALONE_SCRIPT = r"""
import sys

from gameright.core import definitions as core_definitions
from gameright.core.registry import Registry
from gameright.godot_shot import definitions as shot_definitions
from gameright.prove.prove import contracts_check

assert "wdbtools" not in sys.modules, "gameright-godot-shot imported wdbtools at import time"

registry = Registry()
core_definitions.register(registry)
shot_definitions.register(registry)
ids = sorted(c.id for c in registry.commands())
assert ids == [
    "doc changelog", "doc mcp", "doc mcp-providers", "doc mcp-verify", "doc routes", "doc skills", "flow about", "flow check",
    "flow gather", "flow implement", "flow prove", "flow review", "flow steps",
    "flow understand", "prove deps", "setup about", "setup ci", "setup generate", "setup hooks", "setup install-check", "setup merge-driver", "setup proof", "setup starter",
    "setup verify",  "setup warm-venv",
    "shot about", "shot bake-check", "shot campaign", "shot capture", "shot crop",
    "shot diff", "shot flow", "shot flows", "shot fullmap",
    "shot gaps", "shot inspect", "shot movie", "shot ocr",
    "shot protocol-emit", "shot review", "shot show", "shot textsize",
    "shot timeline",
    "shot tutorial",  "shot zoom",  "slice about",  "slice adjust",  "slice expand",  "slice open",  "slice plan",  "slice start",  "status about",  "status active-check",  "status bullets-gather",  "status claim",  "status claims-check",  "status claims-event",  "status claims-sweep",
    "status closure-sweep",  "status decisions-check",  "status dispatch",  "status dispatch-check",  "status figures-check",  "status friction-scrape",  "status gate-check", "status gates-check",  "status gauges-check",
    "status generate",  "status issue-event",  "status issue-route",  "status issue-sort",  "status lag-check",  "status landing-check",  "status landing-receipt",  "status mechanism-check",
    "status orient",  "status packet",  "status populate",  "status pr-sweep",  "status pr-verify",  "status receipts-check",  "status receipts-draft",  "status record-append",  "status report",  "status rows-check",
    "status scripture-check",  "status seat-span",  "status seat-table",  "status signal",  "status source-check",  "status verify-check",  "sweep about",  "sweep read-back",  "sweep retire-act",  "sweep retire-restore",  "sweep retire-verify",  "sweep stale",  "sweep surface",

    "watch about", "watch label-check", "watch list", "watch queue", "watch reconcile", "watch reconcile-act", "watch register",
    "watch serve", "watch unregister", "watch verdict",
], ids

# The contract check passes over the partial registry: every handler
# here resolves from core + this package alone.
found = contracts_check(registry)
assert found.status == "PASS", found.lines

print("STANDALONE OK")
"""

CODEC_PROBE = r"""
import sys
import tempfile
from pathlib import Path

from gameright.godot_shot import pngimg

assert "wdbtools" not in sys.modules, "wdbtools leaked into the codec"
assert "imglib" not in sys.modules, "the codec reached for imglib"
assert "gameright.core" not in sys.modules, "the registry leaked into the codec"
assert "gameright.godot_shot.driver" not in sys.modules, "the toolset leaked into the codec"

with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "probe.png"
    pngimg.write(path, pngimg.Image(2, 2, bytes((10, 20, 30, 255)) * 4))
    assert pngimg.png_size(path) == (2, 2)

print("CODEC OK")
"""


class PackageLayout(unittest.TestCase):
    def test_package_files_exist(self):
        for rel in ("pyproject.toml", "README.md", "src/gameright/godot_shot/__init__.py"):
            self.assertTrue((PKG / rel).is_file(), rel)
        for mod in MODULES:
            self.assertTrue((PKG / "src" / "gameright" / "godot_shot" / f"{mod}.py").is_file(), mod)
        for rel in ("tests/test_shot.py", "tests/test_shot2.py",
                    "tests/test_shot3.py", "tests/test_timeline_cli.py",
                    "tests/test_timeline_stage.py", "tests/test_campaign.py"):
            self.assertTrue((PKG / rel).is_file(), rel)

    def test_namespace_package_has_no_init(self):
        # gameright is a PEP 420 namespace so toolsets can install
        # side by side under it; only gameright.godot_shot is a package.
        self.assertFalse((PKG / "src" / "gameright" / "__init__.py").exists())

    def test_pyproject_declares_the_entry_point_and_deps(self):
        data = tomllib.loads((PKG / "pyproject.toml").read_text(encoding="utf-8"))
        self.assertEqual(data["project"]["name"], "gameright-godot-shot")
        # The unified version line: this package's version is whatever
        # the root's is (agreement across every version file is the
        # lockstep test in core's suite).
        root_version = tomllib.loads(
            (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        )["project"]["version"]
        self.assertEqual(data["project"]["version"], root_version)
        self.assertEqual(data["project"]["dependencies"], ["gameright-core"])
        # The one cross-toolset reach (shot movie's encode, through
        # gameright-media's clip module) is declared as the optional
        # `movie` extra, never a hard dependency (issue #209): the
        # group stands on core alone, and the extra is what a
        # standalone install adds to complete the feature.
        self.assertEqual(
            data["project"]["optional-dependencies"],
            {"movie": ["gameright-media"]},
        )
        entry_points = data["project"]["entry-points"]["gameright.commands"]
        self.assertEqual(
            entry_points,
            {"shot": "gameright.godot_shot.definitions:register"},
        )

    def test_modules_moved_not_copied(self):
        for rel in ("shot.py", "pngimg.py"):
            self.assertFalse(
                (ROOT / "src" / "wdbtools" / rel).exists(),
                f"src/wdbtools/{rel} still exists — move, don't copy",
            )
        self.assertFalse(
            (ROOT / "src" / "wdbtools" / "definitions" / "shot.py").exists(),
            "src/wdbtools/definitions/shot.py still exists — move, don't copy",
        )

    def test_root_no_longer_registers_shot(self):
        data = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        # Since issue #98 the root distribution is a pure metapackage
        # and registers no providers at all.
        entry_points = (
            data["project"].get("entry-points", {}).get("gameright.commands", {})
        )
        self.assertEqual(entry_points, {})
        self.assertIn(
            f"gameright-godot-shot=={data['project']['version']}",
            data["project"]["dependencies"],
        )

    def test_no_old_protocol_spelling_left_in_the_package(self):
        # The rename is complete or it is not done: no live source or
        # test in this package may carry the old --wdb-shot-* family
        # or its --wdb-dpr outlier. (The README names the old spelling
        # on purpose — it documents the rename — so it is not scanned.)
        for base in (PKG / "src", PKG / "tests"):
            for path in sorted(base.rglob("*.py")):
                text = path.read_text(encoding="utf-8")
                self.assertNotIn("wdb-shot", text, str(path))
                self.assertNotIn("--wdb-dpr", text, str(path))
                self.assertNotIn("wdbtools", text, str(path))


class StandaloneShot(unittest.TestCase):
    def test_shot_toolset_runs_without_wdbtools(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run(
                [sys.executable, "-c", STANDALONE_SCRIPT],
                env={
                    "PYTHONPATH": ":".join(
                        str(p / "src") for p in (PKG, CORE, PROVE)
                    ),
                    "PATH": "/usr/bin:/bin",
                },
                cwd=tmp,
                capture_output=True,
                text=True,
                timeout=60,
            )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("STANDALONE OK", result.stdout)

    def test_codec_stands_alone(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run(
                [sys.executable, "-c", CODEC_PROBE],
                env={
                    "PYTHONPATH": str(PKG / "src"),
                    "PATH": "/usr/bin:/bin",
                },
                cwd=tmp,
                capture_output=True,
                text=True,
                timeout=60,
            )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("CODEC OK", result.stdout)


if __name__ == "__main__":
    unittest.main()
