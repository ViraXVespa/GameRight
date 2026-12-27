from __future__ import annotations
import contextlib
import importlib
import io
import weakref
from ..registry import Command, Context, Registry
from .access_0 import _ACCESS_0
from .access_1 import _ACCESS_1
from .access_2 import _ACCESS_2
from .protocol_version import _ParamsError, _value


_ACCESS_3: dict[str, object] = {
    # wake-script reads the typed store's desk registry and
    # prints the generated hook; it writes nothing.
    "signal wake-script": "read",
    # worktrees reads on list; its pool acts (prepare,
    # assign, release, cycle) write trees and domain rows.
    "signal worktrees": lambda a: _value(a, "action") != "list",
    "signal emit": "write",
    # populate pulls a repo's corpus and lands it in the
    # domain tables; it writes on every act it performs.
    "signal populate": "write",
    # the relay pair writes on every act: the ask writes
    # its entry and the asker's flag before its wait
    # stands, and the answer writes the entry's own row.
    "signal relay-answer": "write",
    "signal relay-ask": "write",
    # the assignment record is a read of the domain
    # tables — the refill outcomes and the shadow
    # record — and writes nothing (issue #1187).
    "signal assignment-record": "read",
    # privacy writes the marks file it derives.
    "signal privacy": "write",
    "signal publish": "write",
    "signal serve": "write",
    "signal setup": "write",
    # grok-bot-setup writes the 0600 HMAC secret file and
    # the grok-bot-driver.json setup bundle.
    "signal grok-bot-setup": "write",
    # observe POSTs one observation to the domain serve.
    "signal observe": "write",
    "signal token": lambda a: _value(a, "action") in ("issue", "revoke"),
}


ACCESS: dict[str, object] = {**_ACCESS_0, **_ACCESS_1, **_ACCESS_2, **_ACCESS_3}


def command_writes(command: Command, arguments: dict) -> bool:
    """Whether calling ``command`` with ``arguments`` would write.

    Unclassified commands (none among the built-ins — a test pins the
    table to the registry) count as writing: read-only is the default
    posture, so the unknown case takes the safe side.
    """
    rule = ACCESS.get(command.id)
    if rule is None:
        return True
    if callable(rule):
        return bool(rule(arguments))
    return rule == "write"


def _check_value(schema: dict, value: object, where: str) -> None:
    """Raise _ParamsError when one value does not fit its schema shape."""
    if value is None:
        return  # explicit null means "absent" for an optional argument
    kind = schema.get("type")
    if kind == "string" and not isinstance(value, str):
        raise _ParamsError(f"{where} must be words")
    if kind == "integer" and (not isinstance(value, int) or isinstance(value, bool)):
        raise _ParamsError(f"{where} must be a whole number")
    if kind == "number" and (not isinstance(value, (int, float)) or isinstance(value, bool)):
        raise _ParamsError(f"{where} must be a number")
    if kind == "boolean" and not isinstance(value, bool):
        raise _ParamsError(f"{where} must be yes or no (true or false)")
    if kind == "array":
        if not isinstance(value, list):
            raise _ParamsError(f"{where} must be a list")
        item_schema = schema.get("items") or {}
        for i, item in enumerate(value):
            _check_value(item_schema, item, f"{where}[{i}]")
    if "enum" in schema and value not in schema["enum"]:
        raise _ParamsError(
            f"{where} must be one of {', '.join(str(v) for v in schema['enum'])}"
        )


def _validate(schema: dict, args: object) -> None:
    """Raise _ParamsError when the arguments do not fit the tool's shape."""
    if not isinstance(args, dict):
        raise _ParamsError("arguments must be an object")
    props = schema.get("properties", {})
    for key, value in args.items():
        if key not in props:
            raise _ParamsError(f"no argument {key!r}")
        _check_value(props[key], value, f"arguments.{key}")
    for key in schema.get("required", []):
        if key not in args or args[key] is None:
            raise _ParamsError(f"missing argument {key!r}")


def _to_argv(command: Command, arguments: dict) -> list[str]:
    """Render JSON arguments as CLI argv for the command's own definition.

    Only keys the schema validated reach here. Rebuilding argv and
    letting the CLI parser parse it keeps defaults, choices and type
    coercion in exactly one place — the parser the CLI itself uses.
    """
    argv = [command.group, command.name]
    for arg in command.args:
        key = arg.name.replace("-", "_")
        if key not in arguments or arguments[key] is None:
            continue
        value = arguments[key]
        if arg.kind == "flag":
            if value:
                argv.append(f"--{arg.name}")
        elif arg.kind == "positional":
            if arg.many:
                argv.extend(str(item) for item in value)
            else:
                argv.append(str(value))
        elif arg.many:
            for item in value:
                argv.extend((f"--{arg.name}", str(item)))
        else:
            argv.extend((f"--{arg.name}", str(value)))
    return argv


# One parser per registry, built on first use: build_parser walks every
# command and argument in the registry, and a server session parses on
# every tools/call, so rebuilding per call taxed each call with the full
# registry walk. The registry is the cache key (weakly held, so a dropped
# registry takes its parser with it); a registry is fully registered
# before it is served, so the cached parser cannot go stale in a session.
_parsers: weakref.WeakKeyDictionary = weakref.WeakKeyDictionary()


def _parser_for(registry: Registry):
    """The registry's CLI parser, built once and reused across calls."""
    parser = _parsers.get(registry)
    if parser is None:
        from .. import cli as cli_module

        parser = cli_module.build_parser(registry)
        _parsers[registry] = parser
    return parser


def _parse(registry: Registry, command: Command, arguments: dict):
    """Parse the rendered argv with the CLI's parser; bad usage is -32602."""
    parser = _parser_for(registry)
    argv = _to_argv(command, arguments)
    err = io.StringIO()
    # argparse prints usage to stderr and help to stdout before exiting;
    # both are captured so neither can reach the protocol stream.
    with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
        try:
            return parser.parse_args(argv)
        except SystemExit as exc:
            if exc.code == 0:
                raise _ParamsError("arguments not accepted") from None
            lines = [ln for ln in err.getvalue().splitlines() if ln.strip()]
            detail = lines[-1] if lines else "bad arguments"
            detail = detail.split("error:", 1)[-1].strip()
            raise _ParamsError(f"bad arguments for {command.id}: {detail}") from None


def _resolve_handler(command: Command):
    module_name, _, func_name = command.handler.partition(":")
    module = importlib.import_module(module_name)
    return getattr(module, func_name)
