"""The extracted gameright-signal package (packages/gameright-signal).

The behavioural check
runs the signal toolset in a subprocess with only gameright-signal
and its declared foundation (gameright-core) on the path: the signal
commands must import and work without wdbtools — a toolset
distribution stands on its declared dependencies alone, never back
on the root distribution it was extracted from. (Its commands reach
the registry only through the ``gameright.commands`` entry point —
see gameright.signal.definitions — never by core importing it: the
module is excludable, and core standing without it is the property
this package's whole design turns on.)

The probe also exercises the journal dispatch, not just the
registry: the shape verdict names each reference's form, and the
open refuses every one in contract form (GR #2037 — the journal
stores stand archived and the domain layer on PostgreSQL is the
system's store) — the module working, not merely importing.
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "packages" / "gameright-signal"
CORE = ROOT / "packages" / "gameright-core"

STANDALONE_SCRIPT = r"""
import sys
import tempfile
from pathlib import Path

from gameright.core import definitions as core_definitions
from gameright.core.registry import Registry
from gameright.signal import definitions as signal_definitions
from gameright.signal.envelope import make_event
from gameright.signal.journal import journal_backend_for, open_journal

assert "wdbtools" not in sys.modules, "gameright-signal imported wdbtools at import time"

registry = Registry()
core_definitions.register(registry)
signal_definitions.register(registry)
ids = sorted(c.id for c in registry.commands())
assert ids == [
    "doc changelog", "doc mcp", "doc mcp-fresh", "doc mcp-providers", "doc mcp-verify", "doc routes", "doc skills", "flow about", "flow check",
    "flow gather", "flow implement", "flow prove", "flow review", "flow steps",
    "flow understand", "prove deps", "setup about", "setup ci", "setup consolidate", "setup generate", "setup hooks", "setup install-check", "setup merge-driver", "setup merge-render", "setup pretool", "setup proof", "setup starter",
    "setup verify",
    "signal about", "signal adapter", "signal adopt-schema", "signal assignment-record", "signal board-reconcile", "signal capture-review", "signal census", "signal emit", "signal figcheck", "signal gh-access", "signal gpu-account", "signal handover", "signal merge-regen", "signal metrics", "signal populate", "signal privacy", "signal publish",
    "signal queue-monitor", "signal queue-resources", "signal queue-run", "signal queue-status", "signal queue-submit", "signal queue-wait",
    "signal relay-answer", "signal relay-ask",
    "signal serve", "signal setup", "signal staffing", "signal tail", "signal token", "signal wake-script", "signal worktrees",
    "slice about", "slice adjust", "slice commit", "slice expand", "slice gather-pick", "slice open", "slice plan",  "slice py", "slice references", "slice start",
    "status about",  "status active-check",  "status bullets-gather",  "status claim",  "status claims-check",  "status claims-event",  "status claims-sweep",  "status closure-sweep",
    "status decisions-check",  "status dispatch",  "status dispatch-check",  "status figures-check",  "status friction-scrape",  "status gate-check", "status gates-check",  "status gauges-check",  "status generate",
    "status issue-event",  "status issue-route",  "status issue-sort",  "status lag-check",  "status landing-check",  "status landing-receipt",  "status mechanism-check",  "status orient",
    "status packet",  "status populate",  "status pr-sweep",  "status pr-verify",  "status receipts-check",  "status receipts-draft",  "status record-append",  "status report",  "status rows-check",  "status scripture-check",  "status seat-span",  "status seat-table",
    "status signal",  "status source-check",  "status verify-check",  "sweep about",  "sweep read-back",  "sweep retire-act",  "sweep retire-restore",  "sweep retire-verify",  "sweep stale",  "sweep surface",
    "watch about", "watch label-check", "watch land", "watch list", "watch queue", "watch reconcile", "watch reconcile-act", "watch reconcile-course", "watch register",
    "watch serve", "watch unregister", "watch verdict",
], ids

# The journal dispatch works, not just imports (GR #2037): the
# envelope builds, the shape verdict names each reference's form,
# and the open refuses every reference in contract form — the
# stores stand archived, and the domain layer is the store.
event = make_event(
    "issue.updated",
    occurred_at=2000.0,
    observed_at=2000.0,
    provenance="reported",
    source_key="guard:probe:1",
    source_record={"i": 1},
    ingress="guard",
    repo="ViraXVespa/GameRight",
    summary="guard probe",
)
assert event.dedupe_key.endswith("guard:probe:1"), event
assert journal_backend_for("postgres://u@h/db") == "postgres"
assert journal_backend_for("journal.db") == "sqlite"
assert journal_backend_for("journal.jsonl") == "jsonl"
for ref in ("postgres://u@h/db", "journal.db", "journal.jsonl"):
    try:
        open_journal(ref)
    except ValueError as exc:
        assert "archived" in str(exc), exc
    else:
        raise AssertionError(f"open_journal opened {ref!r}")

print("STANDALONE OK")
"""


class StandaloneSignal(unittest.TestCase):
    def test_signal_toolset_runs_without_wdbtools(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run(
                [sys.executable, "-c", STANDALONE_SCRIPT],
                env={
                    "PYTHONPATH": ":".join(
                        str(p / "src") for p in (PKG, CORE)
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


if __name__ == "__main__":
    unittest.main()
