"""Built-in commands: the foundation's proof that dispatch works.

One trivial command per phase group — ``about`` — which describes its group
and lists the group's commands *from the registry*, so the listing the user
sees at runtime is the same data the MCP list and the catalog are generated
from. Real tools land here (or in per-area modules registered the same way)
as the rebuild proceeds; nothing in this file is a port of a demo tool.
"""
from __future__ import annotations

from .registry import Arg, Command, Registry


class Context:
    """What a handler receives: parsed args, the reporter, the registry."""

    def __init__(self, command: Command, args, out, registry: Registry) -> None:
        self.command = command
        self.args = args
        self.out = out
        self.registry = registry


def about(ctx: Context) -> tuple[str, dict]:
    """Describe this command's phase group and list its commands."""
    group_help = dict(ctx.registry.groups())[ctx.command.group]
    ctx.out.line(f"{ctx.command.group} — {group_help}")
    for cmd in ctx.registry.commands(ctx.command.group):
        line = f"  wdb {cmd.id:<18} {cmd.help}"
        if getattr(ctx.args, "verbose", False):
            line += f"  [{cmd.handler}]"
        ctx.out.line(line)
    return "INFO", {"group": ctx.command.group}


def register_all(registry: Registry) -> None:
    registry.register(
        Command(
            name="context",
            group="look",
            help="Assemble a bounded context packet for an area, system, or keyword.",
            handler="wdbtools.context:context",
            args=(
                Arg(
                    "target",
                    kind="positional",
                    help="Area, system, or keyword to assemble context for.",
                ),
                Arg(
                    "root",
                    help="Tree to read routes, codemap, and docs from "
                    "(default: this package's checkout).",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="changelog",
            group="doc",
            help="Changelog mechanics: check entries, derive the next version, assemble a release.",
            handler="wdbtools.changelog:changelog",
            args=(
                Arg(
                    "action",
                    kind="positional",
                    help="What to do: check a change set, derive the next version, or assemble a release.",
                    choices=("check", "next", "assemble"),
                ),
                Arg(
                    "root",
                    help="Repo tree to work on (default: this package's checkout).",
                ),
                Arg(
                    "diff",
                    help="File holding `git diff --name-status` output for the change set (check only).",
                ),
                Arg(
                    "range",
                    help="Git range to diff for the change set, e.g. origin/main...HEAD (check only).",
                ),
                Arg(
                    "base-ref",
                    help="Git ref the change set is measured against; base entries and changelog are read from it (check only).",
                ),
                Arg(
                    "date",
                    help="Release date for the assembled heading, YYYY-MM-DD (assemble only; default: today).",
                ),
                Arg(
                    "dry-run",
                    kind="flag",
                    help="Preview the assembled release without writing anything (assemble only).",
                ),
            ),
        )
    )
    for group, _purpose in registry.groups():
        args = ()
        if group == "look":
            # One flag, so the definition system has an argument to carry
            # through the CLI parser and both generated surfaces.
            args = (Arg("verbose", kind="flag", help="Also show each command's handler path."),)
        registry.register(
            Command(
                name="about",
                group=group,
                help=f"Describe the {group} phase group and list its commands.",
                handler="wdbtools.commands:about",
                args=args,
            )
        )
