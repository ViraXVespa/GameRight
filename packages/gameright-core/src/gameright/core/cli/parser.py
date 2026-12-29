from __future__ import annotations
import argparse
import re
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


_PY_TYPES = {"str": str, "int": int, "float": float}


_BARE_PERCENT = re.compile(r"%(?!\()")


def _argparse_help(text: str) -> str:
    """Escape a definition's help text for the argparse slots
    that %-interpolate what they are handed.

    A definition's help is the reader's text, shared verbatim by
    the command listing, the catalog and the MCP descriptions;
    argparse alone expands it as a format string in its help
    slots (an argument's help, a subcommand's entry in its
    group's listing), where a literal percent must stand
    doubled — and Python 3.15 validates those strings when the
    parser is built, so a bare percent handed over as-is keeps
    the whole CLI from starting (issue #1809). The escape lives
    here, at the boundary: a ``%(name)s`` interpolation a
    definition intends keeps its form, every other percent is
    doubled, and argparse renders the reader's text back
    exactly. Descriptions are not a help slot — argparse neither
    validates nor expands them (a bare percent there builds and
    renders as written on 3.15 too) — so they pass raw, at the
    call sites below.
    """
    return _BARE_PERCENT.sub("%%", text)


def _add_arg(parser: argparse.ArgumentParser, arg: Arg) -> None:
    py_type = _PY_TYPES[arg.type]
    choices = None
    if arg.choices:
        choices = [py_type(c) for c in arg.choices]
    if arg.kind == "positional":
        if arg.many:
            extra = {"nargs": "+"}
        elif arg.optional:
            extra = {"nargs": "?"}
        else:
            extra = {}
        parser.add_argument(arg.name, type=py_type, help=_argparse_help(arg.help), choices=choices, **extra)
    elif arg.kind == "flag":
        parser.add_argument(f"--{arg.name}", action="store_true", help=_argparse_help(arg.help))
    elif arg.many:  # repeatable option: each use appends one value
        parser.add_argument(
            f"--{arg.name}",
            dest=arg.name.replace("-", "_"),
            type=py_type,
            default=None,
            required=arg.required,
            help=_argparse_help(arg.help),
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
            help=_argparse_help(arg.help),
            choices=choices,
        )


def _surface_key(registry: Registry) -> tuple:
    """The parser-relevant surface of a registry, in one key.

    The key names exactly what ``build_parser`` reads: the
    version string, the groups with their purposes, and per
    group in build order each command's name and help with each
    argument's name, kind, type, required, default, help,
    choices, many and optional. A default stands by its repr —
    a definition's defaults are scalars (a str/int/float value
    or None, per the Arg types), for which the repr is exact.
    Deriving the key walks the definitions once, some 25–40x
    cheaper than the build it keys.
    """
    parts: list = [__version__, tuple(registry.groups())]
    for group, _purpose in registry.groups():
        for command in registry.commands(group):
            parts.append(
                (
                    group,
                    command.name,
                    command.help,
                    tuple(
                        (
                            arg.name,
                            arg.kind,
                            arg.type,
                            arg.required,
                            repr(arg.default),
                            arg.help,
                            arg.choices,
                            arg.many,
                            arg.optional,
                        )
                        for arg in command.args
                    ),
                )
            )
    return tuple(parts)


#: The last parser built and the surface key it was built
#: from (issue #2642). One entry stands: a process dispatches
#: against one surface at a time, and the entry bounds the
#: standing parser to one.
_PARSER_CACHE: tuple[tuple, argparse.ArgumentParser] | None = None


def build_parser(registry: Registry) -> argparse.ArgumentParser:
    """The CLI parser for a registry, built once per surface.

    The build is a pure function of the registry surface, and
    a process's surface cannot move under it — the surface is
    fixed when the process's providers register, and nothing
    in a dispatch registers a command — so a repeat build in
    one process re-bought an identical parser at the full
    construction price on every dispatch (issue #2642). The
    last build stands beside its surface key: on a key match
    the standing parser is returned, and any change to the
    surface — a provider patched at the registry facade's
    test seam, a fixture registry's different definitions, a
    definition edited between builds — moves the key and
    builds fresh, exactly as an uncached read would.

    Sharing a parser across parses stands on argparse's own
    terms, read in the material: a parse keeps its state in
    the call's own namespace (a fresh namespace per call, the
    seen-action tracking local to the call) and reads the
    parser tree without writing it; the one write-shaped act,
    a repeatable option's append, copies the standing value
    before appending; and every default this builder installs
    is a definition's scalar, a flag's False or an append's
    None, so no parse can write into a shared default — a
    later parse that omits an option an earlier parse set
    reads the definition's default again. The dispatch's
    other reads (``error``, help formatting) print and exit
    or render, holding no state. The terms are sequential —
    parses on one parser stand one at a time, which is the
    dispatch's standing form (one-shot per process at a
    terminal, sequential in-process) and the form the MCP
    door already stands on, keeping one parser per registry
    across a session's calls (mcp/access_3.py).
    """
    global _PARSER_CACHE
    key = _surface_key(registry)
    cached = _PARSER_CACHE
    if cached is not None and cached[0] == key:
        return cached[1]
    parser = _build_parser(registry)
    _PARSER_CACHE = (key, parser)
    return parser


def _build_parser(registry: Registry) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="gameright",
        description="GameRight tooling: one CLI, phase groups, defined once.",
    )
    parser.add_argument("--version", action="version", version=f"gameright {__version__}")
    group_sub = parser.add_subparsers(dest="group")
    for group, purpose in registry.groups():
        group_parser = group_sub.add_parser(
            group, help=_argparse_help(purpose), description=purpose
        )
        command_sub = group_parser.add_subparsers(dest="command")
        for command in registry.commands(group):
            command_parser = command_sub.add_parser(
                command.name, help=_argparse_help(command.help), description=command.help
            )
            for arg in command.args:
                _add_arg(command_parser, arg)
    return parser


def _fold_dash_leading_values(registry: Registry, tokens: list[str]) -> list[str]:
    """Fold dash-leading option values into the ``--name=value`` form.

    The fold is deliberately narrow — it fires only where the
    command's own definition settles the reading. The token after a
    value-taking option is folded when it begins with a dash and is
    not one of the command's option strings (nor the ``--``
    separator): such a token can only be the option's value, and
    argparse would refuse it in the space form. A token that IS one
    of the command's option strings is left alone — there the value
    is genuinely missing and argparse's "expected one argument" is
    the right answer. Argv the registry does not resolve to a
    command is returned untouched, so every other usage error keeps
    argparse's own shape (issue #1110).
    """
    if len(tokens) < 2 or tokens[0] not in GROUP_NAMES:
        return tokens
    try:
        command = registry.get(tokens[0], tokens[1])
    except KeyError:
        return tokens
    value_options = {
        f"--{arg.name}" for arg in command.args if arg.kind == "option"
    }
    if not value_options:
        return tokens
    option_strings = value_options | {
        f"--{arg.name}" for arg in command.args if arg.kind == "flag"
    }

    def _is_option_string(token: str) -> bool:
        if token == "--" or token in option_strings:
            return True
        head, sep, _ = token.partition("=")
        return bool(sep) and head in option_strings

    folded = list(tokens[:2])
    rest = tokens[2:]
    index = 0
    while index < len(rest):
        current = rest[index]
        if current in value_options and index + 1 < len(rest):
            value = rest[index + 1]
            if (
                len(value) > 1
                and value.startswith("-")
                and not _is_option_string(value)
            ):
                folded.append(f"{current}={value}")
                index += 2
                continue
        folded.append(current)
        index += 1
    return folded
