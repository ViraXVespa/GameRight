from __future__ import annotations


PROTOCOL_VERSION = "2024-11-05"


#: The surface shape this server serves, named on the record by
#: ``server_info`` and the initialize instructions (issue #524): the
#: restored roots×actions format. The flat one-tool-per-command list
#: it replaced was shape "flat"; the benchmark probe derives the
#: shape from the catalog it holds rather than trusting this word.
SURFACE = "roots-actions"


INSTRUCTIONS = (
    "This server serves root tools, one per GameRight phase group: "
    "call a root with `op` set to a command name and that command's "
    "arguments beside it. `gameright_server` op `orient` maps the "
    "surface — every root, its ops, and any op's full input schema. "
    "Before any work, call `gameright_server` op `server_info` once "
    "and read freshness: the version and its distance from "
    "origin/main. Do not proceed on a version that read did not return. "
    "When the work stands on a protocol step, report it through "
    "`gameright_server` op `register_step`: the session's tooling is "
    "then configured by the reported step, and its calls are recorded "
    "against it (GR #3059)."
)


READ_ONLY_MESSAGE = (
    "read-only: this command writes, and the MCP server was started "
    "without --write. Start `gameright doc mcp --write` to allow write commands."
)


class _ParamsError(ValueError):
    """Arguments that do not fit a tool: answered as JSON-RPC -32602."""


class _UnknownMethod(ValueError):
    """A method the server does not have: -32601, not an argument problem."""


def _flag(args: dict, name: str) -> bool:
    return bool(args.get(name))


def _value(args: dict, name: str) -> str:
    value = args.get(name)
    return value if isinstance(value, str) else ""
