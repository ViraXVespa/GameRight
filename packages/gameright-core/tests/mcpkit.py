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
