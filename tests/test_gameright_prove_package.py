"""The extracted gameright-prove package (packages/gameright-prove).

The behavioural check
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
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "packages" / "gameright-prove"
CORE = ROOT / "packages" / "gameright-core"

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
    "doc changelog", "doc mcp", "doc mcp-fresh", "doc mcp-providers", "doc mcp-verify", "doc routes", "doc skills", "flow about", "flow check",
    "flow gather", "flow implement", "flow prove", "flow review", "flow steps",
    "flow understand", "prove about", "prove affected-tests", "prove baselines", "prove caption-correspondence", "prove cases", "prove catalogs",
    "prove classify", "prove conditional-deps", "prove contracts", "prove coverage", "prove deps", "prove docs-size",
    "prove facade-graph", "prove file-cap", "prove floor-check", "prove load-audit", "prove load-graph", "prove mcp-parity", "prove message-scan",
    "prove prove",  "prove re-gate",  "prove selftests",  "prove triage",  "prove word-ban",  "setup about",  "setup ci", "setup consolidate", "setup generate",  "setup hooks",  "setup install-check",  "setup merge-driver", "setup merge-render",  "setup pretool", "setup proof",  "setup starter",  "setup verify",  "slice about",  "slice adjust",  "slice commit",  "slice expand",  "slice gather-pick", "slice open",  "slice plan",  "slice py",  "slice references", "slice start",  "status about",
    "status active-check",  "status bot-status",  "status bullets-gather",  "status claim",  "status claims-check",  "status claims-event",  "status claims-sweep",  "status closure-sweep",
    "status cluster-report",  "status decisions-check",  "status dispatch",  "status dispatch-check",  "status figures-check",  "status friction-scrape",  "status gate-check", "status gates-check",  "status gauges-check",
    "status generate",  "status issue-event",  "status issue-route",  "status issue-sort",  "status lag-check",  "status landing-check",  "status landing-receipt",  "status mechanism-check",
    "status orient",  "status packet",  "status populate",  "status pr-sweep",  "status pr-verify",  "status receipts-check",  "status receipts-draft",  "status record-append",  "status report",  "status rows-check",
    "status scripture-check",  "status seat-span",  "status seat-table",  "status signal",  "status source-check",  "status verify-check",  "sweep about",  "sweep read-back",  "sweep retire-act",  "sweep retire-restore",  "sweep retire-verify",  "sweep stale",  "sweep surface",

    "watch about", "watch label-check", "watch land", "watch list", "watch queue", "watch reconcile", "watch reconcile-act", "watch reconcile-course", "watch register",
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
