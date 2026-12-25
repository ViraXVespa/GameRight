from statusgateskit import *  # noqa: F401,F403
import io
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from gameright.core import definitions, mcp, statusgates
from gameright.core.contract import Reporter
from gameright.core.registry import Context, Registry
from statusgateskit import RELEASED_UNCITED, SOUND, write_config, write_registry


class HandlerTests(unittest.TestCase):
    def dispatch(self, args):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "gates-check")
        stream = io.StringIO()
        out = Reporter(stream)
        ctx = Context(command, args, out, registry)
        status, fields = statusgates.gates_check(ctx)
        return status, fields, out.buffered

    def base_args(self, **overrides):
        args = SimpleNamespace(root="", requester="", registry="")
        for key, value in overrides.items():
            setattr(args, key, value)
        return args

    def test_the_registry_override_runs_without_a_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_registry(Path(tmp), SOUND)
            status, fields, _lines = self.dispatch(
                self.base_args(registry=str(path))
            )
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["state"], "sound")

    def test_the_default_is_gates_md_at_the_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_registry(root, SOUND)
            status, fields, _lines = self.dispatch(
                self.base_args(root=str(root))
            )
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["gates"], 3)

    def test_the_configured_gates_path_is_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_registry(root, SOUND, name="approval-gates.md")
            write_config(root, "gates: approval-gates.md\n")
            status, fields, _lines = self.dispatch(
                self.base_args(root=str(root))
            )
        self.assertEqual(status, "PASS")
        self.assertTrue(
            fields["registry"].endswith("approval-gates.md")
        )

    def test_a_profile_gates_path_wins_over_the_top_level(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_registry(root, SOUND, name="hub-gates.md")
            write_registry(root, RELEASED_UNCITED, name="top-gates.md")
            write_config(
                root,
                "gates: top-gates.md\n"
                "requesters:\n"
                "  hub:\n"
                "    gates: hub-gates.md\n",
            )
            status, fields, _lines = self.dispatch(
                self.base_args(root=str(root), requester="hub")
            )
        self.assertEqual(status, "PASS")
        self.assertTrue(fields["registry"].endswith("hub-gates.md"))

    def test_a_missing_registry_is_unverified_not_a_refusal(self):
        with tempfile.TemporaryDirectory() as tmp:
            status, fields, lines = self.dispatch(
                self.base_args(root=str(Path(tmp)))
            )
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["state"], "unverified")
        self.assertTrue(any("unverified" in line for line in lines))

    def test_a_bad_config_refuses_in_plain_words(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_config(root, "nonsense: [unclosed\n")
            status, fields, lines = self.dispatch(
                self.base_args(root=str(root))
            )
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "bad-config")
        self.assertTrue(any("did not run" in line for line in lines))

    def test_the_run_writes_nothing_and_moves_no_watermark(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_registry(root, SOUND)
            status, _fields, _lines = self.dispatch(
                self.base_args(root=str(root))
            )
            self.assertEqual(status, "PASS")
            self.assertEqual(
                sorted(p.name for p in root.iterdir()), ["gates.md"]
            )
            self.assertFalse(
                (root / "design" / "status-watermarks.json").exists()
            )

    def test_the_command_is_registered_and_read_classified(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "gates-check")
        self.assertFalse(mcp.command_writes(command, {}))


if __name__ == "__main__":
    unittest.main()
