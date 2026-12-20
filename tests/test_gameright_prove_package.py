"""The extracted gameright-prove package (packages/gameright-prove).

Layout checks are stdlib-only and always run. The behavioural check
runs the prove toolset's generic half in a subprocess with only
gameright-prove and gameright-core on the path: the generic commands
must import and work without wdbtools — a toolset distribution stands
on core alone, never back on the root distribution it was extracted
from. (Its commands reach the registry only through the
``gameright.commands`` entry point — see gameright.prove.definitions
— never by core importing it.) The prove group's Godot half
(script-cap, the runtime gates, the godot-qa bridges) split out with
this half in step 4 and moved into the Godot toolset in step 5, so
unlike the doc and media extractions this one splits a module
instead of moving it: the checks below pin both halves of that seam.
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "packages" / "gameright-prove"
CORE = ROOT / "packages" / "gameright-core"
MODULES = (
    "__init__", "definitions", "prove",
    # The check families prove.py split into (issue #307): one
    # module per check family, prove.py the thin composition.
    "baselines", "docssize", "filecap", "loadgraph", "contracts",
    "catalogs", "selftests", "ruleset", "diffprove",
    "captioncorr", "captionparse", "affected", "affectedmap", "affectedrun",
)

STANDALONE_SCRIPT = r"""
import sys
import tempfile
from pathlib import Path

from gameright.core import definitions as core_definitions
from gameright.core.registry import Registry
from gameright.prove import definitions, prove

assert "wdbtools" not in sys.modules, "gameright-prove imported wdbtools at import time"

registry = Registry()
core_definitions.register(registry)
definitions.register(registry)
ids = sorted(c.id for c in registry.commands())
assert ids == [
    "doc changelog", "doc mcp", "doc mcp-providers", "doc mcp-verify", "doc routes", "doc skills", "flow about", "flow check",
    "flow gather", "flow implement", "flow prove", "flow review", "flow steps",
    "flow understand", "prove about", "prove affected-tests", "prove baselines", "prove caption-correspondence", "prove cases", "prove catalogs",
    "prove contracts", "prove coverage", "prove deps", "prove docs-size",
    "prove facade-graph", "prove file-cap", "prove floor-check", "prove load-graph", "prove message-scan",
    "prove prove",  "prove re-gate",  "prove selftests",  "prove triage",  "setup about",  "setup ci",  "setup generate",  "setup hooks",  "setup install-check",  "setup merge-driver",  "setup proof",  "setup starter",  "setup verify",  "setup warm-venv",  "slice about",  "slice adjust",  "slice expand",  "slice open",  "slice plan",  "slice start",  "status about",
    "status active-check",  "status bot-status",  "status bullets-gather",  "status claim",  "status claims-check",  "status claims-event",  "status claims-sweep",  "status closure-sweep",
    "status cluster-report",  "status decisions-check",  "status dispatch",  "status dispatch-check",  "status figures-check",  "status friction-scrape",  "status gate-check", "status gates-check",  "status gauges-check",
    "status generate",  "status issue-event",  "status issue-route",  "status issue-sort",  "status lag-check",  "status landing-check",  "status landing-receipt",  "status mechanism-check",
    "status orient",  "status packet",  "status populate",  "status pr-sweep",  "status pr-verify",  "status receipts-check",  "status receipts-draft",  "status record-append",  "status report",  "status rows-check",
    "status scripture-check",  "status seat-span",  "status seat-table",  "status signal",  "status source-check",  "status verify-check",  "sweep about",  "sweep read-back",  "sweep retire-act",  "sweep retire-restore",  "sweep retire-verify",  "sweep stale",  "sweep surface",

    "watch about", "watch label-check", "watch list", "watch queue", "watch reconcile", "watch reconcile-act", "watch register",
    "watch serve", "watch unregister", "watch verdict",
], ids

# The contract check passes over the partial registry: every handler
# here resolves from core + this package alone.
found = prove.contracts_check(registry)
assert found.status == "PASS", found.lines

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root / "design").mkdir()
    (root / "design" / "big.md").write_text("x" * 9_000, encoding="utf-8")
    found = prove.docs_size(root)
    assert found.fields["over"] == 1, found.fields

# The umbrella's Godot seam, both directions. Since step 5 the
# toolset exists and is installed alongside in the full test
# environment, so the seam resolves to the real functions...
assert prove._godot_tool("gameright.godot.prove", "script_cap") is not None
assert prove._godot_tool("gameright.godot.gates", "gd_load") is not None
# ...and with the toolset's modules blocked (a prove+core-only
# install), the same seam degrades to None, never a crash.
for name in ("gameright.godot", "gameright.godot.prove", "gameright.godot.gates"):
    sys.modules[name] = None
assert prove._godot_tool("gameright.godot.prove", "script_cap") is None
assert prove._godot_tool("gameright.godot.gates", "gd_load") is None

print("STANDALONE OK")
"""


class PackageLayout(unittest.TestCase):
    def test_package_files_exist(self):
        for rel in ("pyproject.toml", "README.md", "src/gameright/prove/__init__.py"):
            self.assertTrue((PKG / rel).is_file(), rel)
        for mod in MODULES:
            self.assertTrue((PKG / "src" / "gameright" / "prove" / f"{mod}.py").is_file(), mod)

    def test_namespace_package_has_no_init(self):
        # gameright is a PEP 420 namespace so toolsets can install
        # side by side under it; only gameright.prove is a package.
        self.assertFalse((PKG / "src" / "gameright" / "__init__.py").exists())

    def test_pyproject_declares_the_entry_point_and_core_dep(self):
        data = tomllib.loads((PKG / "pyproject.toml").read_text(encoding="utf-8"))
        self.assertEqual(data["project"]["name"], "gameright-prove")
        # The unified version line: this package's version is whatever
        # the root's is (agreement across every version file is the
        # lockstep test in core's suite).
        root_version = tomllib.loads(
            (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        )["project"]["version"]
        self.assertEqual(data["project"]["version"], root_version)
        self.assertEqual(data["project"]["dependencies"], ["gameright-core"])
        entry_points = data["project"]["entry-points"]["gameright.commands"]
        self.assertEqual(entry_points, {"prove": "gameright.prove.definitions:register"})

    def test_prove_module_split_at_the_seam(self):
        src = PKG / "src" / "gameright" / "prove"
        umbrella = (src / "prove.py").read_text(encoding="utf-8")
        # The whole generic half: since issue #307 each check family
        # lives in its own module and prove.py is the thin
        # composition that re-exports them, so the seam is read over
        # the prove toolset's modules together (MODULES above — the
        # status group's botstatus/clusterreport modules share the
        # package but are not the prove toolset), with each check's
        # def pinned to its family's module.
        generic = "\n".join(
            (src / f"{mod}.py").read_text(encoding="utf-8") for mod in MODULES
        )
        godot_pkg = ROOT / "packages" / "gameright-godot"
        godot = (godot_pkg / "src" / "gameright" / "godot" / "prove.py").read_text(encoding="utf-8")
        homes = {
            "contracts_check": "contracts",
            "catalogs_check": "catalogs",
            "docs_size": "docssize",
            "load_graph": "loadgraph",
            "selftests_run": "selftests",
            "prove_diff": "diffprove",
        }
        for name, module in homes.items():
            family = (src / f"{module}.py").read_text(encoding="utf-8")
            self.assertIn(f"def {name}", family, name)
            self.assertIn(name, umbrella, name)
            self.assertNotIn(f"def {name}", godot, name)
        for name in ("script_cap(", "dupes_check", "unused_check"):
            self.assertIn(f"def {name}", godot, name)
            self.assertNotIn(f"def {name}", generic, name)
        godot_defs = (
            godot_pkg / "src" / "gameright" / "godot" / "definitions" / "prove.py"
        ).read_text(encoding="utf-8")
        self.assertIn('handler="gameright.godot.prove:script_cap_cmd"', godot_defs)
        self.assertNotIn('name="contracts"', godot_defs)
        self.assertNotIn('name="prove"', godot_defs)
        # The Godot half moved, not copied: no prove module remains
        # in the root distribution.
        self.assertFalse((ROOT / "src" / "wdbtools" / "prove.py").exists())
        self.assertFalse((ROOT / "src" / "wdbtools" / "definitions" / "prove.py").exists())


class StandaloneProve(unittest.TestCase):
    def test_prove_toolset_runs_without_wdbtools(self):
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
