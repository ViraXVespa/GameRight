"""The signal gate (issue #526): the resolution over a
registry read fresh (a WAITING gate refuses in plain
words and prints no signal text; a RELEASED gate with
its citation prints the signal carrying the citation;
an override exists only as the Author's word recorded
on the entry), the modes (shadow advises and passes
either way; binding makes the printed text the
signal), and the handler's path resolution (the
--registry override, the config's gates:/signal:
settings, the root default).

Fixture registries are written in the registry's own
shape, modelled on the live gates.md. No test touches
the live registry; the handler tests run over
temporary trees.
"""
import io
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import definitions, mcp, statussignal
from gameright.core.contract import Reporter
from gameright.core.registry import Context, Registry
from gameright.core.statussignal import run_signal

NOW = datetime(2026, 12, 13, 23, 0, 0, tzinfo=timezone.utc)

WAITING = """\
## G-1 · The trailer shoot
- **Held work:** the theoviralogy reveal trailer's shoot
  itself.
- **Gate:** the Author's certification of the current
  playback build.
- **Releases on:** her certification of the current
  playback build, recorded on this entry.
- **State:** WAITING — her verdicts on the playback
  rounds are still negative; certification outstanding.

## G-2 · The gift PR
- **Held work:** preparing and sending the adopted tree
  upstream.
- **Gate:** her explicit word at send time.
- **State:** WAITING — neither gate has released.
"""

RELEASED = """\
## G-1 · The finished thing
- **Held work:** the finished thing's send.
- **Gate:** the Author's word.
- **State:** RELEASED — her ruling, 2026-12-13, on #526.
"""

OVERRIDDEN = """\
## G-1 · The trailer shoot
- **Held work:** the reveal trailer's shoot itself.
- **Gate:** the Author's certification.
- **State:** WAITING — certification outstanding.
- **Override:** her word, 2026-12-13, on #526 — shoot
  this once despite the gate.
"""

UNCITED_OVERRIDE = """\
## G-1 · The trailer shoot
- **Held work:** the reveal trailer's shoot itself.
- **Gate:** the Author's certification.
- **State:** WAITING.
- **Override:** she said go, trust me.
"""

UNCITED_RELEASE = """\
## G-1 · The finished thing
- **Held work:** the finished thing's send.
- **Gate:** the Author's word.
- **State:** RELEASED — a desk reported it complete.
"""


def write_registry(root: Path, text: str, name="gates.md") -> Path:
    path = root / name
    path.write_text(text, encoding="utf-8")
    return path


def run(root, text, kind="shoot", work="trailer shoot", mode="binding"):
    path = write_registry(Path(root), text)
    return run_signal(path, kind, work, mode, now=NOW)


class ResolutionTests(unittest.TestCase):
    def test_a_waiting_gate_refuses_in_plain_words(self):
        with tempfile.TemporaryDirectory() as tmp:
            found, detail = run(tmp, WAITING)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["verdict"], "refused")
        self.assertEqual(found.fields["blocking"], 1)
        text = "\n".join(found.lines)
        self.assertIn("Signal refused", text)
        self.assertIn("G-1", text)
        self.assertIn("WAITING", text)
        # What releases it, in the entry's own words.
        self.assertIn("her certification of the current", text)
        # A refusal prints no signal text: no line a
        # relay could mistake for the signal itself.
        self.assertFalse(
            any(line.startswith("shoot signal") for line in found.lines)
        )

    def test_a_released_gate_prints_the_signal_with_its_citation(self):
        with tempfile.TemporaryDirectory() as tmp:
            found, _detail = run(
                tmp, RELEASED, kind="send", work="finished thing"
            )
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["verdict"], "signal")
        text = "\n".join(found.lines)
        self.assertIn("send signal — finished thing", text)
        self.assertIn("RELEASED", text)
        # The citation the signal stands on, carried.
        self.assertIn("2026-12-13", text)
        self.assertIn("#526", text)

    def test_no_matching_gate_passes_and_says_so(self):
        with tempfile.TemporaryDirectory() as tmp:
            found, _detail = run(
                tmp, WAITING, kind="publish", work="the weekly digest"
            )
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["matched"], 0)
        text = "\n".join(found.lines)
        self.assertIn("No gate in the registry names this work", text)

    def test_matching_reads_the_held_work_too(self):
        with tempfile.TemporaryDirectory() as tmp:
            found, _detail = run(tmp, WAITING, work="adopted tree")
        self.assertEqual(found.fields["matched"], 1)
        self.assertEqual(found.fields["blocking"], 1)

    def test_a_defective_registry_refuses_outright(self):
        with tempfile.TemporaryDirectory() as tmp:
            found, _detail = run(tmp, UNCITED_RELEASE, kind="send",
                                  work="finished thing")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["registry_state"], "defective")
        self.assertIn("defective", "\n".join(found.lines))

    def test_an_unreadable_registry_refuses_as_unverified(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "gates.md"
            found, _detail = run_signal(
                missing, "shoot", "trailer shoot", "binding", now=NOW
            )
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["registry_state"], "unverified")


class OverrideTests(unittest.TestCase):
    """The override exists only as the Author's word
    recorded on the entry: a cited override releases
    its one gate for the signal; an uncited one is a
    registry defect; and the command takes no override
    argument at all."""

    def test_a_cited_override_releases_its_gate_for_the_signal(self):
        with tempfile.TemporaryDirectory() as tmp:
            found, _detail = run(tmp, OVERRIDDEN)
        self.assertEqual(found.status, "PASS")
        text = "\n".join(found.lines)
        self.assertIn("the Author's word recorded on the entry", text)
        self.assertIn("2026-12-13", text)

    def test_an_uncited_override_is_a_defect_and_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            found, _detail = run(tmp, UNCITED_OVERRIDE)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["registry_state"], "defective")

    def test_the_command_takes_no_override_argument(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "signal")
        names = {arg.name for arg in command.args}
        self.assertNotIn("override", names)
        self.assertEqual(
            names, {"kind", "work", "root", "requester", "registry", "mode"}
        )


class ModeTests(unittest.TestCase):
    def test_shadow_reports_a_refusal_without_binding(self):
        with tempfile.TemporaryDirectory() as tmp:
            found, _detail = run(tmp, WAITING, mode="shadow")
        # Shadow advises: the run passes, the verdict is
        # framed as advice, and the would-be refusal is
        # printed in full so the disagreement is visible.
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["verdict"], "refused")
        self.assertEqual(found.fields["mode"], "shadow")
        text = "\n".join(found.lines)
        self.assertIn("Shadow signal check", text)
        self.assertIn("would refuse", text)
        self.assertIn("G-1", text)

    def test_shadow_reports_a_signal_without_binding(self):
        with tempfile.TemporaryDirectory() as tmp:
            found, _detail = run(
                tmp, RELEASED, kind="send", work="finished thing",
                mode="shadow",
            )
        self.assertEqual(found.status, "PASS")
        text = "\n".join(found.lines)
        self.assertIn("would print", text)
        self.assertIn("send signal — finished thing", text)


class HandlerTests(unittest.TestCase):
    def dispatch(self, args):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "signal")
        out = Reporter(io.StringIO())
        ctx = Context(command, args, out, registry)
        return statussignal.signal(ctx), out.buffered

    def args(self, **overrides):
        base = dict(
            kind="shoot",
            work="trailer shoot",
            root="",
            requester="",
            registry="",
            mode="",
        )
        base.update(overrides)
        return SimpleNamespace(**base)

    def test_the_registry_override_runs_without_a_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_registry(Path(tmp), WAITING)
            (status, fields), lines = self.dispatch(
                self.args(registry=str(path), mode="binding")
            )
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["verdict"], "refused")
        self.assertTrue(any("Signal refused" in line for line in lines))

    def test_the_registry_override_defaults_to_shadow(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_registry(Path(tmp), WAITING)
            (status, fields), _lines = self.dispatch(
                self.args(registry=str(path))
            )
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["mode"], "shadow")
        self.assertEqual(fields["verdict"], "refused")

    def test_the_default_is_gates_md_at_the_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_registry(root, RELEASED)
            (status, fields), lines = self.dispatch(
                self.args(
                    root=str(root), kind="send",
                    work="finished thing", mode="binding",
                )
            )
        self.assertEqual(status, "PASS")
        self.assertTrue(
            any("send signal" in line for line in lines)
        )

    def test_the_configured_signal_mode_binds(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_registry(root, WAITING)
            (root / "design").mkdir()
            (root / "design" / "status.yaml").write_text(
                "signal:\n  mode: binding\n", encoding="utf-8"
            )
            (status, fields), _lines = self.dispatch(
                self.args(root=str(root))
            )
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["mode"], "binding")

    def test_a_run_mode_wins_over_the_configured_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_registry(root, WAITING)
            (root / "design").mkdir()
            (root / "design" / "status.yaml").write_text(
                "signal:\n  mode: binding\n", encoding="utf-8"
            )
            (status, fields), _lines = self.dispatch(
                self.args(root=str(root), mode="shadow")
            )
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["mode"], "shadow")

    def test_an_unknown_kind_refuses_in_plain_words(self):
        (status, fields), lines = self.dispatch(
            self.args(kind="launch")
        )
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "unknown-kind")
        self.assertTrue(any("launch" in line for line in lines))

    def test_a_missing_target_refuses_in_plain_words(self):
        (status, fields), _lines = self.dispatch(self.args(work=""))
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "missing-signal-target")

    def test_a_bad_mode_refuses_in_plain_words(self):
        (status, fields), _lines = self.dispatch(self.args(mode="loud"))
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "bad-mode")

    def test_the_command_is_registered_and_read_classified(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "signal")
        self.assertEqual(
            command.handler, "gameright.core.statussignal:signal"
        )
        self.assertFalse(mcp.command_writes(command, {}))
        self.assertEqual(mcp.ACCESS["status signal"], "read")
