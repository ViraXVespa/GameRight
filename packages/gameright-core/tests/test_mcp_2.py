from mcpkit import *  # noqa: F401,F403
import io
import json
import unittest
from gameright.core import mcp
from gameright.core.registry import GROUP_NAMES, load_registry
from mcpkit import ServerTestCase, call_tool, requires_full_surface, result_text, rpc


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
