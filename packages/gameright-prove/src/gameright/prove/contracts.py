"""contracts — the CLI contract (demo: tool-cli).

Split out of ``prove.py`` along the check boundaries (issue
#307); semantics unchanged.
"""
from __future__ import annotations

import importlib

from gameright.core.found import Found
from gameright.core.registry import Registry, load_registry


# This check's default ruleset entry (GR #2474): the failure
# classes its failures carry by default, stated here — in the
# check's own module — and composed into DEFAULT_PROVE_RULES
# by the ruleset's vocabulary at load. A tree's ruleset
# (design/prove_rules.yaml, and its per-check fragments under
# design/prove_rules.d/) overrides it per check.
DEFAULT_RULE = {"classes": ("drift",)}


# --------------------------------------------------------------------------
# contracts — the CLI contract (demo: tool-cli)
# --------------------------------------------------------------------------


def contracts_check(registry: Registry | None = None) -> Found:
    """Every registered command resolves, parses, and is uniquely named."""
    registry = registry if registry is not None else load_registry()
    from gameright.core import cli as cli_module

    commands = registry.commands()
    problems: list[str] = []

    for command in commands:
        if not command.help.strip():
            problems.append(f"{command.id}: missing help text")
        module_name, _, func_name = command.handler.partition(":")
        try:
            module = importlib.import_module(module_name)
            target = getattr(module, func_name, None)
        except Exception as exc:  # a handler that cannot import is a finding
            problems.append(
                f"{command.id}: handler {command.handler} does not import "
                f"({exc.__class__.__name__}: {exc})"
            )
            continue
        if not callable(target):
            problems.append(f"{command.id}: handler {command.handler} is not callable")

    for key in ("id", "tool_name"):
        seen: set[str] = set()
        for command in commands:
            value = getattr(command, key)
            if value in seen:
                problems.append(f"duplicate {key}: {value}")
            seen.add(value)

    parser = cli_module.build_parser(registry)
    group_action = next((a for a in parser._actions if a.dest == "group"), None)
    if group_action is None or not group_action.choices:
        problems.append("the CLI parser has no group subparsers")
    else:
        from gameright.core.registry import GROUP_NAMES

        for group in GROUP_NAMES:
            group_parser = group_action.choices.get(group)
            if group_parser is None:
                problems.append(f"the CLI parser has no {group} group")
                continue
            command_action = next(
                (a for a in group_parser._actions if a.dest == "command"), None
            )
            parsed = sorted(command_action.choices) if command_action else []
            expected = sorted(c.name for c in registry.commands(group))
            if parsed != expected:
                problems.append(
                    f"CLI parser commands for {group} differ from the registry: "
                    f"parser={parsed} registry={expected}"
                )

    lines = [f"contracts: {len(commands)} commands checked"]
    lines += [f"FAIL\t{problem}" for problem in problems]
    if not problems:
        lines.append(
            "every handler resolves, every command is in the CLI parser, "
            "MCP tool names are unique"
        )
    return Found(
        lines=lines,
        status="FAIL" if problems else "PASS",
        fields={"commands": len(commands), "problems": len(problems)},
    )
