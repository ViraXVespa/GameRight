from __future__ import annotations
from gameright.core import generate, mcp
from gameright.core.found import Found
from gameright.core.registry import Registry, load_registry
from .problems import NAMED_REFUSALS, SCOPE_GROUPS, _call, _classification_problems, _dispatch_refusals, _parity_problems, _probe_args, _refusal_problems, _served_ops


# This check's default ruleset entry (GR #2474): the failure
# classes its failures carry by default, stated here — in the
# check's own module — and composed into DEFAULT_PROVE_RULES
# by the ruleset's vocabulary at load. A tree's ruleset
# (design/prove_rules.yaml, and its per-check fragments under
# design/prove_rules.d/) overrides it per check.
DEFAULT_RULE = {"classes": ("drift",)}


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
