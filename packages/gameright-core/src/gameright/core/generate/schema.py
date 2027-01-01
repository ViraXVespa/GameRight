from __future__ import annotations
from ..registry import Arg, Command, Registry, load_registry


_JSON_TYPES = {"str": "string", "int": "integer", "float": "number"}


def _typed(arg: Arg, value: object) -> object:
    if arg.type == "int":
        return int(value)  # type: ignore[arg-type]
    if arg.type == "float":
        return float(value)  # type: ignore[arg-type]
    return value


def _arg_schema(arg: Arg) -> dict:
    if arg.kind == "flag":
        schema: dict = {"type": "boolean", "default": False}
    elif arg.many:
        schema = {"type": "array", "items": {"type": _JSON_TYPES[arg.type]}}
    else:
        schema = {"type": _JSON_TYPES[arg.type]}
    if arg.choices:
        enum = [_typed(arg, c) for c in arg.choices]
        if arg.many:
            schema["items"] = {"type": _JSON_TYPES[arg.type], "enum": enum}
        else:
            schema["enum"] = enum
    if arg.kind == "option" and not arg.many and arg.default is not None:
        schema["default"] = _typed(arg, arg.default)
    if arg.help:
        schema["description"] = arg.help
    return schema


def _command_schema(command: Command) -> dict:
    """One command's input schema, exactly as the flat list served it."""
    properties: dict = {}
    required: list[str] = []
    for arg in command.args:
        key = arg.name.replace("-", "_")
        properties[key] = _arg_schema(arg)
        if (arg.kind == "positional" and not arg.optional) or (
            arg.kind == "option" and arg.required
        ):
            required.append(key)
    input_schema: dict = {"type": "object", "properties": properties}
    if required:
        input_schema["required"] = required
    return input_schema


#: The server root: not a registry group — the server's own discovery
#: surface (``orient`` / ``server_info``), DepthDriver #563's shape.
#: It is served by the MCP server, never registered as a command; a
#: test pins the registry's command count against it staying out.
SERVER_ROOT = "gameright_server"


SERVER_OPS = ("orient", "server_info", "register_step", "step_record")


def root_name(group: str) -> str:
    """The MCP root tool name for a phase group."""
    return f"gameright_{group}"


def mcp_argument_key(command: Command, arg: Arg) -> str:
    """The key a command's argument carries in the MCP projection.

    Almost always the argument's own name (dashes as underscores) —
    the one exception is an argument itself named ``op`` (today only
    ``media clip``'s): ``op`` selects the command on a root call, so
    the command's own ``op`` rides as ``<command>_op`` (``clip_op``)
    and the server translates it back before validation, the ACCESS
    gate and dispatch, which all see the command's own key names.
    """
    key = arg.name.replace("-", "_")
    if key == "op":
        return f"{command.name.replace('-', '_')}_op"
    return key


def mcp_op_schema(command: Command) -> dict:
    """The schema one op serves under its root: the command's own
    schema, generated exactly as the flat list generated it, with
    any ``op``-named argument projected per ``mcp_argument_key``."""
    schema = _command_schema(command)
    renamed = [
        (arg.name.replace("-", "_"), mcp_argument_key(command, arg))
        for arg in command.args
        if mcp_argument_key(command, arg) != arg.name.replace("-", "_")
    ]
    if not renamed:
        return schema
    properties = {}
    for arg in command.args:
        key = arg.name.replace("-", "_")
        properties[mcp_argument_key(command, arg)] = schema["properties"][key]
    schema = dict(schema)
    schema["properties"] = properties
    if "required" in schema:
        schema["required"] = [
            dict(renamed).get(key, key) for key in schema["required"]
        ]
    return schema


def mcp_op_schemas(registry: Registry) -> dict[str, dict[str, dict]]:
    """{root name: {op name: input schema}} — the per-op schemas the
    server's ``orient`` op serves on demand and dispatch validates
    against, rendered from the same registry as the root list."""
    result: dict[str, dict[str, dict]] = {}
    for group, _purpose in registry.groups():
        commands = registry.commands(group)
        if not commands:
            continue
        result[root_name(group)] = {c.name: mcp_op_schema(c) for c in commands}
    return result


def _op_index_line(command: Command) -> str:
    line = f"- {command.name} — {command.help}"
    for arg in command.args:
        key = mcp_argument_key(command, arg)
        if key != arg.name.replace("-", "_"):
            line += (
                f" (its own `{arg.name}` argument is passed as `{key}`: "
                f"`op` selects the command)"
            )
    return line


def _root_tool(group: str, purpose: str, commands: list[Command]) -> dict:
    index = "\n".join(_op_index_line(c) for c in commands)
    description = (
        f"{purpose}\n\n"
        f"One root for the {group} commands: call it with `op` set to "
        f"a command name and that command's arguments beside it. "
        f"`gameright_server` op `orient` serves any op's full input "
        f"schema.\n\n"
        f"Operations:\n{index}"
    )
    return {
        "name": root_name(group),
        "description": description,
        "inputSchema": {
            "type": "object",
            "properties": {
                "op": {
                    "type": "string",
                    "enum": [c.name for c in commands],
                    "description": "the command to run",
                }
            },
            "required": ["op"],
        },
    }


def _server_tool() -> dict:
    return {
        "name": SERVER_ROOT,
        "description": (
            "The server itself: its discovery map and its identity.\n\n"
            "Operations:\n"
            "- orient — the map of this server's surface, composed from "
            "the live registry: with no arguments, every root with its "
            "purpose and op count; with `root`, that root's ops with "
            "their full help; with `root` and `operation`, that op's "
            "full help and complete input schema.\n"
            "- server_info — the server's name, version, surface shape, "
            "and its distance from origin/main.\n"
            "- register_step — the calling agent reports the protocol "
            "step it stands on (GR #3059, design statements 120 and 132): "
            "its unit letter, and its form as stated facts kept apart — "
            "the assignment it works, the routing it runs under, the "
            "phase it stands in. After registering, the session's tool "
            "surface is that unit's declared set plus the substrate, and "
            "every call is recorded against the step standing at the "
            "call.\n"
            "- step_record — the session's record read: the reported "
            "step and form, the effective set, and the calls observed, "
            "with out-of-set findings carrying both facts — the "
            "reported step, and the called command's declared units."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "op": {
                    "type": "string",
                    "enum": list(SERVER_OPS),
                    "description": "the server operation to run",
                },
                "root": {
                    "type": "string",
                    "description": "orient: a root name (gameright_doc) "
                    "or its group name (doc); omit for the whole map",
                },
                "operation": {
                    "type": "string",
                    "description": "orient with root: an op (command) "
                    "name in that root",
                },
                "step": {
                    "type": "string",
                    "description": "register_step: the unit letter the "
                    "agent reports standing on — one of D, U, C, T, A, P, "
                    "E, R, I, G (DUCTAPE RIG)",
                },
                "assignment": {
                    "type": "string",
                    "description": "register_step: the assignment the "
                    "agent works, as a stated fact (e.g. an issue "
                    "reference)",
                },
                "routing": {
                    "type": "string",
                    "description": "register_step: the routing the agent "
                    "runs under, as a stated fact",
                },
                "phase": {
                    "type": "string",
                    "description": "register_step: the phase the agent "
                    "stands in, as a stated fact",
                },
            },
            "required": ["op"],
        },
    }


def mcp_tools(registry: Registry) -> list[dict]:
    """The MCP tool list: one root per phase group, plus the server
    root — the restored roots×actions format (issue #524).

    The list used to be flat — one tool per command, 102 full
    schemas broadcast to every attaching session. The restored
    shape serves the same commands consolidated: each root's schema
    declares only `op` (the group's command names as an enum), the
    command's own arguments ride beside `op` and are validated
    server-side against the command's own schema (``mcp_op_schema``,
    served on demand by the server root's `orient` op). The CLI,
    the registry and the handlers do not move; this projection is
    the only change of shape.
    """
    tools = []
    for group, purpose in registry.groups():
        commands = registry.commands(group)
        if not commands:
            continue
        tools.append(_root_tool(group, purpose, commands))
    tools.append(_server_tool())
    return tools
