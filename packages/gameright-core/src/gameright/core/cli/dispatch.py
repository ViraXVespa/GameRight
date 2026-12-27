from __future__ import annotations
import importlib
import sys
from pathlib import Path
from typing import TextIO
from .. import __version__, contract, judge, outputstore
from ..registry import (
    GROUP_NAMES,
    Arg,
    Command,
    Context,
    Registry,
    group_provider,
    load_registry,
)
from .parser import _fold_dash_leading_values, build_parser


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


def _set_stdio_utf8() -> None:
    """The product's text is UTF-8 — its reports carry the
    characters its own docs and catalogues carry (an arrow,
    an em dash) — so the console streams are stated
    UTF-8 at the entry, whatever the platform's default
    code page says. On a cp1252 host the status group's
    about died mid-print on its own text (issue #946, the
    W3 wheel smoke): the stream could not encode what the
    registry lawfully says. A stream that cannot be
    reconfigured (a captured stand-in) is left as it
    stands; a stream already stated UTF-8 is
    untouched."""
    for std in (sys.stdout, sys.stderr):
        reconfigure = getattr(std, "reconfigure", None)
        if reconfigure is None:
            continue
        if (std.encoding or "").replace("-", "").lower() != "utf8":
            reconfigure(encoding="utf-8")


def main(
    argv: list[str] | None = None,
    *,
    stream: TextIO | None = None,
    log_root: Path | None = None,
) -> int:
    _set_stdio_utf8()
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
    args = parser.parse_args(_fold_dash_leading_values(registry, tokens))

    if not getattr(args, "group", None):
        return _list_groups(registry, contract.Reporter(stream))
    if not getattr(args, "command", None):
        return _list_commands(registry, args.group, contract.Reporter(stream))

    _SLICE_ADJUST_OPS = ("add-func", "add-file", "add-doc", "add-names", "rem", "rem-func", "rem-file", "rem-doc", "promote", "demote", "set-condition", "batch", "report", "approach")
    if args.group == "slice" and args.command == "adjust":
        op_tokens = getattr(args, "op", None) or []
        if op_tokens and op_tokens[0] not in _SLICE_ADJUST_OPS:
            parser.error(
                f"argument op: invalid choice: {op_tokens[0]!r} "
                f"(choose from {', '.join(_SLICE_ADJUST_OPS)})"
            )
    command = registry.get(args.group, args.command)
    handler = _resolve_handler(command)
    root = log_root if log_root is not None else Path.cwd() / "_logs"
    # An over-budget body is stored whole in the output store under
    # the log root (issue #744): the caller is served the head, the
    # verdict lines and the tail, and pages the whole by the note's
    # handle (`gameright look output`). A whole-body command
    # (contract.WHOLE_BODY_COMMANDS, issue #2126) is served whole
    # instead — its body is the deliverable, not a report on one.
    store = outputstore.OutputStore(root / outputstore.STORE_DIRNAME)

    # The handler runs through the judging-installs gate
    # (judge.dispatch, issue #515): a prove-group verdict names the
    # install that produced it, and code no installed distribution
    # carries issues no verdict at all. The MCP server dispatches
    # through the same layer, so a verdict is gated and stamped
    # identically by either door (issue #533).
    def body(out: contract.Reporter) -> tuple[str, dict]:
        ctx = Context(command, args, out, registry)
        return judge.dispatch(command, handler, ctx)

    if command.id in contract.WHOLE_BODY_COMMANDS and (
        command.id != "slice expand" or getattr(args, "all", False)
    ):
        return contract.run(body, stream=stream, store=store, label=command.id, max_lines=contract.WHOLE_BODY_MAX_LINES, max_bytes=contract.WHOLE_BODY_MAX_BYTES)
    return contract.run(body, stream=stream, store=store, label=command.id)
