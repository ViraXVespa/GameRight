"""The gameright CLI: an argparse parser built from the command registry.

Nothing here names a command. Groups, commands, and arguments all come from
``registry.load_registry()``, so adding a definition adds the CLI surface —
and, after regeneration, the MCP list and the catalog — with no edits here.

Every invocation ends with the contract's RESULT line, including bare
``gameright`` (group listing) and ``gameright <group>`` (command listing).
Bad usage exits 2 via argparse, per the contract. A group the install
does not carry (a partial install) is not bad usage: the bare menu
marks it not installed, and invoking it — with or without a command
under it — degrades to a plain-words INFO naming the distribution
that provides it (issue #115).
"""
from __future__ import annotations

import argparse
import importlib
import sys
from datetime import datetime
from pathlib import Path
from typing import TextIO

from . import __version__, contract, found, judge
from .registry import (
    GROUP_NAMES,
    Arg,
    Command,
    Context,
    Registry,
    group_provider,
    load_registry,
)

_PY_TYPES = {"str": str, "int": int, "float": float}


def _add_arg(parser: argparse.ArgumentParser, arg: Arg) -> None:
    py_type = _PY_TYPES[arg.type]
    choices = None
    if arg.choices:
        choices = [py_type(c) for c in arg.choices]
    if arg.kind == "positional":
        extra = {"nargs": "+"} if arg.many else {}
        parser.add_argument(arg.name, type=py_type, help=arg.help, choices=choices, **extra)
    elif arg.kind == "flag":
        parser.add_argument(f"--{arg.name}", action="store_true", help=arg.help)
    elif arg.many:  # repeatable option: each use appends one value
        parser.add_argument(
            f"--{arg.name}",
            dest=arg.name.replace("-", "_"),
            type=py_type,
            default=None,
            required=arg.required,
            help=arg.help,
            choices=choices,
            action="append",
        )
    else:  # option
        parser.add_argument(
            f"--{arg.name}",
            dest=arg.name.replace("-", "_"),
            type=py_type,
            default=arg.default,
            required=arg.required,
            help=arg.help,
            choices=choices,
        )


def build_parser(registry: Registry) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="gameright",
        description="GameRight tooling: one CLI, phase groups, defined once.",
    )
    parser.add_argument("--version", action="version", version=f"gameright {__version__}")
    group_sub = parser.add_subparsers(dest="group")
    for group, purpose in registry.groups():
        group_parser = group_sub.add_parser(group, help=purpose, description=purpose)
        command_sub = group_parser.add_subparsers(dest="command")
        for command in registry.commands(group):
            command_parser = command_sub.add_parser(
                command.name, help=command.help, description=command.help
            )
            for arg in command.args:
                _add_arg(command_parser, arg)
    return parser


def _list_groups(registry: Registry, out: contract.Reporter) -> int:
    out.line("Phase groups (run `gameright <group>` to list a group's commands):")
    for name, purpose in registry.groups():
        line = f"  {name:<6} {purpose}"
        if not registry.commands(name):
            # A partial install: the group exists in the federation's
            # shape but no installed toolset serves it. Say so on the
            # menu itself, with the way to add it — the menu is the
            # new user's map, and a group that silently lists nothing
            # (or errors) reads as a bug, not an install choice.
            line += f" (not installed — `pip install {group_provider(name)}` adds it)"
        out.line(line)
    return out.finish("INFO", commands=len(registry.commands()))


def _missing_group(registry: Registry, group: str, out: contract.Reporter) -> int:
    """Plain-words result for invoking a group no toolset here serves.

    Pick-and-choose installs are supported, so reaching for an absent
    group is a normal move, not a usage error: it degrades to an INFO
    naming the distribution that provides the group and how to
    install it — never an argparse rejection with an empty choice
    list (issue #115).
    """
    purpose = dict(registry.groups())[group]
    dist = group_provider(group)
    out.line(f"{group} — {purpose}")
    out.line(f"The {group} toolset is not installed, so this install has no {group} commands.")
    out.line(f"Install it with: pip install {dist}")
    return out.finish("INFO", group=group, missing=dist)


def _list_commands(registry: Registry, group: str, out: contract.Reporter) -> int:
    if not registry.commands(group):
        return _missing_group(registry, group, out)
    purpose = dict(registry.groups())[group]
    out.line(f"{group} — {purpose}")
    for command in registry.commands(group):
        out.line(f"  gameright {command.id:<18} {command.help}")
    return out.finish("INFO", group=group)


def _resolve_handler(command: Command):
    module_name, _, func_name = command.handler.partition(":")
    module = importlib.import_module(module_name)
    return getattr(module, func_name)


def main(
    argv: list[str] | None = None,
    *,
    stream: TextIO | None = None,
    log_root: Path | None = None,
) -> int:
    registry = load_registry()
    stream = stream if stream is not None else sys.stdout
    tokens = sys.argv[1:] if argv is None else argv
    if tokens and tokens[0] in GROUP_NAMES and not registry.commands(tokens[0]):
        # The first word names a group this install does not carry
        # (a partial install): answer in plain words before argparse
        # can meet it — the group's subparser has no commands, so a
        # command attempt under it would die on an empty choice list
        # instead of naming the missing toolset (issue #115).
        return _missing_group(registry, tokens[0], contract.Reporter(stream))
    parser = build_parser(registry)
    args = parser.parse_args(argv)

    if not getattr(args, "group", None):
        return _list_groups(registry, contract.Reporter(stream))
    if not getattr(args, "command", None):
        return _list_commands(registry, args.group, contract.Reporter(stream))

    command = registry.get(args.group, args.command)
    handler = _resolve_handler(command)
    root = log_root if log_root is not None else Path.cwd() / "_logs"
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    overflow = root / f"{command.group}-{command.name}" / f"{stamp}.txt"

    # The judging-installs gate (issue #515): a prove-group verdict
    # names the install that produced it, and code no installed
    # distribution carries issues no verdict at all. The judge is
    # derived from the handler module's providing distribution,
    # before the handler runs, so an unnameable install refuses
    # instead of passing on nothing.
    gated = judge.is_verdict_command(command)
    module_name = command.handler.partition(":")[0]
    identity = judge.judge_for(module_name) if gated else None

    def body(out: contract.Reporter) -> tuple[str, dict]:
        ctx = Context(command, args, out, registry)
        if gated and identity is None:
            refusal = judge.unnamed_refusal(command, module_name)
            out.extend(refusal.lines)
            return refusal.status, refusal.fields
        try:
            status, fields = handler(ctx)
        except found.RootRefusal as exc:
            # No --root and no project tree under the working
            # directory: the handler refused before reading or
            # writing anything (issue #137). A plain-words FAIL,
            # never an invented root.
            out.line(str(exc))
            return "FAIL", {"error": "no-root"}
        if gated:
            fields = {**fields, **judge.verdict_fields(identity)}
        return status, fields

    return contract.run(body, stream=stream, overflow_path=overflow)
