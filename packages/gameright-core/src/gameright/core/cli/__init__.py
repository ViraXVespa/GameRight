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

An option value that begins with a dash is folded into the option's
``=`` form before argparse sees the argv (issue #1110): argparse
reads a bare dash-leading token after an option as another option
string and dies with "expected one argument", so a value the product
itself issues — a publish token from the urlsafe alphabet — could
not be passed back through the documented space form.
"""
from __future__ import annotations
from ..registry import (
    GROUP_NAMES,
    Arg,
    Command,
    Context,
    Registry,
    group_provider,
    load_registry,
)
from .dispatch import main  # noqa: F401
from .parser import (
    _argparse_help,  # noqa: F401
    _fold_dash_leading_values,  # noqa: F401
    build_parser,  # noqa: F401
)
