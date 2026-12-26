"""stdio JSON-RPC loop for the progressive door."""

from __future__ import annotations

import json
import sys
from typing import TextIO

from .. import mcp
from ..registry import Registry
from . import dispatch
from .table import CHECK, LOOKUP, PROTOCOL

_ARGS = {
    "type": "object",
    "description": "Arguments of the underlying command, by its own argument names.",
}

TOOLS = [
    {
        "name": "lookup",
        "description": "Read repo code and docs through an existing look/doc command. "
        "action: " + ", ".join(LOOKUP) + ". Omit action to list them. args: the command's arguments.",
        "inputSchema": {
            "type": "object",
            "properties": {"action": {"type": "string", "enum": list(LOOKUP)}, "args": _ARGS},
        },
        "annotations": {"readOnlyHint": True},
    },
    {
        "name": "check",
        "description": "Run one check: target is a prove command (" + ", ".join(CHECK)
        + "). Omit target to list them. args: the command's arguments.",
        "inputSchema": {
            "type": "object",
            "properties": {"target": {"type": "string", "enum": list(CHECK)}, "args": _ARGS},
        },
        "annotations": {"readOnlyHint": True},
    },
    {
        "name": "protocol",
        "description": "What to do now. action=now (default) lists the doors; door=<name> prints a door card; "
        "job=<door.job> prints a job card with its doc headings; packet target=<area> assembles a context packet.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": list(PROTOCOL)},
                "door": {"type": "string"},
                "job": {"type": "string"},
                "target": {"type": "string"},
                "args": _ARGS,
            },
        },
        "annotations": {"readOnlyHint": True},
    },
]

_HANDLERS = {"lookup": dispatch.lookup, "check": dispatch.check, "protocol": dispatch.protocol}


class ProgressiveServer:
    def __init__(self, registry: Registry) -> None:
        self.registry = registry

    def handle(self, line: str) -> str | None:
        try:
            msg = json.loads(line)
        except ValueError:
            return json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}})
        mid = msg.get("id")
        if mid is None:
            return None
        method = msg.get("method")
        params = msg.get("params") or {}
        if method == "initialize":
            result: object = {
                "protocolVersion": mcp.PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "gameright-progressive", "version": mcp.__version__},
                "instructions": "Three read-only tools: lookup, check, protocol. Each runs an existing gameright command.",
            }
        elif method == "ping":
            result = {}
        elif method == "tools/list":
            result = {"tools": TOOLS}
        elif method == "tools/call":
            name = params.get("name") if isinstance(params, dict) else None
            if name not in _HANDLERS:
                return self._error(mid, -32602, f"no tool {name!r}: this door serves lookup, check, protocol")
            arguments = params.get("arguments") or {}
            if not isinstance(arguments, dict):
                return self._error(mid, -32602, "arguments must be an object")
            result = _HANDLERS[name](self.registry, arguments)
        else:
            return self._error(mid, -32601, f"no such method {method!r}")
        return json.dumps({"jsonrpc": "2.0", "id": mid, "result": result})

    @staticmethod
    def _error(mid: object, code: int, message: str) -> str:
        return json.dumps({"jsonrpc": "2.0", "id": mid, "error": {"code": code, "message": message}})


def serve_progressive(registry: Registry, inp: TextIO | None = None, out: TextIO | None = None) -> int:
    server = ProgressiveServer(registry)
    inp = sys.stdin if inp is None else inp
    out = sys.stdout if out is None else out
    for line in inp:
        if not line.strip():
            continue
        response = server.handle(line)
        if response is not None:
            out.write(response + "\n")
            out.flush()
    return 0
