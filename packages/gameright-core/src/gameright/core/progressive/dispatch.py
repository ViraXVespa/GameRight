"""Turn one progressive call into one existing command call."""

from __future__ import annotations

from .. import mcp
from ..registry import Registry
from .table import CHECK, LOOKUP, PROTOCOL


def refuse(message: str) -> dict:
    return {"content": [{"type": "text", "text": message}], "isError": True}


def listing(tool: str, names) -> dict:
    return {"content": [{"type": "text", "text": f"{tool} actions: " + ", ".join(names)}]}


def run(registry: Registry, command_id: str, fixed: dict, args: object) -> dict:
    """Run ``command_id`` read-only with ``fixed`` plus the caller's args."""
    if args is None:
        args = {}
    if not isinstance(args, dict):
        return refuse("args must be an object of the command's own arguments")
    group, _, name = command_id.partition(" ")
    try:
        command = registry.get(group, name)
    except KeyError:
        return refuse(f"{command_id}: no such command in this install")
    call = dict(args)
    call.update(fixed)
    if mcp.command_writes(command, call):
        return refuse(f"{command_id}: the progressive door is read-only; this call would write")
    try:
        return mcp._dispatch(registry, command, call)
    except mcp._ParamsError as exc:
        return refuse(str(exc))
    except Exception as exc:  # keep the server alive
        return refuse(mcp._plain(exc))


def lookup(registry: Registry, arguments: dict) -> dict:
    action = arguments.get("action")
    if action is None:
        return listing("lookup", LOOKUP)
    if action not in LOOKUP:
        return refuse(f"lookup has no action {action!r}; actions: {', '.join(LOOKUP)}")
    command_id, fixed = LOOKUP[action]
    return run(registry, command_id, fixed, arguments.get("args"))


def check(registry: Registry, arguments: dict) -> dict:
    target = arguments.get("target")
    if target is None:
        return listing("check", ["prove " + t for t in CHECK])
    if target not in CHECK:
        return refuse(f"check has no target {target!r}; targets: {', '.join(CHECK)}")
    return run(registry, "prove " + target, {}, arguments.get("args"))


def protocol(registry: Registry, arguments: dict) -> dict:
    action = arguments.get("action", "now")
    if action not in PROTOCOL:
        return refuse(f"protocol has no action {action!r}; actions: {', '.join(PROTOCOL)}")
    command_id, fixed = PROTOCOL[action]
    given = arguments.get("args") or {}
    if not isinstance(given, dict):
        return refuse("args must be an object of the command's own arguments")
    args = dict(given)
    for key in ("door", "job"):
        if key in arguments:
            args[key] = arguments[key]
    if action == "packet" and "target" in arguments:
        args["target"] = arguments["target"]
    if action == "door" and not args.get("door"):
        return refuse("protocol action=door needs door=<name>")
    if action == "job" and not args.get("job"):
        return refuse("protocol action=job needs job=<door.job>")
    if action == "packet" and not args.get("target"):
        return refuse("protocol action=packet needs target=<area, system or keyword>")
    return run(registry, command_id, fixed, args)
