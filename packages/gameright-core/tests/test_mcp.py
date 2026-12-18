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
            "bump: patch\nship: no\nkind: fixed\n\nA scratch entry, assembled by the MCP test.\n",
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
    def test_list_is_one_root_per_group_plus_the_server_root(self):
        tools = rpc(self.server, "tools/list")["result"]["tools"]
        groups = {c.group for c in self.registry.commands()}
        self.assertEqual(
            sorted(t["name"] for t in tools),
            sorted([f"gameright_{g}" for g in groups] + ["gameright_server"]),
        )

    def test_each_root_names_its_groups_commands_as_ops(self):
        tools = {t["name"]: t for t in rpc(self.server, "tools/list")["result"]["tools"]}
        for group in {c.group for c in self.registry.commands()}:
            root = tools[f"gameright_{group}"]
            self.assertEqual(
                root["inputSchema"]["properties"]["op"]["enum"],
                [c.name for c in self.registry.commands(group)],
            )
            self.assertEqual(root["inputSchema"]["required"], ["op"])
            for command in self.registry.commands(group):
                self.assertIn(f"- {command.name} — ", root["description"])

    def test_the_server_root_is_not_a_registry_command(self):
        # orient/server_info are the server's own ops, not commands:
        # the registry's count is the commands', and no command id
        # names the server root.
        self.assertFalse(
            any(c.group == "server" for c in self.registry.commands())
        )
        tools = {t["name"]: t for t in rpc(self.server, "tools/list")["result"]["tools"]}
        server = tools["gameright_server"]
        self.assertEqual(
            server["inputSchema"]["properties"]["op"]["enum"],
            ["orient", "server_info"],
        )


class DispatchTests(ServerTestCase):
    def test_read_call_returns_the_commands_real_output(self):
        result = call_tool(
            self.server,
            "gameright_doc",
            {"op": "changelog", "action": "next", "root": str(self.tree.root)},
        )
        self.assertNotIn("isError", result)
        text = result_text(result)
        self.assertIn("0.1.1", text)  # the suggested next version
        self.assertIn("RESULT", text)

    def test_write_call_refused_without_write(self):
        before = self.tree.changelog.read_text(encoding="utf-8")
        result = call_tool(
            self.server,
            "gameright_doc",
            {"op": "changelog", "action": "assemble", "root": str(self.tree.root)},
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
            "gameright_doc",
            {
                "op": "changelog", "action": "assemble",
                "root": str(self.tree.root), "version": "0.1.1",
            },
        )
        self.assertNotIn("isError", result)
        self.assertFalse(self.tree.entry.exists())
        text = self.tree.changelog.read_text(encoding="utf-8")
        self.assertIn("## [0.1.1] - ", text)
        self.assertIn("### Fixed\n\n- A scratch entry", text)

    def test_read_action_of_a_writer_is_allowed_read_only(self):
        # doc changelog check/next read; only assemble writes. A dry-run
        # assemble also writes nothing, so it is allowed too.
        result = call_tool(
            self.server,
            "gameright_doc",
            {
                "op": "changelog", "action": "assemble",
                "root": str(self.tree.root), "dry_run": True, "version": "0.1.1",
            },
        )
        self.assertNotIn("isError", result)
        self.assertTrue(self.tree.entry.is_file())

    def test_the_server_refuses_to_call_itself(self):
        server = mcp.Server(self.registry, write=True)
        result = call_tool(server, "gameright_doc", {"op": "mcp"})
        self.assertTrue(result["isError"])
        self.assertIn("itself", result_text(result))

    def test_failing_command_reports_is_error_with_its_output(self):
        # check on a tree whose diff names files with no changelog entry
        # is a FAIL verdict: a tool result, not a protocol error.
        result = call_tool(
            self.server,
            "gameright_doc",
            {"op": "changelog", "action": "next", "root": str(Path(self._tmp.name) / "missing")},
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
        self.assertIn("root tools", reply["error"]["message"])

    def test_a_flat_tool_name_is_refused(self):
        # The clean break (#524): the pre-restoration one-tool-per-
        # command names do not survive as aliases.
        reply = rpc(
            self.server,
            "tools/call",
            {"name": "gameright_doc_changelog", "arguments": {"action": "next"}},
        )
        self.assertEqual(reply["error"]["code"], -32602)
        self.assertIn("no tool", reply["error"]["message"])

    def test_missing_op_is_invalid_params_and_names_the_ops(self):
        reply = rpc(self.server, "tools/call", {"name": "gameright_doc", "arguments": {}})
        self.assertEqual(reply["error"]["code"], -32602)
        self.assertIn("needs an op", reply["error"]["message"])
        self.assertIn("changelog", reply["error"]["message"])

    def test_unknown_op_is_invalid_params_and_names_the_ops(self):
        reply = rpc(
            self.server,
            "tools/call",
            {"name": "gameright_doc", "arguments": {"op": "nope"}},
        )
        self.assertEqual(reply["error"]["code"], -32602)
        self.assertIn("has no operation 'nope'", reply["error"]["message"])
        self.assertIn("changelog", reply["error"]["message"])

    def test_missing_required_argument_is_invalid_params(self):
        reply = rpc(self.server, "tools/call", {"name": "gameright_doc", "arguments": {"op": "changelog"}})
        self.assertEqual(reply["error"]["code"], -32602)
        self.assertIn("missing argument", reply["error"]["message"])

    def test_wrongly_typed_argument_is_invalid_params(self):
        reply = rpc(
            self.server,
            "tools/call",
            {"name": "gameright_doc", "arguments": {"op": "changelog", "action": 5}},
        )
        self.assertEqual(reply["error"]["code"], -32602)

    def test_unknown_argument_is_invalid_params(self):
        reply = rpc(
            self.server,
            "tools/call",
            {"name": "gameright_doc", "arguments": {"op": "changelog", "action": "next", "bogus": 1}},
        )
        self.assertEqual(reply["error"]["code"], -32602)
        self.assertIn("no argument", reply["error"]["message"])

    def test_out_of_choices_argument_is_invalid_params(self):
        reply = rpc(
            self.server,
            "tools/call",
            {"name": "gameright_doc", "arguments": {"op": "changelog", "action": "explode"}},
        )
        self.assertEqual(reply["error"]["code"], -32602)


class ServerRootTests(ServerTestCase):
    def test_initialize_names_the_shape_in_its_instructions(self):
        reply = rpc(self.server, "initialize", {"protocolVersion": "2024-11-05"})
        instructions = reply["result"]["instructions"]
        self.assertIn("root tools", instructions)
        self.assertIn("orient", instructions)

    def test_server_info_names_the_server_and_the_surface(self):
        result = call_tool(self.server, "gameright_server", {"op": "server_info"})
        info = json.loads(result_text(result))
        self.assertEqual(info["name"], "gameright")
        self.assertEqual(info["surface"], "roots-actions")
        self.assertIn("gameright_doc", info["roots"])
        self.assertIn("gameright_server", info["roots"])

    def test_orient_without_arguments_maps_every_root(self):
        result = call_tool(self.server, "gameright_server", {"op": "orient"})
        text = result_text(result)
        for group in {c.group for c in self.registry.commands()}:
            self.assertIn(f"gameright_{group}", text)
        self.assertIn("gameright_server", text)

    def test_orient_with_a_root_lists_its_ops_with_their_help(self):
        result = call_tool(
            self.server, "gameright_server", {"op": "orient", "root": "gameright_doc"}
        )
        text = result_text(result)
        command = self.registry.get("doc", "changelog")
        self.assertIn(f"- changelog — {command.help}", text)

    def test_orient_accepts_a_group_name_for_the_root(self):
        result = call_tool(
            self.server, "gameright_server", {"op": "orient", "root": "doc"}
        )
        self.assertIn("changelog", result_text(result))

    def test_orient_with_root_and_operation_serves_the_schema(self):
        result = call_tool(
            self.server,
            "gameright_server",
            {"op": "orient", "root": "gameright_doc", "operation": "changelog"},
        )
        text = result_text(result)
        self.assertIn("doc changelog", text)
        schema = json.loads(text.rsplit("\n\n", 1)[1])
        self.assertIn("action", schema["properties"])
        self.assertIn("action", schema["required"])

    def test_orient_refuses_an_unknown_root_in_plain_words(self):
        reply = rpc(
            self.server,
            "tools/call",
            {"name": "gameright_server", "arguments": {"op": "orient", "root": "nope"}},
        )
        self.assertEqual(reply["error"]["code"], -32602)
        self.assertIn("no root 'nope'", reply["error"]["message"])

    def test_orient_refuses_an_operation_without_a_root(self):
        reply = rpc(
            self.server,
            "tools/call",
            {
                "name": "gameright_server",
                "arguments": {"op": "orient", "operation": "changelog"},
            },
        )
        self.assertEqual(reply["error"]["code"], -32602)


@requires_full_surface
class OpArgumentProjectionTests(ServerTestCase):
    """`media clip`'s own argument is named `op`: on a root call it
    rides as `clip_op` (the dispatch `op` selects the command), and
    the server validates and dispatches under the command's own key
    names (issue #524's one projection exception)."""

    def test_clip_op_validates_under_its_projected_key(self):
        reply = rpc(
            self.server,
            "tools/call",
            {
                "name": "gameright_media",
                "arguments": {"op": "clip", "clip_op": "bogus"},
            },
        )
        self.assertEqual(reply["error"]["code"], -32602)
        self.assertIn("clip_op", reply["error"]["message"])

    def test_orient_serves_clips_schema_under_the_projected_key(self):
        result = call_tool(
            self.server,
            "gameright_server",
            {"op": "orient", "root": "gameright_media", "operation": "clip"},
        )
        text = result_text(result)
        schema = json.loads(text.rsplit("\n\n", 1)[1])
        self.assertIn("clip_op", schema["properties"])
        self.assertNotIn("op", schema["properties"])
        self.assertEqual(schema["properties"]["clip_op"]["enum"][0], "info")

    def test_the_media_root_index_names_the_projection(self):
        tools = {t["name"]: t for t in rpc(self.server, "tools/list")["result"]["tools"]}
        self.assertIn("clip_op", tools["gameright_media"]["description"])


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
        groups = {c.group for c in self.registry.commands()}
        self.assertEqual(len(replies[1]["result"]["tools"]), len(groups) + 1)


if __name__ == "__main__":
    unittest.main()
