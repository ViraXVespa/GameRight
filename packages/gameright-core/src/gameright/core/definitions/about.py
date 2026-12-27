"""The ``about`` handler every group shares, and its registration."""
from __future__ import annotations

from ..registry import Arg, Command, Context, Registry


def about(ctx: Context) -> tuple[str, dict]:
    """Describe this command's phase group and list its commands."""
    group_help = dict(ctx.registry.groups())[ctx.command.group]
    ctx.out.line(f"{ctx.command.group} — {group_help}")
    for cmd in ctx.registry.commands(ctx.command.group):
        line = f"  gameright {cmd.id:<18} {cmd.help}"
        if getattr(ctx.args, "verbose", False):
            line += f"  [{cmd.handler}]"
        ctx.out.line(line)
    if ctx.command.group == "status":
        # The status group carries a config schema (design/
        # status.yaml) that an adopter must be able to discover
        # from the CLI alone (#170): its about also prints the
        # worked example, from the one copy in statuspacket.
        from .. import statuspacket

        for line in statuspacket.about_lines():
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
            handler="gameright.core.definitions:about",
            args=args,
            access="read",
        )
    )
