from statusdecisionskit import *  # noqa: F401,F403
import io
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock
from gameright.core import definitions, mcp, statusdecisions, statuspacket
from gameright.core.contract import Reporter
from gameright.core.registry import Context, Registry
from statusdecisionskit import SOUND, SOUND_GH, write_tree


class ConfigAndHandlerTests(unittest.TestCase):
    def make_ctx(self, command_id, args):
        registry = Registry()
        definitions.register(registry)
        group, name = command_id.split(" ", 1)
        command = registry.get(group, name)
        out = Reporter(io.StringIO())
        return Context(command, args, out, registry), out

    def test_the_decisions_path_layers_like_gates(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        write_tree(
            root,
            {
                "design/status.yaml": (
                    "decisions: reg/top.md\n"
                    "requesters:\n"
                    "  hub:\n"
                    "    decisions: reg/hub.md\n"
                )
            },
        )
        config, problems = statuspacket.load_config(root)
        self.assertEqual(problems, [])
        self.assertEqual(config.decisions, "reg/top.md")
        watch = statuspacket.resolve_watch(config, "hub", None, "", "")
        self.assertEqual(watch.decisions, "reg/hub.md")
        watch = statuspacket.resolve_watch(config, "other", None, "", "")
        self.assertEqual(watch.decisions, "reg/top.md")

    def test_handler_reads_the_configured_register(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        write_tree(
            root,
            {
                "design/status.yaml": "decisions: reg/custom.md\n",
                "reg/custom.md": SOUND,
            },
        )
        ctx, out = self.make_ctx(
            "status decisions-check",
            SimpleNamespace(
                root=str(root), requester="", register="", issue=[]
            ),
        )
        with mock.patch.object(statusdecisions.fetch, "_gh_json", SOUND_GH):
            status, fields = statusdecisions.decisions_check(ctx)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["state"], "sound")
        self.assertIn(str(Path("reg") / "custom.md"), out.buffered[0])

    def test_handler_register_override_skips_the_config(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        register = root / "elsewhere.md"
        register.write_text(SOUND, encoding="utf-8")
        ctx, out = self.make_ctx(
            "status decisions-check",
            SimpleNamespace(
                root="", requester="", register=str(register), issue=[]
            ),
        )
        with mock.patch.object(statusdecisions.fetch, "_gh_json", SOUND_GH):
            status, _fields = statusdecisions.decisions_check(ctx)
        self.assertEqual(status, "PASS")

    def test_lag_handler_refuses_no_surfaces(self):
        ctx, out = self.make_ctx(
            "status lag-check", SimpleNamespace(surface=[])
        )
        status, fields = statusdecisions.lag_check(ctx)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "no-surface")
        self.assertTrue(
            any("REFUSED" in line for line in out.buffered)
        )


class RegistrationTests(unittest.TestCase):
    def test_both_commands_are_registered(self):
        registry = Registry()
        definitions.register(registry)
        for name in ("decisions-check", "lag-check"):
            command = registry.get("status", name)
            self.assertEqual(command.group, "status")
            self.assertEqual(mcp.ACCESS[f"status {name}"], "read")


if __name__ == "__main__":
    unittest.main()
