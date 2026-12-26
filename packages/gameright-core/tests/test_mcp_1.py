from mcpkit import *  # noqa: F401,F403
import json
from pathlib import Path
from gameright.core import mcp
from mcpkit import ServerTestCase, call_tool, result_text, rpc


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
