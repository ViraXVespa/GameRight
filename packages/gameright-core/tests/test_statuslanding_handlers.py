from statuslandingkit import *  # noqa: F401,F403
import io
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from gameright.core import definitions, mcp, platformfact, statuslanding
from gameright.core.contract import Reporter
from gameright.core.registry import Context, Registry, load_registry
from statuslandingkit import SCRIPTS, declaration, make_tree, script_run, write_files


class HandlerTests(unittest.TestCase):
    def call(self, root: Path, **overrides):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "landing-check")
        values = {"root": str(root), "requester": "", "config": ""}
        values.update(overrides)
        args = SimpleNamespace(**values)
        out = Reporter(io.StringIO())
        ctx = Context(command, args, out, registry)
        status, fields = statuslanding.landing_check(ctx)
        return status, fields, "\n".join(out.buffered)

    def test_no_declaration_anywhere_refuses(self):
        tmp, root = make_tree({})
        self.addCleanup(tmp.cleanup)
        status, fields, text = self.call(root)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "no-declaration")
        self.assertIn("no landing checks are declared", text)

    def test_the_default_declaration_runs(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        write_files(
            root,
            {
                **SCRIPTS,
                "design/landing.yaml": declaration(
                    [("one", script_run(root, "ok.py"), "Fix.", None)]
                ),
            },
        )
        status, fields, _text = self.call(root)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["state"], "clear")

    def test_the_configured_landing_path_runs(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        write_files(
            root,
            {
                **SCRIPTS,
                "design/status.yaml": "landing: custom/checks.yaml\n",
                "custom/checks.yaml": declaration(
                    [("one", script_run(root, "ok.py"), "Fix.", None)]
                ),
            },
        )
        status, fields, _text = self.call(root)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["checks"], 1)

    def test_a_profile_declared_path_runs_under_its_requester(self):
        # Issue #727: the requester is the one input the
        # gate cannot derive — a profile may carry the
        # tree's landing: path, and the run under that
        # profile judges the profile's declaration. The
        # reduced run-landing-check skill names this as
        # its residue; these fixtures are the deciding
        # steps it rests on.
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        write_files(
            root,
            {
                **SCRIPTS,
                "design/status.yaml": (
                    "requesters:\n"
                    "  hub:\n"
                    "    landing: custom/checks.yaml\n"
                ),
                "custom/checks.yaml": declaration(
                    [("one", script_run(root, "ok.py"), "Fix.", None)]
                ),
            },
        )
        status, fields, _text = self.call(root, requester="hub")
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["state"], "clear")
        self.assertEqual(
            fields["config"], str((root / "custom" / "checks.yaml").resolve())
        )

    def test_the_default_requester_does_not_see_a_profile_declaration(self):
        # The other half of #727's deciding step: the same
        # tree under the default requester declares
        # nothing — the profile's declaration is not the
        # default profile's to judge, and the refusal is
        # the honest absence, never a pass borrowed from
        # another profile's declaration.
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        write_files(
            root,
            {
                **SCRIPTS,
                "design/status.yaml": (
                    "requesters:\n"
                    "  hub:\n"
                    "    landing: custom/checks.yaml\n"
                ),
                "custom/checks.yaml": declaration(
                    [("one", script_run(root, "ok.py"), "Fix.", None)]
                ),
            },
        )
        status, fields, _text = self.call(root)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "no-declaration")

    def test_the_default_requester_judges_the_default_declaration(self):
        # And where both stand, each requester judges its
        # own: the default requester reads the default
        # path (and its miss stands), the profile reads
        # its declared path — the wrong-profile run is a
        # verdict over a different declaration, which is
        # why the skill's step names the profile as the
        # run's own input, checked on the provenance line.
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        write_files(
            root,
            {
                **SCRIPTS,
                "design/status.yaml": (
                    "requesters:\n"
                    "  hub:\n"
                    "    landing: custom/checks.yaml\n"
                ),
                "custom/checks.yaml": declaration(
                    [("one", script_run(root, "ok.py"), "Fix.", None)]
                ),
                "design/landing.yaml": declaration(
                    [("bad", script_run(root, "bad.py"), "Fix.", None)]
                ),
            },
        )
        status, fields, _text = self.call(root)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["state"], "missed")
        self.assertEqual(
            fields["config"], str((root / "design" / "landing.yaml").resolve())
        )
        status, fields, _text = self.call(root, requester="hub")
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["state"], "clear")
        self.assertEqual(
            fields["config"], str((root / "custom" / "checks.yaml").resolve())
        )

    def test_config_direct_skips_a_broken_status_config(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        write_files(
            root,
            {
                **SCRIPTS,
                "design/status.yaml": "bogus-key: 1\n",
                "elsewhere.yaml": declaration(
                    [("one", script_run(root, "ok.py"), "Fix.", None)]
                ),
            },
        )
        status, fields, _text = self.call(
            root, config=str(root / "elsewhere.yaml")
        )
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["state"], "clear")


class RegistrationAndMcpTests(unittest.TestCase):
    def test_the_command_and_its_arguments(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "landing-check")
        self.assertEqual(
            [arg.name for arg in command.args],
            ["root", "requester", "config", "issue"],
        )

    def test_access_classifies_the_gate_as_writing(self):
        registry = Registry()
        definitions.register(registry)
        command = registry.get("status", "landing-check")
        self.assertEqual(mcp.ACCESS["status landing-check"], "write")
        self.assertTrue(mcp.command_writes(command, {}))

    def test_mcp_dispatch_refuses_the_gate_outright(self):
        registry = load_registry()
        server = mcp.Server(registry, write=True)
        line = json.dumps(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {
                    "name": "gameright_status",
                    "arguments": {"op": "landing-check"},
                },
            }
        )
        reply = json.loads(server.handle(line))
        result = reply["result"]
        self.assertTrue(result["isError"])
        text = result["content"][0]["text"]
        self.assertIn("local CLI surface", text)
        self.assertIn("cannot be called through the server", text)


if __name__ == "__main__":
    unittest.main()
