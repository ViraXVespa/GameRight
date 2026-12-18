"""Declared MCP providers (issue #998): the declaration and the
enumeration act. The routed calls and the drift/refusal specimens
live in test_mcpproxy.py.

The fixture is a real foreign server — a small Python program the
tests write to a scratch directory and declare, speaking MCP over
stdio in a separate process, with a mode switch on its environment
(plain / drift / exotic) so the specimens read the same server in
its changed shapes.
"""
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core import (
    contract, definitions, mcpdecl, mcpdeclfind, mcpproviders,
)
from gameright.core.registry import Context, Registry

FIXTURE = r'''
import json, os, sys
MODE = os.environ.get("MCP_FIXTURE_MODE", "plain")
def tools():
    echo = {"name": "echo_text", "description": "Echo the text back.",
            "inputSchema": {"type": "object", "properties": {
                "text": {"type": "string", "description": "The text."}},
                "required": ["text"]},
            "annotations": {"readOnlyHint": True}}
    add = {"name": "add", "description": "Add whole numbers.",
           "inputSchema": {"type": "object", "properties": {
               "a": {"type": "integer"}, "b": {"type": "integer"}},
               "required": ["a", "b"]}}
    if MODE == "drift":
        add = dict(add)
        add["inputSchema"] = {"type": "object", "properties": {
            "a": {"type": "integer"}, "b": {"type": "integer"},
            "c": {"type": "integer"}}, "required": ["a", "b", "c"]}
        return [add, {"name": "extra", "description": "New since.",
                      "inputSchema": {"type": "object", "properties": {}}}]
    if MODE == "exotic":
        return [echo, add, {"name": "nested", "description": "Object arg.",
                            "inputSchema": {"type": "object", "properties": {
                                "where": {"type": "object"}}}}]
    return [echo, add]
def handle(msg):
    method = msg.get("method")
    if method == "initialize":
        return {"protocolVersion": "2024-11-05", "capabilities": {},
                "serverInfo": {"name": "fixture", "version": "1"}}
    if method == "tools/list":
        return {"tools": tools()}
    if method == "tools/call":
        params = msg.get("params") or {}
        args = params.get("arguments") or {}
        if params.get("name") == "echo_text":
            text = "echo: " + str(args.get("text", ""))
        elif params.get("name") == "add":
            text = str(sum(int(args.get(k, 0)) for k in ("a", "b", "c")))
        else:
            return {"content": [{"type": "text", "text": "no such tool"}],
                    "isError": True}
        return {"content": [{"type": "text", "text": text}]}
    return None
for line in sys.stdin:
    try:
        msg = json.loads(line)
    except ValueError:
        continue
    if "id" not in msg:
        continue
    result = handle(msg)
    if result is not None:
        sys.stdout.write(json.dumps(
            {"jsonrpc": "2.0", "id": msg["id"], "result": result}) + "\n")
        sys.stdout.flush()
'''


class FixtureTree:
    """A scratch toolset: the fixture server + its declaration."""

    def __init__(self, test: unittest.TestCase, command: str = ""):
        self._tmp = tempfile.TemporaryDirectory()
        test.addCleanup(self._tmp.cleanup)
        root = Path(self._tmp.name)
        self.script = root / "fixture_server.py"
        self.script.write_text(FIXTURE, encoding="utf-8")
        self.declaration = root / "mcp-providers.toml"
        server = command or f"{sys.executable} {self.script}"
        self.declaration.write_text(
            "[providers.fixture]\ntransport = \"stdio\"\n"
            f"command = {json.dumps(server)}\ngroup = \"look\"\n",
            encoding="utf-8",
        )
        self.sources = [("fake-toolset", self.declaration)]

    def providers(self):
        return mcpdeclfind.load_declarations(self.sources)


def core_registry() -> Registry:
    registry = Registry()
    definitions.register(registry)
    return registry


def run_command(registry, action="", provider=""):
    """The doc mcp-providers handler, over a fabricated context."""
    stream = io.StringIO()
    out = contract.Reporter(stream)
    args = SimpleNamespace(action=action, provider=provider)
    command = registry.get("doc", "mcp-providers")
    ctx = Context(command, args, out, registry)
    status, fields = mcpproviders.mcp_providers(ctx)
    return status, fields, "\n".join(out.buffered)


def patched_sources(test: unittest.TestCase, tree: FixtureTree):
    patcher = mock.patch.object(
        mcpdeclfind, "declaration_sources", return_value=tree.sources
    )
    patcher.start()
    test.addCleanup(patcher.stop)


class DeclarationTests(unittest.TestCase):
    def test_a_declaration_parses_with_no_tools_before_enumeration(self):
        tree = FixtureTree(self)
        (provider,) = tree.providers()
        self.assertEqual(provider.name, "fixture")
        self.assertEqual(provider.owner, "fake-toolset")
        self.assertEqual(provider.transport, "stdio")
        self.assertEqual(provider.group, "look")
        self.assertEqual(provider.tools, ())

    def test_bad_shapes_refuse_in_plain_words(self):
        cases = [
            ('transport = "smoke-signal"\ncommand = "x"\ngroup = "look"',
             "transport must be one of"),
            ('transport = "stdio"\ngroup = "look"', "names its 'command'"),
            ('transport = "http"\ngroup = "look"', "names its 'url'"),
            ('transport = "stdio"\ncommand = "x"\ngroup = "attic"',
             "is not a phase group"),
        ]
        for body, needle in cases:
            with self.subTest(needle=needle):
                with self.assertRaises(ValueError) as caught:
                    mcpdecl.parse_declaration(
                        f"[providers.p]\n{body}\n", "owner", Path("d.toml")
                    )
                self.assertIn(needle, str(caught.exception))


class EnumerateTests(unittest.TestCase):
    def setUp(self):
        self.tree = FixtureTree(self)
        self.registry = core_registry()
        patched_sources(self, self.tree)

    def test_enumerate_denominates_and_the_record_reparses(self):
        status, fields, text = run_command(self.registry, "enumerate")
        self.assertEqual(status, "PASS", text)
        self.assertEqual(fields["tools"], 2)
        (provider,) = self.tree.providers()
        by_name = {t.name: t for t in provider.tools}
        self.assertEqual(set(by_name), {"echo-text", "add"})
        echo = by_name["echo-text"]
        self.assertEqual(echo.remote_name, "echo_text")
        self.assertEqual(echo.access, "read")  # the server's own hint
        self.assertEqual(by_name["add"].access, "write")  # the safe side
        (text_arg,) = echo.args
        self.assertEqual(
            (text_arg.name, text_arg.type, text_arg.required),
            ("text", "str", True),
        )
        self.assertTrue(echo.schema_sha256)

    def test_list_names_the_denominated_tools(self):
        run_command(self.registry, "enumerate")
        status, _fields, text = run_command(self.registry, "list")
        self.assertEqual(status, "INFO")
        self.assertIn("gameright look echo-text", text)
        self.assertIn("declared by fake-toolset", text)

    def test_an_unmappable_tool_is_refused_on_the_record(self):
        with mock.patch.dict(os.environ, {"MCP_FIXTURE_MODE": "exotic"}):
            status, _fields, text = run_command(self.registry, "enumerate")
        self.assertEqual(status, "PASS", text)
        (provider,) = self.tree.providers()
        self.assertEqual(
            [t.name for t in provider.tools], ["add", "echo-text"]
        )
        (refused,) = provider.refused
        self.assertEqual(refused.remote_name, "nested")
        self.assertIn("does not map", refused.reason)

    def test_check_passes_against_the_unchanged_server(self):
        run_command(self.registry, "enumerate")
        status, _fields, text = run_command(self.registry, "check")
        self.assertEqual(status, "PASS", text)
        self.assertIn("matches the record", text)

    def test_check_before_enumeration_names_the_owed_act(self):
        status, _fields, text = run_command(self.registry, "check")
        self.assertEqual(status, "FAIL")
        self.assertIn("never enumerated", text)


class UnanchorableToolsetDiscovery(unittest.TestCase):
    """A spec-less stub standing in for a toolset module (the
    shape a test suite's fake entry point takes) anchors to no
    package directory: discovery passes it by instead of failing
    the registry load over it."""

    def test_a_specless_stub_module_is_passed_by(self):
        import types

        stub = types.ModuleType("fake_toolset")
        stub.__spec__ = None
        ep = SimpleNamespace(
            module="fake_toolset.commands", name="fake", dist=None
        )
        with mock.patch.dict(sys.modules, {"fake_toolset": stub}):
            with mock.patch(
                "importlib.metadata.entry_points", return_value=[ep]
            ):
                sources = mcpdeclfind.declaration_sources()
        self.assertEqual(
            [owner for owner, _path in sources if owner == "fake"], []
        )


if __name__ == "__main__":
    unittest.main()
