"""mcp-parity — the MCP parity check (issue #1191; built by #1924).

Since the roots×actions restoration (#524) one registry renders
the CLI parser, ``generated/mcp_tools.json`` and the server's
``tools/list``, so a registered command cannot lack an MCP op:
parity is a property of the construction. What can still fail
is the construction itself — a federation or projection break,
an op with no ACCESS rule (which silently defaults to write),
a hard refusal added to dispatch unnamed, an op whose arguments
cannot round-trip the projection. This check is the standing
proof over the scope GR #1191's direction names — the triage
and signal operations: the status, signal and watch roots.

It renders from the registry its own environment loads (the
#732 discipline: never a failure on a committed file's
staleness) and states the install it judged. Under a partial
install a scope root that does not stand is reported absent
and the standing roots are judged; a smaller surface is never
passed as the whole, and with no scope root standing the check
examined nothing and answers INFO.

The four legs, each failing on its own evidence:

- **Served ≡ registry.** The server's ``tools/list`` op enums
  for the scope roots diffed against the loaded registry's ids
  for those groups, both directions.
- **Classification, no silent default.** Every scope op
  carries an ACCESS rule of its own in ``gameright.core.mcp``.
- **The refusal set, exact.** The ops dispatch refuses
  outright, read from the dispatch source, are exactly the
  named set below — ``status landing-check`` (it executes the
  commands a tree's own landing declaration names; a local CLI
  act) and ``doc mcp`` (the server cannot call itself; named
  though it stands outside the scope, as the only other hard
  refusal). A new hard refusal fails here until it is named
  with its ground.
- **Exercise.** Through an in-process read-only server: a
  read-class op with required arguments is called bare and
  must fail at the params line (-32602, missing argument); one
  without must answer as a tool result — a contract answer
  (its RESULT line) where its handler returns one. A
  write-class op is probed with the minimal schema-valid
  arguments that keep the call write-classified and must meet
  the read-only refusal (or its hard refusal, for the named
  set) — the gate proved, the op never executed.

One answer form is classed, not failed: a read op whose
handler refuses a bare call in its own plain words before its
contract (the standing members are the signal deployment
family: "name a deployment (--deployment DIR) or a journal
(--journal PATH)", raised from one helper) answers identically
in substance on the CLI — the parity relation is not what
fails there, and the contract form of that refusal is its own
defect, filed apart from this check. Which further ops stand
in the class is the caller's environment: an op whose bare
call reads a packaged or discovered configuration refuses
where that configuration does not stand, and answers where it
does. Such ops are named on this check's output every run,
so the set is never silent.
"""
from __future__ import annotations

import inspect
import json
import re

from gameright.core import generate, mcp
from gameright.core.found import Found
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


def _exercise(registry: Registry, groups: list[str]) -> dict[str, tuple[str, str]]:
    """Leg four's evidence: {op id: (outcome, detail)} from bare
    and gate probes through one in-process read-only server.
    Outcomes: contract (a RESULT line answered), params (the
    -32602 missing-argument answer a required-argument read op
    owes), refused (the read-only or hard refusal a write op
    owes), plain-refusal (the handler's own plain words before
    its contract), error (anything else — the leg's failure)."""
    server = mcp.Server(registry)
    schemas = generate.mcp_op_schemas(registry)
    refusals = _dispatch_refusals()
    outcomes: dict[str, tuple[str, str]] = {}
    for group in groups:
        root = generate.root_name(group)
        for command in registry.commands(group):
            schema = schemas[root][command.name]
            required = schema.get("required", [])
            if not mcp.command_writes(command, {}):
                reply = _call(server, root, {"op": command.name})
                if "error" in reply:
                    error = reply["error"]
                    if (
                        required
                        and error.get("code") == -32602
                        and "missing argument" in error.get("message", "")
                    ):
                        outcomes[command.id] = ("params", "")
                    else:
                        outcomes[command.id] = (
                            "error",
                            f"a read op answered a protocol error "
                            f"{error.get('code')}: {error.get('message', '')}",
                        )
                    continue
                text = reply["result"]["content"][0]["text"]
                if "RESULT" in text:
                    outcomes[command.id] = ("contract", "")
                else:
                    outcomes[command.id] = (
                        "plain-refusal",
                        text.splitlines()[0] if text else "",
                    )
                continue
            args = _probe_args(command, schema)
            if args is None:
                outcomes[command.id] = (
                    "error",
                    "no schema-valid argument set keeps the call "
                    "write-classified — the read-only gate cannot be probed",
                )
                continue
            reply = _call(server, root, {"op": command.name, **args})
            if "error" in reply:
                error = reply["error"]
                outcomes[command.id] = (
                    "error",
                    f"a write op answered a protocol error "
                    f"{error.get('code')}: {error.get('message', '')}",
                )
                continue
            result = reply["result"]
            text = result["content"][0]["text"]
            if result.get("isError") and (
                mcp.READ_ONLY_MESSAGE in text or command.id in refusals
            ):
                outcomes[command.id] = ("refused", "")
            else:
                outcomes[command.id] = (
                    "error",
                    "a write-class call was not refused by the "
                    f"read-only server: {text.splitlines()[0] if text else ''}",
                )
    return outcomes


def _exercise_problems(outcomes: dict[str, tuple[str, str]]) -> list[str]:
    """Leg four: every error outcome, named with its evidence."""
    return [
        f"{cid}: {detail}"
        for cid, (outcome, detail) in sorted(outcomes.items())
        if outcome == "error"
    ]


def mcp_parity_check(registry: Registry | None = None) -> Found:
    """The MCP parity check over the status, signal and watch
    roots, in the four legs the module docstring states."""
    registry = registry if registry is not None else load_registry()
    present = [g for g in SCOPE_GROUPS if registry.commands(g)]
    absent = [g for g in SCOPE_GROUPS if not registry.commands(g)]
    lines = [
        f"mcp-parity: install judged: {len(registry.commands())} commands; "
        f"scope roots standing: {', '.join(present) or 'none'}"
        + (f"; absent in this install: {', '.join(absent)}" if absent else "")
    ]
    if not present:
        lines.append(
            "no scope root stands in this install — the check examined nothing"
        )
        return Found(
            lines=lines, status="INFO", fields={"ops": 0, "problems": 0}
        )
    registry_ops = {g: [c.name for c in registry.commands(g)] for g in present}
    scope_ids = [c.id for g in present for c in registry.commands(g)]
    problems: list[str] = []
    problems += _parity_problems(_served_ops(registry), registry_ops)
    problems += _classification_problems(scope_ids, mcp.ACCESS)
    problems += _refusal_problems(_dispatch_refusals(), NAMED_REFUSALS)
    outcomes = _exercise(registry, present)
    problems += _exercise_problems(outcomes)
    counts: dict[str, int] = {}
    for outcome, _detail in outcomes.values():
        counts[outcome] = counts.get(outcome, 0) + 1
    lines.append(
        f"mcp-parity: {len(scope_ids)} ops in scope: "
        + ", ".join(f"{counts[k]} {k}" for k in sorted(counts))
    )
    for cid, (outcome, detail) in sorted(outcomes.items()):
        if outcome == "plain-refusal":
            lines.append(f"plain-refusal\t{cid}: {detail}")
    lines += [f"FAIL\t{problem}" for problem in problems]
    if not problems:
        lines.append(
            "served ≡ registry over the scope roots, every scope op "
            "classified, the refusal set exact, every op exercised "
            "through the server"
        )
    return Found(
        lines=lines,
        status="FAIL" if problems else "PASS",
        fields={
            "ops": len(scope_ids),
            "roots": len(present),
            "problems": len(problems),
        },
    )
