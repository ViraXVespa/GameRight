"""Declared MCP providers (issue #998): the fold, the routed call,
and the named states — drift, the undeclared refusal, the
unreachable provider. The fixture server and the declaration /
enumeration specimens live in test_mcpproviders.py; this file
carries its own copy of the fixture, as each suite file stands
alone.
"""
import io
import json
import os
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import (
    contract, definitions, mcp, mcpdecl, mcpdeclfind, mcpproxy,
)
from gameright.core.registry import Context, Registry
from test_mcpproviders import FIXTURE, FixtureTree, core_registry, run_command


def enumerated_registry(test: unittest.TestCase, tree: FixtureTree):
    """A registry carrying core's commands plus the fixture's
    denominated tools, folded from the tree's fresh enumeration."""
    with mock.patch.object(
        mcpdeclfind, "declaration_sources", return_value=tree.sources
    ):
        run_command(core_registry(), "enumerate")
    registry = Registry()
    definitions.register(registry)
    mcpdecl.fold_into(registry, tree.sources)
    return registry


class FoldAndCallTests(unittest.TestCase):
    def setUp(self):
        self.tree = FixtureTree(self)
        self.registry = enumerated_registry(self, self.tree)

    def test_the_fold_registers_the_tools_as_commands(self):
        command = self.registry.get("look", "echo-text")
        self.assertEqual(command.handler, mcpdecl.PROXY_HANDLER)
        route = mcpdecl.routes_for(self.registry)["look echo-text"]
        self.assertEqual(route.provider.name, "fixture")
        self.assertEqual(route.tool.remote_name, "echo_text")

    def dispatch(self, group, name, arguments):
        result = mcp._dispatch(
            self.registry, self.registry.get(group, name), arguments
        )
        return result["content"][0]["text"], bool(result.get("isError"))

    def test_a_call_routes_and_returns_under_the_contract(self):
        text, is_error = self.dispatch("look", "echo-text", {"text": "hi"})
        self.assertFalse(is_error)
        self.assertIn("echo: hi", text)
        self.assertIn("RESULT INFO provider=fixture tool=echo_text", text)
        text, is_error = self.dispatch("look", "add", {"a": 2, "b": 3})
        self.assertFalse(is_error)
        self.assertEqual(text.splitlines()[0], "5")

    def test_the_mcp_door_honours_the_denominated_access(self):
        server = mcp.Server(self.registry, write=False)

        def call(mid, op, **arguments):
            answer = json.loads(server.handle(json.dumps({
                "jsonrpc": "2.0", "id": mid, "method": "tools/call",
                "params": {"name": "gameright_look",
                           "arguments": {"op": op, **arguments}},
            })))
            return answer["result"]

        result = call(1, "echo-text", text="yo")
        self.assertIn("echo: yo", result["content"][0]["text"])
        result = call(2, "add", a=1, b=2)
        self.assertTrue(result["isError"])
        self.assertIn("read-only", result["content"][0]["text"])

    def test_a_collision_with_a_standing_command_names_the_provider(self):
        tree = FixtureTree(self)
        declaration = Path(tree.declaration)
        declaration.write_text(
            declaration.read_text(encoding="utf-8").replace(
                'group = "look"', 'group = "doc"'
            ),
            encoding="utf-8",
        )
        # a tool denominated "skills", in the doc group where
        # doc skills already stands
        Path(tree.script).write_text(
            FIXTURE.replace('"echo_text"', '"skills"'), encoding="utf-8"
        )
        with mock.patch.object(
            mcpdeclfind, "declaration_sources", return_value=tree.sources
        ):
            run_command(core_registry(), "enumerate")
        folded = Registry()
        definitions.register(folded)
        with self.assertRaises(ValueError) as caught:
            mcpdecl.fold_into(folded, tree.sources)
        self.assertIn("fixture", str(caught.exception))


class DriftTests(unittest.TestCase):
    def setUp(self):
        self.tree = FixtureTree(self)
        self.registry = enumerated_registry(self, self.tree)
        patcher = mock.patch.object(
            mcpdeclfind, "declaration_sources",
            return_value=self.tree.sources,
        )
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_check_names_every_drift(self):
        with mock.patch.dict(os.environ, {"MCP_FIXTURE_MODE": "drift"}):
            status, _fields, text = run_command(self.registry, "check")
        self.assertEqual(status, "FAIL")
        self.assertIn("serves 'extra', which the record does not", text)
        self.assertIn("'echo_text' is denominated but the server", text)
        self.assertIn("'add''s input schema changed", text)

    def test_calls_refuse_on_drift_and_never_dispatch(self):
        with mock.patch.dict(os.environ, {"MCP_FIXTURE_MODE": "drift"}):
            for name, args, needle in (
                ("echo-text", {"text": "hi"}, "no longer serves"),
                ("add", {"a": 1, "b": 2}, "changed input schema"),
            ):
                stream = io.StringIO()
                out = contract.Reporter(stream)
                command = self.registry.get("look", name)
                ctx = Context(
                    command, SimpleNamespace(**args), out, self.registry
                )
                status, fields = mcpproxy.call(ctx)
                self.assertEqual(status, "FAIL")
                self.assertEqual(fields["error"], "tool-drift")
                self.assertIn(needle, "\n".join(out.buffered))


class RefusalTests(unittest.TestCase):
    def test_an_undeclared_provider_refuses_by_name_on_every_act(self):
        tree = FixtureTree(self)
        registry = core_registry()
        with mock.patch.object(
            mcpdeclfind, "declaration_sources", return_value=tree.sources
        ):
            for action in ("list", "enumerate", "check"):
                status, _fields, text = run_command(
                    registry, action, provider="ghost"
                )
                self.assertEqual(status, "FAIL", action)
                self.assertIn("named 'ghost'", text)
                self.assertIn("undeclared servers are not", text)

    def test_a_route_less_command_refuses_by_name(self):
        registry = core_registry()
        stream = io.StringIO()
        out = contract.Reporter(stream)
        command = registry.get("doc", "skills")
        ctx = Context(command, SimpleNamespace(), out, registry)
        status, fields = mcpproxy.call(ctx)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["error"], "undeclared")
        self.assertIn(
            "no declared MCP provider serves", "\n".join(out.buffered)
        )

    def test_an_unreachable_provider_fails_named(self):
        tree = FixtureTree(self, command="/nonexistent/mcp-server-xyz")
        registry = core_registry()
        with mock.patch.object(
            mcpdeclfind, "declaration_sources", return_value=tree.sources
        ):
            status, _fields, text = run_command(registry, "enumerate")
        self.assertEqual(status, "FAIL")
        self.assertIn("could not be started", text)
        self.assertIn("fixture", text)


if __name__ == "__main__":
    unittest.main()
