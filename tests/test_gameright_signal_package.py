"""The extracted gameright-signal package (packages/gameright-signal).

Layout checks are stdlib-only and always run. The behavioural check
runs the signal toolset in a subprocess with only gameright-signal
and its declared foundation (gameright-core) on the path: the signal
commands must import and work without wdbtools — a toolset
distribution stands on its declared dependencies alone, never back
on the root distribution it was extracted from. (Its commands reach
the registry only through the ``gameright.commands`` entry point —
see gameright.signal.definitions — never by core importing it: the
module is excludable, and core standing without it is the property
this package's whole design turns on.)

The probe also exercises the journal, not just the registry: an
event appended through the package's own envelope and store comes
back on a read, and the hash chain verifies — the module working,
not merely importing.
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "packages" / "gameright-signal"
CORE = ROOT / "packages" / "gameright-core"
MODULES = (
    "__init__", "adapters", "capturecards", "capturefetch",
    "capturereview", "captureshoot",
    "census", "commands", "conventions",
    "definitions", "envelope", "finish", "github_live",
    "github_webhook", "githubadapter", "journal", "journal_jsonl",
    "metrics", "publish", "questions", "queue_adapter",
    "queue_model", "queue_source", "reconciler", "router", "setup",
    "sources", "sources_live", "staffing", "tokens",
)
TEST_FILES = (
    "tests/test_census.py", "tests/test_cli_dispatch.py",
    "tests/test_conventions.py", "tests/test_envelope.py",
    "tests/test_feed_route.py", "tests/test_flags_adapter.py",
    "tests/test_githubadapter_live.py",
    "tests/test_githubadapter_poll.py",
    "tests/test_githubadapter_webhook.py",
    "tests/test_handover_drill.py", "tests/test_journal.py",
    "tests/test_movement_suite.py", "tests/test_queue_adapter.py",
    "tests/test_reconciler.py", "tests/test_setup_publish.py",
    "tests/test_staffing.py",
)

STANDALONE_SCRIPT = r"""
import sys
import tempfile
from pathlib import Path

from gameright.core import definitions as core_definitions
from gameright.core.registry import Registry
from gameright.signal import definitions as signal_definitions
from gameright.signal.envelope import make_event
from gameright.signal.journal import SqliteJournal

assert "wdbtools" not in sys.modules, "gameright-signal imported wdbtools at import time"

registry = Registry()
core_definitions.register(registry)
signal_definitions.register(registry)
ids = sorted(c.id for c in registry.commands())
assert ids == [
    "doc changelog", "doc mcp", "doc mcp-providers", "doc mcp-verify", "doc routes", "doc skills", "flow about", "flow check",
    "flow gather", "flow implement", "flow prove", "flow review", "flow steps",
    "flow understand", "prove deps", "setup about", "setup ci", "setup generate", "setup hooks", "setup install-check", "setup merge-driver", "setup proof", "setup starter",
    "setup verify",  "setup warm-venv",
    "signal about", "signal board-reconcile", "signal capture-review", "signal census", "signal emit", "signal figcheck", "signal gpu-account", "signal handover", "signal metrics", "signal publish",
    "signal serve", "signal setup", "signal staffing", "signal tail", "signal token",
    "slice about", "slice adjust", "slice expand", "slice open", "slice plan", "slice start",
    "status about",  "status active-check",  "status bullets-gather",  "status claim",  "status claims-check",  "status claims-event",  "status claims-sweep",  "status closure-sweep",
    "status decisions-check",  "status dispatch",  "status dispatch-check",  "status figures-check",  "status friction-scrape",  "status gate-check", "status gates-check",  "status gauges-check",  "status generate",
    "status issue-event",  "status issue-route",  "status issue-sort",  "status lag-check",  "status landing-check",  "status landing-receipt",  "status mechanism-check",  "status orient",
    "status packet",  "status populate",  "status pr-sweep",  "status pr-verify",  "status receipts-check",  "status receipts-draft",  "status record-append",  "status report",  "status rows-check",  "status scripture-check",  "status seat-span",  "status seat-table",
    "status signal",  "status source-check",  "status verify-check",  "sweep about",  "sweep read-back",  "sweep retire-act",  "sweep retire-restore",  "sweep retire-verify",  "sweep stale",  "sweep surface",
    "watch about", "watch label-check", "watch list", "watch queue", "watch reconcile", "watch reconcile-act", "watch register",
    "watch serve", "watch unregister", "watch verdict",
], ids

# The journal works, not just imports: append one event through the
# package's own envelope and store, read it back, verify the chain.
with tempfile.TemporaryDirectory() as tmp:
    journal = SqliteJournal(Path(tmp) / "journal.db")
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
    result = journal.append(event)
    assert result.inserted, result
    assert journal.count() == 1
    back = journal.tail(1)
    assert back.events[0][1].source_key == "guard:probe:1", back
    assert journal.verify().ok
    journal.close()

print("STANDALONE OK")
"""


class PackageLayout(unittest.TestCase):
    def test_package_files_exist(self):
        for rel in ("pyproject.toml", "README.md", "LICENSE",
                    "src/gameright/signal/__init__.py"):
            self.assertTrue((PKG / rel).is_file(), rel)
        for mod in MODULES:
            self.assertTrue(
                (PKG / "src" / "gameright" / "signal" / f"{mod}.py").is_file(),
                mod,
            )
        for rel in TEST_FILES:
            self.assertTrue((PKG / rel).is_file(), rel)

    def test_namespace_package_has_no_init(self):
        # gameright is a PEP 420 namespace so toolsets can install
        # side by side under it; only gameright.signal is a package.
        self.assertFalse((PKG / "src" / "gameright" / "__init__.py").exists())

    def test_pyproject_declares_the_entry_point_and_deps(self):
        data = tomllib.loads((PKG / "pyproject.toml").read_text(encoding="utf-8"))
        self.assertEqual(data["project"]["name"], "gameright-signal")
        # The unified version line: this package's version is whatever
        # the root's is (agreement across every version file is the
        # lockstep test in core's suite).
        root_version = tomllib.loads(
            (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        )["project"]["version"]
        self.assertEqual(data["project"]["version"], root_version)
        # Core is the one hard dependency; the tzdata entry is the
        # Windows zoneinfo data package, marker-scoped to win32 —
        # the module's display-timezone read stands on it there.
        self.assertEqual(
            data["project"]["dependencies"],
            ["gameright-core", "tzdata; sys_platform == 'win32'"],
        )
        entry_points = data["project"]["entry-points"]["gameright.commands"]
        self.assertEqual(
            entry_points,
            {"signal": "gameright.signal.definitions:register"},
        )

    def test_root_no_longer_registers_signal(self):
        data = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        # Since issue #98 the root distribution is a pure metapackage
        # and registers no providers at all.
        entry_points = (
            data["project"].get("entry-points", {}).get("gameright.commands", {})
        )
        self.assertEqual(entry_points, {})
        self.assertIn(
            f"gameright-signal=={data['project']['version']}",
            data["project"]["dependencies"],
        )

    def test_core_never_imports_signal(self):
        # The module is excludable or it is not: no live source in
        # gameright-core may import gameright.signal — an install
        # without this distribution must leave core whole.
        core_src = CORE / "src" / "gameright" / "core"
        for path in sorted(core_src.rglob("*.py")):
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("gameright.signal", text, str(path))
            self.assertNotIn("gameright_signal", text, str(path))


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
