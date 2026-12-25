from __future__ import annotations
import inspect
import json
import re
from gameright.core import generate, mcp
from gameright.core.registry import Registry, load_registry


#: The scope roots: GR #1191's direction — the triage and
#: signal operations (status, signal) and the watcher's.
SCOPE_GROUPS = ("status", "signal", "watch")


#: The dispatch hard refusals, named with their grounds in the
#: module docstring. Leg three reads the set dispatch carries
#: and fails on any difference, either direction.
NAMED_REFUSALS = frozenset({"status landing-check", "doc mcp"})


_REFUSAL_RE = re.compile(r'command\.id == "([^"]+)"')


def _tools_list(registry: Registry) -> list[dict]:
    server = mcp.Server(registry)
    line = json.dumps(
        {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}
    )
    reply = json.loads(server.handle(line) or "{}")
    return reply.get("result", {}).get("tools", [])


def _served_ops(registry: Registry) -> dict[str, list[str]]:
    """{root name: [op names]} as the server's tools/list states them."""
    served: dict[str, list[str]] = {}
    for tool in _tools_list(registry):
        enum = tool.get("inputSchema", {}).get("properties", {}).get("op", {})
        served[tool["name"]] = list(enum.get("enum", []))
    return served


def _parity_problems(
    served: dict[str, list[str]], registry_ops: dict[str, list[str]]
) -> list[str]:
    """Leg one: served ≡ registry over the scope roots."""
    problems: list[str] = []
    for group, names in registry_ops.items():
        root = generate.root_name(group)
        have = served.get(root)
        if have is None:
            problems.append(
                f"{group}: the registry carries the group but the server "
                f"serves no {root} root"
            )
            continue
        for name in sorted(set(names) - set(have)):
            problems.append(
                f"{group} {name}: registered but not served under {root}"
            )
        for name in sorted(set(have) - set(names)):
            problems.append(
                f"{root} serves op {name!r} with no registered {group} command"
            )
    return problems


def _classification_problems(
    scope_ids: list[str], access: dict
) -> list[str]:
    """Leg two: every scope op carries an ACCESS rule of its own."""
    return [
        f"{cid}: no ACCESS rule — an unclassified command silently "
        "defaults to write under the read-only posture"
        for cid in scope_ids
        if cid not in access
    ]


def _dispatch_refusals() -> set[str]:
    """The command ids the server's dispatch refuses outright,
    read from the dispatch source itself."""
    return set(_REFUSAL_RE.findall(inspect.getsource(mcp.Server._call_tool)))


def _refusal_problems(found: set[str], named: frozenset) -> list[str]:
    """Leg three: the refusal set dispatch carries is exactly the named set."""
    problems = [
        f"dispatch refuses {cid!r} outright, which the named refusal "
        "set does not carry — name it with its ground or remove the refusal"
        for cid in sorted(found - named)
    ]
    problems += [
        f"{cid}: named as a hard refusal but dispatch does not refuse it"
        for cid in sorted(named - found)
    ]
    return problems


def _probe_args(command, schema: dict) -> dict | None:
    """The minimal schema-valid arguments for a write-class op's
    required arguments, chosen so the call stays write-classified
    (a predicate keyed on a required argument decides by the value
    it is given); None when no valid choice keeps it writing, so
    the read-only gate cannot be probed for this op."""
    args: dict = {}
    props = schema.get("properties", {})
    for key in schema.get("required", []):
        prop = props.get(key, {})
        if "enum" in prop:
            for value in prop["enum"]:
                if mcp.command_writes(command, {**args, key: value}):
                    args[key] = value
                    break
            else:
                return None
            continue
        kind = prop.get("type")
        args[key] = {
            "integer": 0,
            "number": 0,
            "boolean": False,
            "array": [],
        }.get(kind, "parity-probe")
    return args if mcp.command_writes(command, args) else None


def _call(server: mcp.Server, root: str, arguments: dict) -> dict:
    line = json.dumps(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": root, "arguments": arguments},
        }
    )
    raw = server.handle(line)
    return json.loads(raw) if raw else {}
