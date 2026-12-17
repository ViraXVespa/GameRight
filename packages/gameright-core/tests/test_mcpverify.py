"""``doc mcp-verify`` tests: the mechanized attach-and-verify check.

The judge tests feed canned server answers — the planted shapes
of the #583 measurement batch that used to grade the retired
skill by hand (a generated catalogue planted stale: one root
absent, one root an op short; a server of another version) —
through the pure comparison and pin its verdicts. The handler
tests run the real command end to end: a scratch tree whose
generated catalogue is rendered from the loaded registry (so the
shape holds on any install, core-only included), the same tree
planted stale, and the plain refusals.
"""
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import cli, generate, mcpverify, platformfact
from gameright.core.registry import load_registry


def _tool(name: str, ops: list[str]) -> dict:
    return {
        "name": name,
        "description": f"{name} root",
        "inputSchema": {
            "type": "object",
            "properties": {"op": {"type": "string", "enum": list(ops)}},
            "required": ["op"],
        },
    }


def _tools() -> list[dict]:
    return [
        _tool("gameright_doc", ["changelog", "skills", "mcp-verify"]),
        _tool("gameright_status", ["packet", "report"]),
        _tool("gameright_sweep", ["surface"]),
        _tool("gameright_server", ["orient", "server_info"]),
    ]


def _call_result(text: str, is_error: bool = False) -> dict:
    return {"result": {"content": [{"type": "text", "text": text}],
                       "isError": is_error}}


def _responses(server_version: str = "1.0.0", surface: str = "roots-actions",
               probe: dict | None = None) -> dict[int, dict]:
    info = {
        "name": "gameright",
        "version": server_version,
        "surface": surface,
        "roots": [t["name"] for t in _tools()],
    }
    orient = "\n".join([
        "gameright_doc — the doc group (3 ops)",
        "gameright_status — the status group (2 ops)",
        "gameright_sweep — the sweep group (1 ops)",
        "gameright_server — the server itself: orient (this map) "
        "and server_info.",
    ])
    return {
        1: {"result": {"serverInfo": {"name": "gameright",
                                      "version": server_version}}},
        2: {"result": {"tools": _tools()}},
        3: _call_result(json.dumps(info)),
        4: _call_result(orient),
        5: probe if probe is not None else _call_result(
            "Bundled agent skills — load one whole"),
    }


class JudgeTests(unittest.TestCase):
    def judge(self, responses, tree_tools, version="1.0.0"):
        return mcpverify.judge(responses, tree_tools, version, write=False)

    def test_a_matching_attachment_verifies(self):
        lines, fields = self.judge(_responses(), _tools())
        self.assertEqual(fields["lag"], "none")
        self.assertEqual(fields["problems"], "none")
        self.assertTrue(any("no lag" in line for line in lines))

    def test_the_planted_stale_catalogue_is_named_item_by_item(self):
        # The #583 batch's fixture shape: the tree's file is
        # missing the gameright_sweep root and carries
        # gameright_status one op short.
        tree_tools = []
        for tool in _tools():
            if tool["name"] == "gameright_sweep":
                continue
            if tool["name"] == "gameright_status":
                tool = _tool("gameright_status", ["packet"])
            tree_tools.append(tool)
        lines, fields = self.judge(_responses(), tree_tools)
        text = "\n".join(lines)
        self.assertEqual(fields["lag"], "catalogue")
        self.assertIn("gameright_sweep", text)
        self.assertIn("gameright_status: served 2, catalogue 1", text)
        self.assertIn("the tree's generated catalogue is the stale side",
                      text)

    def test_a_version_difference_names_the_server_as_the_lag(self):
        lines, fields = self.judge(
            _responses(server_version="0.9.0"), _tools())
        self.assertEqual(fields["lag"], "version")
        self.assertIn("the server is the lagging side", "\n".join(lines))

    def test_the_server_root_count_comes_from_its_catalogue_enum(self):
        lines, _fields = self.judge(_responses(), _tools())
        self.assertTrue(any(
            "gameright_server serves 2 ops" in line for line in lines))

    def test_a_flat_server_reads_as_another_builds_surface(self):
        responses = _responses()
        responses[2] = {"result": {"tools": [
            t for t in _tools() if t["name"] != "gameright_server"]}}
        responses[3] = {"error": {"code": -32602,
                                  "message": "no tool 'gameright_server'"}}
        tree_tools = [t for t in _tools()
                      if t["name"] != "gameright_server"]
        lines, fields = self.judge(responses, tree_tools)
        self.assertIn("surface", fields["problems"])
        self.assertIn("flat", "\n".join(lines))

    def test_a_failed_probe_is_named_not_skipped(self):
        probe = _call_result("doc skills refused", is_error=True)
        _lines, fields = self.judge(_responses(probe=probe), _tools())
        self.assertIn("probe", fields["problems"])

    def test_no_initialize_answer_refuses(self):
        with self.assertRaises(mcpverify._Refusal):
            self.judge({}, _tools())


class HandlerTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def write_catalogue(self, tools: list[dict]) -> None:
        generated = self.root / "generated"
        generated.mkdir(parents=True, exist_ok=True)
        (generated / "mcp_tools.json").write_text(
            json.dumps({"producer": {}, "tools": tools}), encoding="utf-8")

    def run_verify(self, *extra: str):
        stream = io.StringIO()
        code = cli.main(
            ["doc", "mcp-verify", "--root", str(self.root), *extra],
            stream=stream, log_root=self.root)
        return code, stream.getvalue().splitlines()

    def test_the_real_server_verifies_against_a_rendered_catalogue(self):
        tools = generate.mcp_tools(load_registry())
        self.write_catalogue(tools)
        code, lines = self.run_verify()
        self.assertEqual(code, 0, "\n".join(lines))
        self.assertTrue(any("verdict: verified" in line for line in lines))
        self.assertTrue(lines[-1].startswith("RESULT PASS"))

    def test_a_planted_stale_catalogue_fails_with_the_diff_named(self):
        tools = generate.mcp_tools(load_registry())
        dropped = tools[0]["name"]
        self.write_catalogue(tools[1:])
        code, lines = self.run_verify()
        self.assertEqual(code, 1)
        text = "\n".join(lines)
        self.assertIn(dropped, text)
        self.assertIn("the tree's generated catalogue is the stale side",
                      text)
        self.assertTrue(lines[-1].startswith("RESULT FAIL"))

    def test_a_missing_catalogue_refuses_without_a_verdict(self):
        code, lines = self.run_verify()
        self.assertEqual(code, 1)
        text = "\n".join(lines)
        self.assertIn("nothing was verified", text)
        self.assertNotIn("verdict:", text)

    def test_an_unstartable_server_refuses_without_a_verdict(self):
        self.write_catalogue(generate.mcp_tools(load_registry()))
        code, lines = self.run_verify(
            "--server", "nonexistent-server-binary-mcpverify")
        self.assertEqual(code, 1)
        text = "\n".join(lines)
        self.assertIn("could not start the MCP server", text)
        self.assertNotIn("verdict:", text)

    def test_the_server_command_splits_by_the_windows_grammar(self):
        # Issue #946: the --server command is split with the
        # platform's grammar — under the Windows grammar the
        # backslash path stays one argument, and the refusal
        # names the command as split (backslashes intact,
        # where the POSIX split would eat them).
        self.write_catalogue(generate.mcp_tools(load_registry()))
        with mock.patch.object(
                platformfact, "detect_platform", lambda: "windows"):
            code, lines = self.run_verify(
                "--server", "C:\\tools\\server.exe --serve")
        self.assertEqual(code, 1)
        text = "\n".join(lines)
        self.assertIn(
            "could not start the MCP server "
            "(C:\\tools\\server.exe --serve)", text)
        self.assertNotIn("verdict:", text)

    def test_the_probe_is_read_class_in_the_registry(self):
        # The probe may never be a write-class call: the registry's
        # own classification is the guard, checked in the suite as
        # the handler checks it in the run.
        from gameright.core import mcp
        command = load_registry().get("doc", mcpverify.PROBE_OP)
        self.assertFalse(mcp.command_writes(command, {}))

if __name__ == "__main__":
    unittest.main()
