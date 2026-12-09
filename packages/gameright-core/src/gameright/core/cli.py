"""The gameright CLI: an argparse parser built from the command registry.

Nothing here names a command. Groups, commands, and arguments all come from
``registry.load_registry()``, so adding a definition adds the CLI surface —
and, after regeneration, the MCP list and the catalog — with no edits here.

Every invocation ends with the contract's RESULT line, including bare
``gameright`` (group listing) and ``gameright <group>`` (command listing).
Bad usage exits 2 via argparse, per the contract.
"""
from __future__ import annotations

import argparse
import importlib
import sys
from datetime import datetime
from pathlib import Path
from typing import TextIO

from . import __version__, contract, found
from .registry import Arg, Command, Context, Registry, load_registry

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
        out.line(f"  {name:<6} {purpose}")
    return out.finish("INFO", commands=len(registry.commands()))


def _list_commands(registry: Registry, group: str, out: contract.Reporter) -> int:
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
    parser = build_parser(registry)
    args = parser.parse_args(argv)
    stream = stream if stream is not None else sys.stdout

    if not getattr(args, "group", None):
        return _list_groups(registry, contract.Reporter(stream))
    if not getattr(args, "command", None):
        return _list_commands(registry, args.group, contract.Reporter(stream))

    command = registry.get(args.group, args.command)
    handler = _resolve_handler(command)
    root = log_root if log_root is not None else Path.cwd() / "_logs"
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    overflow = root / f"{command.group}-{command.name}" / f"{stamp}.txt"

    def body(out: contract.Reporter) -> tuple[str, dict]:
        ctx = Context(command, args, out, registry)
        try:
            return handler(ctx)
        except found.RootRefusal as exc:
            # No --root and no project tree under the working
            # directory: the handler refused before reading or
            # writing anything (issue #137). A plain-words FAIL,
            # never an invented root.
            out.line(str(exc))
            return "FAIL", {"error": "no-root"}

    return contract.run(body, stream=stream, overflow_path=overflow)
