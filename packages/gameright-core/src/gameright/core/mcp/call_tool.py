from __future__ import annotations
import json
import traceback
from .. import __version__, contract, generate, judge, mcpdecl, outputstore
from ..registry import Command, Context, Registry
from .protocol_version import INSTRUCTIONS, PROTOCOL_VERSION, READ_ONLY_MESSAGE, SURFACE, _ParamsError, _UnknownMethod
from .dispatch import _dispatch, _plain, _unproject
from .access_3 import _validate, command_writes


class ServerCallTool:
    def _call_tool(self, params: object) -> dict:
        if not isinstance(params, dict):
            raise _ParamsError("tools/call needs an object with name and arguments")
        name = params.get("name")
        if not isinstance(name, str):
            raise _ParamsError("tools/call needs a tool name")
        arguments = params.get("arguments") or {}
        if not isinstance(arguments, dict):
            raise _ParamsError("arguments must be an object")
        if name == generate.SERVER_ROOT:
            return self._call_server(arguments)
        group = self._roots.get(name)
        if group is None:
            raise _ParamsError(
                f"no tool {name!r}: this server serves root tools — "
                f"{', '.join(self._root_names())}. Call a root with "
                f"`op` set to a command name; `gameright_server` op "
                f"`orient` maps the surface."
            )
        ops = self._op_schemas[name]
        op = arguments.get("op")
        if op is None:
            raise _ParamsError(
                f"{name} needs an op: one of {', '.join(ops)}"
            )
        if not isinstance(op, str) or op not in ops:
            raise _ParamsError(
                f"the {name} tool has no operation {op!r}; "
                f"its operations are: {', '.join(ops)}"
            )
        command = self.registry.get(group, op)
        rest = {k: v for k, v in arguments.items() if k != "op"}
        _validate(ops[op], rest)
        call_args = _unproject(command, rest)
        if command.id == "doc mcp":
            return {
                "content": [
                    {
                        "type": "text",
                        "text": "gameright doc mcp is the MCP server itself; "
                        "it cannot be called through the server.",
                    }
                ],
                "isError": True,
            }
        if command.id == "status landing-check":
            return {
                "content": [
                    {
                        "type": "text",
                        "text": "gameright status landing-check executes "
                        "the commands a tree's own landing declaration "
                        "names; it is a local CLI surface and cannot be "
                        "called through the server.",
                    }
                ],
                "isError": True,
            }
        # A stated MCP tool (issue #998) carries its access
        # class in its record — the server's own readOnlyHint at
        # enumeration, else write — and that record governs its
        # posture here, as the ACCESS table governs native commands.
        route = mcpdecl.routes_for(self.registry).get(command.id)
        if route is not None:
            writes = route.tool.access == "write"
        else:
            writes = command_writes(command, call_args)
        if not self.write and writes:
            return {
                "content": [
                    {"type": "text", "text": f"{command.id}: {READ_ONLY_MESSAGE}"}
                ],
                "isError": True,
            }
        try:
            return _dispatch(self.registry, command, call_args)
        except _ParamsError:
            raise
        except Exception as exc:  # keep the server alive; traceback to stderr
            traceback.print_exc()
            return {"content": [{"type": "text", "text": _plain(exc)}], "isError": True}
