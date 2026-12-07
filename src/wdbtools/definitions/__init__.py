"""The built-in toolsets' command definitions, one module per phase group.

Each module exposes ``register(registry)`` and is plugged into
gameright-core's federated registry through the ``gameright.commands``
entry point declared in the root pyproject — the same mechanism any
third-party toolset uses. Core never imports these modules directly;
it discovers them from the installed distributions' metadata.

This package also carries the one handler every group shares:
``about``, which describes its group and lists the group's commands
*from the registry*, so what the user sees at runtime is the same data
the MCP list and the catalog are generated from.
"""
from __future__ import annotations

from gameright.core.registry import Arg, Command, Context, Registry


def about(ctx: Context) -> tuple[str, dict]:
    """Describe this command's phase group and list its commands."""
    group_help = dict(ctx.registry.groups())[ctx.command.group]
    ctx.out.line(f"{ctx.command.group} — {group_help}")
    for cmd in ctx.registry.commands(ctx.command.group):
        line = f"  gameright {cmd.id:<18} {cmd.help}"
        if getattr(ctx.args, "verbose", False):
            line += f"  [{cmd.handler}]"
        ctx.out.line(line)
    return "INFO", {"group": ctx.command.group}


def register_about(registry: Registry, group: str) -> None:
    """Register a group's ``about`` command (every group carries one)."""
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
            handler="wdbtools.definitions:about",
            args=args,
        )
    )
