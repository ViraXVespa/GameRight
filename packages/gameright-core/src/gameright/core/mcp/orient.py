from __future__ import annotations
import json
import traceback
from .. import __version__, contract, generate, judge, mcpdecl, outputstore
from ..registry import Command, Context, Registry
from .protocol_version import INSTRUCTIONS, PROTOCOL_VERSION, READ_ONLY_MESSAGE, SURFACE, _ParamsError, _UnknownMethod
from .dispatch import _dispatch, _plain, _unproject
from .access_3 import _validate, command_writes


class ServerOrient:
    def _orient(self, root: str | None, operation: str | None) -> dict:
        """The discovery map, composed from the live registry.

        No root: every root with its purpose and op count. A root:
        its ops with their full help. A root and an operation: the
        op's full help and its complete input schema — the per-op
        schemas the flat list used to broadcast, served on demand.
        Rendered from the registry the server dispatches from, so
        the map cannot go stale.
        """
        purposes = dict(self.registry.groups())
        tools, op_schemas, roots = self._effective()
        tool_names = [t["name"] for t in tools]
        if root is None:
            if operation is not None:
                raise _ParamsError("orient needs a root with an operation")
            lines = [
                "This server serves root tools (roots×actions): call a "
                "root with `op` set to a command name and that "
                "command's arguments beside it.",
                "",
            ]
            if self._registration is not None:
                reg = self._registration
                lines.append(
                    f"This session stands registered at step "
                    f"{reg['step']} ({reg['unit']}); the map below is "
                    f"that step's configured surface — its unit's "
                    f"declared set plus the substrate (GR #3059)."
                )
                lines.append("")
            for name in tool_names:
                if name == generate.SERVER_ROOT:
                    lines.append(
                        f"{name} — the server itself: orient (this map), "
                        f"server_info (version and distance from "
                        f"origin/main), register_step and step_record "
                        f"(the step registration, GR #3059)."
                    )
                    continue
                group = roots[name]
                lines.append(
                    f"{name} — {purposes[group]} "
                    f"({len(op_schemas[name])} ops)"
                )
            return {"content": [{"type": "text", "text": "\n".join(lines)}]}
        if root == generate.SERVER_ROOT:
            if operation is not None and operation not in generate.SERVER_OPS:
                raise _ParamsError(
                    f"the {generate.SERVER_ROOT} tool has no operation "
                    f"{operation!r}; its operations are: "
                    f"{', '.join(generate.SERVER_OPS)}"
                )
            tool = next(
                t for t in self._tool_list if t["name"] == generate.SERVER_ROOT
            )
            return {"content": [{"type": "text", "text": tool["description"]}]}
        group = roots.get(root)
        if group is None and root in roots.values():
            group = root
            root = generate.root_name(group)
        if group is None:
            raise _ParamsError(
                f"no root {root!r}: the roots are "
                f"{', '.join(tool_names)}"
            )
        commands = {
            c.name: c for c in self.registry.commands(group)
            if c.name in op_schemas[root]
        }
        if operation is None:
            lines = [f"{root} — {purposes[group]}", ""]
            for command in commands.values():
                lines.append(f"- {command.name} — {command.help}")
            return {"content": [{"type": "text", "text": "\n".join(lines)}]}
        command = commands.get(operation)
        if command is None:
            raise _ParamsError(
                f"the {root} tool has no operation {operation!r}; "
                f"its operations are: {', '.join(commands)}"
            )
        text = (
            f"{command.id} — {command.help}\n\n"
            f"Call {root} with `op` set to {operation!r} and these "
            f"arguments beside it:\n\n"
            + json.dumps(op_schemas[root][operation], indent=2)
        )
        return {"content": [{"type": "text", "text": text}]}
