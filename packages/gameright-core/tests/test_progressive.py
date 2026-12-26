"""The progressive MCP door: lookup, check, protocol over existing commands."""
from __future__ import annotations

import io
import json
import unittest

from gameright.core import mcp
from gameright.core.progressive import dispatch
from gameright.core.progressive.server import TOOLS, serve_progressive
from gameright.core.progressive.table import CHECK, LOOKUP
from gameright.core.registry import load_registry


def _serve(lines: list[dict]) -> list[dict]:
    inp = io.StringIO("".join(json.dumps(m) + "\n" for m in lines))
    out = io.StringIO()
    serve_progressive(load_registry(), inp, out)
    return [json.loads(l) for l in out.getvalue().splitlines()]


def _call(i: int, name: str, **arguments: object) -> dict:
    return {"jsonrpc": "2.0", "id": i, "method": "tools/call", "params": {"name": name, "arguments": arguments}}


class ProgressiveDoor(unittest.TestCase):
    def test_lists_three_read_only_tools(self) -> None:
        replies = _serve([{"jsonrpc": "2.0", "id": 1, "method": "tools/list"}])
        tools = replies[0]["result"]["tools"]
        self.assertEqual([t["name"] for t in tools], ["lookup", "check", "protocol"])
        self.assertTrue(all(t["annotations"]["readOnlyHint"] for t in tools))
        self.assertEqual(len(TOOLS), 3)

    def test_each_tool_runs_an_existing_command(self) -> None:
        replies = _serve([
            _call(1, "lookup", action="stat", args={"target": "README.md"}),
            _call(2, "check", target="word-ban"),
            _call(3, "protocol"),
        ])
        texts = [r["result"]["content"][0]["text"] for r in replies]
        self.assertIn("README.md", texts[0])
        self.assertIn("RESULT", texts[1])
        self.assertIn("doors", texts[2])

    def test_unknown_and_missing_names_refuse(self) -> None:
        replies = _serve([
            _call(1, "lookup", action="nope"),
            _call(2, "check", target="baselines"),
            _call(3, "protocol", action="door"),
            _call(4, "write"),
        ])
        for r in replies[:3]:
            self.assertTrue(r["result"].get("isError"), r)
        self.assertIn("error", replies[3])

    def test_every_mapped_command_exists_and_reads(self) -> None:
        registry = load_registry()
        mapped = [(cid, fixed) for cid, fixed in LOOKUP.values()]
        mapped += [("prove " + t, {}) for t in CHECK]
        for cid, fixed in mapped:
            group, _, name = cid.partition(" ")
            command = registry.get(group, name)
            self.assertFalse(mcp.command_writes(command, fixed), cid)

    def test_write_forms_are_refused(self) -> None:
        registry = load_registry()
        result = dispatch.run(registry, "doc code-map", {}, {"action": "sync"})
        self.assertTrue(result["isError"])
        self.assertIn("read-only", result["content"][0]["text"])


if __name__ == "__main__":
    unittest.main()
