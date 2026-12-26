from __future__ import annotations
import json
import traceback
from .. import __version__, contract, generate, judge, mcpdecl, outputstore
from ..registry import Command, Context, Registry
from .protocol_version import INSTRUCTIONS, PROTOCOL_VERSION, READ_ONLY_MESSAGE, SURFACE, _ParamsError, _UnknownMethod
from .dispatch import _dispatch, _plain, _unproject
from .access_3 import _validate, command_writes
from .call_tool import ServerCallTool
from .orient import ServerOrient


class Server(ServerCallTool, ServerOrient):
    """One MCP session: the generated root list, the read-only gate, the protocol."""

    def __init__(self, registry: Registry, write: bool = False) -> None:
        self.registry = registry
        self.write = bool(write)
        # The tool list is rendered once, here: the per-op schemas
        # derive from the same registry rendering, and tools/list
        # answers with the list, instead of re-rendering the
        # registry on every request.
        self._tool_list = generate.mcp_tools(registry)
        self._op_schemas = generate.mcp_op_schemas(registry)
        self._roots: dict[str, str] = {}
        for group, _purpose in registry.groups():
            if registry.commands(group):
                self._roots[generate.root_name(group)] = group

    def _root_names(self) -> list[str]:
        return [t["name"] for t in self._tool_list]

    def _error(self, mid: object, code: int, message: str) -> str:
        return json.dumps(
            {"jsonrpc": "2.0", "id": mid, "error": {"code": code, "message": message}}
        )

    def _call(self, method: str, params: object) -> object:
        """One request's result (raises _ParamsError for argument problems)."""
        if method == "initialize":
            return {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "gameright", "version": __version__},
                "instructions": INSTRUCTIONS,
            }
        if method == "ping":
            return {}
        if method == "tools/list":
            return {"tools": self._tool_list}
        if method == "tools/call":
            return self._call_tool(params)
        raise _UnknownMethod(f"no such method {method!r}")


    # ---- the server root: orient and server_info --------------------

    def _call_server(self, arguments: dict) -> dict:
        op = arguments.get("op")
        if op is None:
            raise _ParamsError(
                f"{generate.SERVER_ROOT} needs an op: one of "
                f"{', '.join(generate.SERVER_OPS)}"
            )
        if op not in generate.SERVER_OPS:
            raise _ParamsError(
                f"the {generate.SERVER_ROOT} tool has no operation "
                f"{op!r}; its operations are: "
                f"{', '.join(generate.SERVER_OPS)}"
            )
        rest = {k: v for k, v in arguments.items() if k != "op"}
        if op == "server_info":
            if rest:
                raise _ParamsError("server_info takes no arguments beside op")
            from .. import mcpfresh

            text = json.dumps(
                {
                    "name": "gameright",
                    "version": __version__,
                    "surface": SURFACE,
                    "roots": self._root_names(),
                    "freshness": mcpfresh.read_serve(),
                },
                indent=2,
            )
            return {"content": [{"type": "text", "text": text}]}
        for key in rest:
            if key not in ("root", "operation"):
                raise _ParamsError(f"no argument {key!r}")
            if not isinstance(rest[key], str):
                raise _ParamsError(f"arguments.{key} must be words")
        return self._orient(rest.get("root"), rest.get("operation"))


    def handle(self, line: str) -> str | None:
        """One input line: the response line, or None for a notification."""
        try:
            msg = json.loads(line)
        except ValueError:
            return self._error(None, -32700, "not JSON: send one JSON message per line")
        if not isinstance(msg, dict):
            return self._error(None, -32600, "a message must be an object")
        method = msg.get("method")
        if not isinstance(method, str):
            return self._error(msg.get("id"), -32600, "a message needs a method")
        mid = msg.get("id")
        if mid is None:
            return None  # a notification: no answer
        try:
            result = self._call(method, msg.get("params") or {})
        except _UnknownMethod as exc:
            return self._error(mid, -32601, str(exc))
        except _ParamsError as exc:
            return self._error(mid, -32602, str(exc))
        return json.dumps({"jsonrpc": "2.0", "id": mid, "result": result})
