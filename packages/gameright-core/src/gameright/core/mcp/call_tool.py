from __future__ import annotations
import json
import traceback
from .. import __version__, contract, generate, judge, mcpdecl, outputstore
from ..registry import Command, Context, Registry
from .protocol_version import INSTRUCTIONS, PROTOCOL_VERSION, READ_ONLY_MESSAGE, SURFACE, _ParamsError, _UnknownMethod
from .dispatch import _dispatch, _plain, _unproject
from .access_3 import _validate, command_writes
from . import scopes as _scopes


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
        # Resolution stands against the full surface: a
        # registered session's out-of-set call must reach
        # the scope refusal below (in plain words, with
        # its finding recorded), not die here as an
        # unknown operation — the effective surface
        # governs tools/list and orient, the scope check
        # governs the call.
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
        _validate(self._op_schemas[name][op], rest)
        call_args = _unproject(command, rest)
        if self._registration is not None:
            # The registration's scope (GR #3059): a call
            # outside the reported step's set is refused
            # in plain words and recorded as a finding —
            # the record carries both facts, the reported
            # step and the command's declared units, so
            # the honing programme can weigh whether the
            # call or the set was wrong.
            allowed = _scopes.effective_commands(
                self.registry, self._registration["step"])
            if command.id not in allowed:
                declared = _scopes.units_for(
                    self.registry, command.id)
                self._call_record.append({
                    "command": command.id,
                    "step": self._registration["step"],
                    "outcome": "refused-out-of-set",
                    "declared_units": list(declared),
                })
                where = (
                    "declared for "
                    + ", ".join(
                        f"{u} ({_scopes.UNIT_NAMES[u]})"
                        for u in declared)
                    if declared else
                    "declared for no unit's set")
                return {
                    "content": [{
                        "type": "text",
                        "text": (
                            f"{command.id} stands outside this "
                            f"session's registered step "
                            f"{self._registration['step']} "
                            f"({_scopes.UNIT_NAMES[self._registration['step']]}): "
                            f"the command is {where}. Register the "
                            f"step the work stands on through "
                            f"gameright_server op register_step, or "
                            f"work the step the session stands "
                            f"registered under."),
                    }],
                    "isError": True,
                }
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
            if self._registration is not None:
                self._call_record.append({
                    "command": command.id,
                    "step": self._registration["step"],
                    "outcome": "refused-read-only",
                    "declared_units": list(_scopes.units_for(
                        self.registry, command.id)),
                })
            return {
                "content": [
                    {"type": "text", "text": f"{command.id}: {READ_ONLY_MESSAGE}"}
                ],
                "isError": True,
            }
        try:
            result = _dispatch(self.registry, command, call_args)
        except _ParamsError:
            raise
        except Exception as exc:  # keep the server alive; traceback to stderr
            traceback.print_exc()
            return {"content": [{"type": "text", "text": _plain(exc)}], "isError": True}
        if self._registration is not None:
            self._call_record.append({
                "command": command.id,
                "step": self._registration["step"],
                "outcome": (
                    "served-with-error" if result.get("isError")
                    else "served"),
                "declared_units": list(_scopes.units_for(
                    self.registry, command.id)),
            })
        return result
