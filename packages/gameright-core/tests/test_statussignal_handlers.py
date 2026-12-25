from statussignalkit import *  # noqa: F401,F403
import io
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from gameright.core import definitions, mcp, statussignal
from gameright.core.contract import Reporter
from gameright.core.registry import Context, Registry
from statussignalkit import RELEASED, WAITING, write_registry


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
        self.assertFalse(mcp.command_writes(command, {}))
        self.assertEqual(mcp.ACCESS["status signal"], "read")
