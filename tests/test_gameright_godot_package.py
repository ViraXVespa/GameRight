"""The extracted gameright-godot package (packages/gameright-godot).

Layout checks are stdlib-only and always run. The behavioural checks
run the Godot toolset in a subprocess with only gameright-godot and
its declared foundations (core, doc, prove) on the path: the Godot
commands must import and work without wdbtools — a toolset
distribution stands on its declared dependencies alone, never back
on the root distribution it was extracted from. (Its commands reach
the registry only through the ``gameright.commands`` entry points —
see gameright.godot.definitions — never by core importing it.)

The package also carries the folded godot_qa kit (step 5: the
formerly standalone ``packages/godot-qa`` dist folded into this one,
the ``godot_qa`` import name kept). The kit checks below are the old
godot-qa bridge test's, moved with the kit: layout, the checker
registry, the deps declaration, and the prove bridges' plain-words
degradation when the kit is not importable.
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "packages" / "gameright-godot"
CORE = ROOT / "packages" / "gameright-core"
DOC = ROOT / "packages" / "gameright-doc"
PROVE = ROOT / "packages" / "gameright-prove"
MODULES = ("__init__", "gates", "prove", "look", "lint", "ship")
GODOT_QA_MODULES = (
    "__init__", "__main__", "checkers", "cli", "dupes", "dupes_clone",
    "dupes_gate", "graph", "model", "unused",
)

sys.path.insert(0, str(PKG / "src"))
sys.path.insert(0, str(CORE / "src"))

from gameright.godot import prove  # noqa: E402

STANDALONE_SCRIPT = r"""
import sys

from gameright.core import definitions as core_definitions
from gameright.core.registry import Registry
from gameright.godot.definitions import lint as lint_definitions
from gameright.godot.definitions import look as look_definitions
from gameright.godot.definitions import prove as prove_definitions
from gameright.godot.definitions import ship as ship_definitions
from gameright.prove.prove import contracts_check

assert "wdbtools" not in sys.modules, "gameright-godot imported wdbtools at import time"

registry = Registry()
core_definitions.register(registry)
look_definitions.register(registry)
prove_definitions.register(registry)
lint_definitions.register(registry)
ship_definitions.register(registry)
ids = sorted(c.id for c in registry.commands())
assert ids == [
    "doc changelog", "doc mcp", "doc mcp-providers", "doc mcp-verify", "doc routes", "doc skills", "flow about", "flow check",
    "flow gather", "flow implement", "flow prove", "flow review", "flow steps",
    "flow understand",
    "lint about", "lint blanks", "lint move", "lint requal", "lint split",
    "look facade", "look scenes", "look scripts",
    "prove build", "prove deps", "prove dupes", "prove extract", "prove format", "prove gd-load",
    "prove import", "prove script-cap", "prove smoke", "prove style", "prove unused",
    "prove warnscan", "setup about", "setup ci", "setup generate", "setup hooks", "setup install-check", "setup merge-driver", "setup proof", "setup starter",
    "setup verify",  "setup warm-venv",
    "ship about", "ship check", "ship export", "ship mips",
    "ship notes",  "ship postexport",  "slice about",  "slice adjust",  "slice expand",  "slice open",  "slice plan",  "slice start",  "status about",  "status active-check",  "status bullets-gather",  "status claim",  "status claims-check",  "status claims-event",  "status claims-sweep",
    "status closure-sweep",  "status decisions-check",  "status dispatch",  "status dispatch-check",  "status figures-check",  "status friction-scrape",  "status gate-check", "status gates-check",  "status gauges-check",
    "status generate",  "status issue-event",  "status issue-route",  "status issue-sort",  "status lag-check",  "status landing-check",  "status landing-receipt",  "status mechanism-check",
    "status orient",  "status packet",  "status populate",  "status pr-sweep",  "status pr-verify",  "status receipts-check",  "status receipts-draft",  "status record-append",  "status report",  "status rows-check",
    "status scripture-check",  "status seat-span",  "status seat-table",  "status signal",  "status source-check",  "status verify-check",  "sweep about",  "sweep read-back",  "sweep retire-act",  "sweep retire-restore",  "sweep retire-verify",  "sweep stale",  "sweep surface",

    "watch about", "watch label-check", "watch list", "watch queue", "watch reconcile", "watch reconcile-act", "watch register",
    "watch serve", "watch unregister", "watch verdict",
], ids

# The contract check passes over the partial registry: every handler
# here resolves from core + this package's declared foundations alone.
found = contracts_check(registry)
assert found.status == "PASS", found.lines

print("STANDALONE OK")
"""

KIT_PROBE = r"""
import sys

import godot_qa
from godot_qa import checkers

assert "wdbtools" not in sys.modules, "wdbtools leaked into the kit"
assert "gameright.godot" not in sys.modules, "the toolset leaked into the kit"
assert "gameright.core" not in sys.modules, "the registry leaked into the kit"
assert checkers.names() == ["dupes", "unused"], checkers.names()

print("KIT OK")
"""


class PackageLayout(unittest.TestCase):
    def test_package_files_exist(self):
        for rel in ("pyproject.toml", "README.md", "src/gameright/godot/__init__.py"):
            self.assertTrue((PKG / rel).is_file(), rel)
        for mod in MODULES:
            self.assertTrue((PKG / "src" / "gameright" / "godot" / f"{mod}.py").is_file(), mod)
        for mod in ("__init__", "look", "prove", "lint", "ship"):
            self.assertTrue(
                (PKG / "src" / "gameright" / "godot" / "definitions" / f"{mod}.py").is_file(),
                mod,
            )

    def test_namespace_package_has_no_init(self):
        # gameright is a PEP 420 namespace so toolsets can install
        # side by side under it; only gameright.godot is a package.
        self.assertFalse((PKG / "src" / "gameright" / "__init__.py").exists())

    def test_pyproject_declares_the_entry_points_and_deps(self):
        data = tomllib.loads((PKG / "pyproject.toml").read_text(encoding="utf-8"))
        self.assertEqual(data["project"]["name"], "gameright-godot")
        # The unified version line: this package's version is whatever
        # the root's is (agreement across every version file is the
        # lockstep test in core's suite).
        root_version = tomllib.loads(
            (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        )["project"]["version"]
        self.assertEqual(data["project"]["version"], root_version)
        self.assertEqual(
            data["project"]["dependencies"],
            ["gameright-core", "gameright-doc", "gameright-prove"],
        )
        entry_points = data["project"]["entry-points"]["gameright.commands"]
        self.assertEqual(
            entry_points,
            {
                "look-godot": "gameright.godot.definitions.look:register",
                "prove-godot": "gameright.godot.definitions.prove:register",
                "lint": "gameright.godot.definitions.lint:register",
                "ship": "gameright.godot.definitions.ship:register",
            },
        )
        # The folded kit keeps its standalone console script.
        self.assertEqual(data["project"]["scripts"], {"godot-qa": "godot_qa.cli:main"})

    def test_modules_moved_not_copied(self):
        for mod in ("gates", "prove", "look", "lint", "ship"):
            self.assertFalse(
                (ROOT / "src" / "wdbtools" / f"{mod}.py").exists(),
                f"src/wdbtools/{mod}.py still exists — move, don't copy",
            )
            self.assertFalse(
                (ROOT / "src" / "wdbtools" / "definitions" / f"{mod}.py").exists(),
                f"src/wdbtools/definitions/{mod}.py still exists — move, don't copy",
            )

    def test_root_registers_no_providers(self):
        # Since issue #98 the root distribution is a pure metapackage:
        # it registers nothing at all — ship, the last group it carried
        # itself, registers from gameright-godot like everything else.
        data = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        entry_points = (
            data["project"].get("entry-points", {}).get("gameright.commands", {})
        )
        self.assertEqual(entry_points, {})
        self.assertIn(
            f"gameright-godot=={data['project']['version']}",
            data["project"]["dependencies"],
        )


class StandaloneGodot(unittest.TestCase):
    def test_godot_toolset_runs_without_wdbtools(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run(
                [sys.executable, "-c", STANDALONE_SCRIPT],
                env={
                    "PYTHONPATH": ":".join(
                        str(p / "src") for p in (PKG, CORE, DOC, PROVE)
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


class KitLayout(unittest.TestCase):
    def test_kit_files_exist_and_the_old_dist_is_gone(self):
        for mod in GODOT_QA_MODULES:
            self.assertTrue((PKG / "src" / "godot_qa" / f"{mod}.py").is_file(), mod)
        for rel in ("tests/test_checkers.py", "tests/test_dupes.py",
                    "tests/test_unused.py", "tests/test_standalone.py"):
            self.assertTrue((PKG / rel).is_file(), rel)
        self.assertFalse(
            (ROOT / "packages" / "godot-qa").exists(),
            "packages/godot-qa still exists — fold, don't copy",
        )

    def test_deps_toml_declares_the_kit(self):
        # Per-toolset manifests (issue #96): the kit is declared in
        # the Godot toolset's own manifest, bundled in its package.
        text = (
            PKG / "src" / "gameright" / "godot" / "data" / "deps.toml"
        ).read_text(encoding="utf-8")
        self.assertIn("[godot-qa]", text)
        self.assertIn('module = "godot_qa"', text)
        self.assertIn("gameright-godot", text)

    def test_kit_imports_without_the_toolset(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run(
                [sys.executable, "-c", KIT_PROBE],
                env={"PYTHONPATH": str(PKG / "src"), "PATH": "/usr/bin:/bin"},
                cwd=tmp,
                capture_output=True,
                text=True,
                timeout=60,
            )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("KIT OK", result.stdout)


class KitRegistry(unittest.TestCase):
    def test_two_checkers(self):
        from godot_qa import checkers

        self.assertEqual(checkers.names(), ["dupes", "unused"])
        with self.assertRaises(KeyError):
            checkers.get("nope")


class ProveSurface(unittest.TestCase):
    def _tree(self) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        (root / "scripts").mkdir(parents=True)
        body = "extends Node\n\nfunc shared():\n\tvar a = 1\n\tvar b = 2\n\tvar c = 3\n\tvar d = 4\n\treturn a + b + c + d\n"
        (root / "scripts" / "a.gd").write_text(body, encoding="utf-8")
        (root / "scripts" / "b.gd").write_text(body, encoding="utf-8")
        return root

    def test_dupes_check_runs(self):
        found = prove.dupes_check(self._tree())
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["exact"], 1)

    def test_unused_check_runs(self):
        found = prove.unused_check(self._tree())
        self.assertEqual(found.status, "PASS")
        self.assertIn("orphan_file", found.fields)

    def test_missing_kit_degrades(self):
        # A None in sys.modules makes `import godot_qa` raise
        # ImportError: the builders must answer INFO, not raise.
        with mock.patch.dict(sys.modules, {"godot_qa": None}):
            found = prove.dupes_check(self._tree())
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields.get("godot_qa"), "missing")
        # The remedy names the published distribution: the note is
        # printed for users who installed from PyPI, who have no
        # repo checkout to install from (issue #116).
        self.assertIn(
            "python3 -m pip install gameright-godot", found.lines[1]
        )
        self.assertNotIn("./packages", found.lines[1])


if __name__ == "__main__":
    unittest.main()
