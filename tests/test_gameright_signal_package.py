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

The probe also exercises the reference classifier, not just the
registry: the shape verdict names each reference's form, and no
journal opens from the package at all (GR #2037 archived the
stores; GR #2212 retired the read path — the domain layer on
PostgreSQL is the system's store) — the module working, not
merely importing.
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
from gameright.signal.journal import journal_backend_for

assert "wdbtools" not in sys.modules, "gameright-signal imported wdbtools at import time"

registry = Registry()
core_definitions.register(registry)
signal_definitions.register(registry)
ids = sorted(c.id for c in registry.commands())
for wanted in ("signal about", "doc changelog"):
    assert wanted in ids, ids

# The reference classifier works, not just imports (GR #2037,
# GR #2212): the envelope builds, the shape verdict names each
# reference's form, and the journal open itself is gone — the
# stores stand archived, the read path retired, and the domain
# layer is the store.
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
try:
    from gameright.signal.journal import open_journal
except ImportError:
    pass
else:
    raise AssertionError("open_journal stands in the package — the journal read path is retired")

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
