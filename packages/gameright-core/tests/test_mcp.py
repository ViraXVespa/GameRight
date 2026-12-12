"""MCP server tests: handshake, tool list, dispatch, the read-only gate.

The dispatch tests use core's own ``doc changelog`` — present in every
install, including the core-only independence leg — over a scratch
changelog tree, so a read call and a write call are both exercised
without any toolset installed.
"""
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import mcp
from gameright.core.registry import GROUP_NAMES, load_registry


def _full_surface() -> bool:
    """Every built-in toolset installed (the full-install CI job)."""
    groups = {c.group for c in load_registry().commands()}
    return set(GROUP_NAMES) <= groups


requires_full_surface = unittest.skipUnless(
    _full_surface(), "needs every toolset installed (full-install job)"
)


def rpc(server: mcp.Server, method: str, params: object = None, mid: int = 1) -> dict:
    line = json.dumps({"jsonrpc": "2.0", "id": mid, "method": method, "params": params or {}})
    response = server.handle(line)
    assert response is not None
    return json.loads(response)


def call_tool(server: mcp.Server, name: str, arguments: dict | None = None) -> dict:
    reply = rpc(server, "tools/call", {"name": name, "arguments": arguments or {}})
    assert "result" in reply, reply
    return reply["result"]


def result_text(result: dict) -> str:
    return result["content"][0]["text"]


class ScratchTree:
    """A minimal changelog tree: one released version, one pending entry."""

    def __init__(self, root: Path) -> None:
        self.root = root
        (root / "changelog" / "unreleased").mkdir(parents=True)
        self.changelog = root / "CHANGELOG.md"
        self.changelog.write_text(
            "# Changelog\n\n## 0.1.0 — 2026-01-01\n\n- The first release.\n",
            encoding="utf-8",
        )
        self.entry = root / "changelog" / "unreleased" / "0.1.1-scratch-entry.md"
        self.entry.write_text(
            "bump: patch\nship: no\n\nA scratch entry, assembled by the MCP test.\n",
            encoding="utf-8",
        )


class ServerTestCase(unittest.TestCase):
    def setUp(self):
        self.registry = load_registry()
        self.server = mcp.Server(self.registry)
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tree = ScratchTree(Path(self._tmp.name))


class HandshakeTests(ServerTestCase):
    def test_initialize_answers_with_server_info(self):
        reply = rpc(self.server, "initialize", {"protocolVersion": "2024-11-05"})
        result = reply["result"]
        self.assertEqual(result["protocolVersion"], mcp.PROTOCOL_VERSION)
        self.assertEqual(result["serverInfo"]["name"], "gameright")
        self.assertIn("tools", result["capabilities"])

    def test_notification_gets_no_answer(self):
        line = json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"})
        self.assertIsNone(self.server.handle(line))

    def test_ping_answers_empty(self):
        self.assertEqual(rpc(self.server, "ping")["result"], {})


class ToolListTests(ServerTestCase):
    def test_list_matches_the_registry(self):
        tools = rpc(self.server, "tools/list")["result"]["tools"]
        commands = self.registry.commands()
        self.assertEqual(len(tools), len(commands))
        self.assertEqual(
            sorted(t["name"] for t in tools),
            sorted(c.tool_name for c in commands),
        )

    def test_list_carries_known_tools_with_schemas(self):
        tools = {t["name"]: t for t in rpc(self.server, "tools/list")["result"]["tools"]}
        changelog = tools["gameright_doc_changelog"]
        self.assertIn("action", changelog["inputSchema"]["properties"])
        self.assertIn("action", changelog["inputSchema"]["required"])
        self.assertIn("gameright_doc_mcp", tools)


class DispatchTests(ServerTestCase):
    def test_read_call_returns_the_commands_real_output(self):
        result = call_tool(
            self.server,
            "gameright_doc_changelog",
            {"action": "next", "root": str(self.tree.root)},
        )
        self.assertNotIn("isError", result)
        text = result_text(result)
        self.assertIn("0.1.1", text)  # the derived next version
        self.assertIn("RESULT", text)

    def test_write_call_refused_without_write(self):
        before = self.tree.changelog.read_text(encoding="utf-8")
        result = call_tool(
            self.server,
            "gameright_doc_changelog",
            {"action": "assemble", "root": str(self.tree.root)},
        )
        self.assertTrue(result["isError"])
        self.assertIn("read-only", result_text(result))
        # Nothing was written: the changelog is untouched, the entry remains.
        self.assertEqual(self.tree.changelog.read_text(encoding="utf-8"), before)
        self.assertTrue(self.tree.entry.is_file())

    def test_write_call_succeeds_with_write(self):
        server = mcp.Server(self.registry, write=True)
        result = call_tool(
            server,
            "gameright_doc_changelog",
            {"action": "assemble", "root": str(self.tree.root)},
        )
        self.assertNotIn("isError", result)
        self.assertFalse(self.tree.entry.exists())
        text = self.tree.changelog.read_text(encoding="utf-8")
        self.assertIn("## 0.1.1", text)
        self.assertIn("A scratch entry", text)

    def test_read_action_of_a_writer_is_allowed_read_only(self):
        # doc changelog check/next read; only assemble writes. A dry-run
        # assemble also writes nothing, so it is allowed too.
        result = call_tool(
            self.server,
            "gameright_doc_changelog",
            {"action": "assemble", "root": str(self.tree.root), "dry_run": True},
        )
        self.assertNotIn("isError", result)
        self.assertTrue(self.tree.entry.is_file())

    def test_the_server_refuses_to_call_itself(self):
        server = mcp.Server(self.registry, write=True)
        result = call_tool(server, "gameright_doc_mcp", {})
        self.assertTrue(result["isError"])
        self.assertIn("itself", result_text(result))

    def test_failing_command_reports_is_error_with_its_output(self):
        # check on a tree whose diff names files with no changelog entry
        # is a FAIL verdict: a tool result, not a protocol error.
        result = call_tool(
            self.server,
            "gameright_doc_changelog",
            {"action": "next", "root": str(Path(self._tmp.name) / "missing")},
        )
        self.assertTrue(result["isError"])
        self.assertIn("RESULT", result_text(result))


class ProtocolErrorTests(ServerTestCase):
    def test_non_json_line_is_a_parse_error(self):
        reply = json.loads(self.server.handle("this is not json"))
        self.assertEqual(reply["error"]["code"], -32700)

    def test_unknown_method_is_method_not_found(self):
        reply = rpc(self.server, "resources/list")
        self.assertEqual(reply["error"]["code"], -32601)

    def test_unknown_tool_is_invalid_params(self):
        reply = rpc(self.server, "tools/call", {"name": "gameright_nope", "arguments": {}})
        self.assertEqual(reply["error"]["code"], -32602)
        self.assertIn("no tool", reply["error"]["message"])

    def test_missing_required_argument_is_invalid_params(self):
        reply = rpc(self.server, "tools/call", {"name": "gameright_doc_changelog", "arguments": {}})
        self.assertEqual(reply["error"]["code"], -32602)
        self.assertIn("missing argument", reply["error"]["message"])

    def test_wrongly_typed_argument_is_invalid_params(self):
        reply = rpc(
            self.server,
            "tools/call",
            {"name": "gameright_doc_changelog", "arguments": {"action": 5}},
        )
        self.assertEqual(reply["error"]["code"], -32602)

    def test_unknown_argument_is_invalid_params(self):
        reply = rpc(
            self.server,
            "tools/call",
            {"name": "gameright_doc_changelog", "arguments": {"action": "next", "bogus": 1}},
        )
        self.assertEqual(reply["error"]["code"], -32602)
        self.assertIn("no argument", reply["error"]["message"])

    def test_out_of_choices_argument_is_invalid_params(self):
        reply = rpc(
            self.server,
            "tools/call",
            {"name": "gameright_doc_changelog", "arguments": {"action": "explode"}},
        )
        self.assertEqual(reply["error"]["code"], -32602)


class ClassificationTests(unittest.TestCase):
    def setUp(self):
        self.registry = load_registry()

    def _writes(self, command_id: str, arguments: dict) -> bool:
        group, name = command_id.split(" ", 1)
        return mcp.command_writes(self.registry.get(group, name), arguments)

    @requires_full_surface
    def test_every_command_is_classified(self):
        missing = [c.id for c in self.registry.commands() if c.id not in mcp.ACCESS]
        self.assertEqual(missing, [])

    def test_action_polymorphic_commands(self):
        self.assertFalse(self._writes("doc changelog", {"action": "check"}))
        self.assertFalse(self._writes("doc changelog", {"action": "next"}))
        self.assertTrue(self._writes("doc changelog", {"action": "assemble"}))
        self.assertFalse(
            self._writes("doc changelog", {"action": "assemble", "dry_run": True})
        )

    @requires_full_surface
    def test_baseline_savers_write_only_when_saving(self):
        # Issue #442: the four prove checks that accept --save-baseline
        # write only on a save run; a plain check run reads. warnscan
        # was the one save-aware entry; docs-size, file-cap and
        # script-cap were classified plain "read" while their
        # --save-baseline mode wrote a baseline into the target tree.
        for command_id in (
            "prove warnscan",
            "prove docs-size",
            "prove file-cap",
            "prove script-cap",
        ):
            self.assertFalse(self._writes(command_id, {}), command_id)
            self.assertTrue(
                self._writes(command_id, {"save_baseline": "design/x-baseline.json"}),
                command_id,
            )

    @requires_full_surface
    def test_roadmap_classification(self):
        # doc roadmap is a doc-toolset command: absent from a core-only
        # registry, so this half of the classification pin needs the
        # full surface installed.
        self.assertFalse(self._writes("doc roadmap", {"action": "list"}))
        self.assertFalse(self._writes("doc roadmap", {"action": "show"}))
        self.assertFalse(self._writes("doc roadmap", {"action": "check"}))
        self.assertTrue(self._writes("doc roadmap", {"action": "set"}))
        self.assertTrue(self._writes("doc roadmap", {"action": "render"}))
        self.assertTrue(self._writes("doc roadmap", {"action": "pillar"}))
        self.assertFalse(self._writes("doc roadmap", {"action": "issues"}))
        # sync writes the source — except its --dry-run, a pure read.
        self.assertTrue(self._writes("doc roadmap", {"action": "sync"}))
        self.assertFalse(
            self._writes("doc roadmap", {"action": "sync", "dry_run": True})
        )

    def test_unclassified_commands_count_as_writing(self):
        from gameright.core.registry import Command

        stranger = Command(
            name="stranger", group="look", help="?", handler="gameright.core.deps:deps"
        )
        self.assertTrue(mcp.command_writes(stranger, {}))


class ServeLoopTests(ServerTestCase):
    def test_serve_answers_lines_until_eof(self):
        lines = [
            json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}),
            json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
            json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}),
        ]
        out = io.StringIO()
        code = mcp.serve(self.registry, inp=io.StringIO("\n".join(lines) + "\n"), out=out)
        self.assertEqual(code, 0)
        replies = [json.loads(ln) for ln in out.getvalue().splitlines()]
        self.assertEqual([r["id"] for r in replies], [1, 2])  # notification unanswered
        self.assertEqual(len(replies[1]["result"]["tools"]), len(self.registry.commands()))


if __name__ == "__main__":
    unittest.main()
