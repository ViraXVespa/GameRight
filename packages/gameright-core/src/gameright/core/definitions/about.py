"""The ``about`` handler every group shares, and its registration."""
from __future__ import annotations

from ..registry import Arg, Command, Context, Registry


def _prose_line(ctx: Context, cmd: Command) -> str:
    """One command's standing prose line, as the whole form serves it."""
    line = f"  gameright {cmd.id:<18} {cmd.help}"
    if getattr(ctx.args, "verbose", False):
        line += f"  [{cmd.handler}]"
    return line


def _index_line(ctx: Context, cmd: Command) -> str:
    """One command's index line: its name and its one-line purpose.

    The purpose is the job index's own derivation (the first sentence
    of the help, in ``generate.render.job_line``), so this listing
    and ``generated/jobs.md`` can never disagree about a command's
    one-line charge.
    """
    from ..generate.render import job_line

    line = f"  gameright {cmd.id:<18} {job_line(cmd.help)}"
    if getattr(ctx.args, "verbose", False):
        line += f"  [{cmd.handler}]"
    return line


def about(ctx: Context) -> tuple[str, dict]:
    """Describe this command's phase group and list its commands.

    Three forms (issue #2722): the default serves the index — the
    header, carrying the pointer to the whole form as its second
    sentence, then each command's name and one-line purpose; a
    command's name serves that command's prose line whole;
    ``--all`` serves the standing listing byte-identical
    (every command's full text, and for the status group the worked
    example it has always carried). The pointer rides the header
    (issue #3035): a group whose index stands at the output
    budget's line cap has no line to spend on a separate pointer,
    and the header is where a reader looks for it first. The
    same entry's line in the status whole form is paid the
    ledger's standing way (see statuspacket's about ledger):
    the entry stands in compressed form, and the remainder
    comes from the contract's budget itself, the pins that
    copied the budget's numbers moving with it.
    """
    group = ctx.command.group
    group_help = dict(ctx.registry.groups())[group]
    commands = ctx.registry.commands(group)
    name = getattr(ctx.args, "name", None)
    show_all = getattr(ctx.args, "all", False)
    if name and show_all:
        ctx.out.line(
            f"{group} about: a command name and --all are two reads — "
            "name one command for its full text, or serve the whole "
            "listing; not both. Nothing was listed."
        )
        return "FAIL", {"group": group}
    if name:
        for cmd in commands:
            if cmd.name == name:
                ctx.out.line(_prose_line(ctx, cmd))
                return "INFO", {"group": group, "command": cmd.id}
        names = ", ".join(cmd.name for cmd in commands)
        ctx.out.line(
            f"{group} about: no command named '{name}' in the "
            f"{group} group."
        )
        ctx.out.line(f"  the group's commands: {names}")
        return "FAIL", {"group": group, "command": name}
    if show_all:
        ctx.out.line(f"{group} — {group_help}")
        for cmd in commands:
            ctx.out.line(_prose_line(ctx, cmd))
        if group == "status":
            # The status group carries a config schema (design/
            # status.yaml) that an adopter must be able to discover
            # from the CLI alone (#170): its whole form also prints
            # the worked example, from the one copy in statuspacket.
            from .. import statuspacket

            for line in statuspacket.about_lines():
                ctx.out.line(line)
        return "INFO", {"group": group}
    if group == "status":
        ctx.out.line(
            f"{group} — {group_help} Every command's full text, and "
            f"the design/status.yaml worked example: "
            f"gameright {group} about --all"
        )
    else:
        ctx.out.line(
            f"{group} — {group_help} Every command's full text: "
            f"gameright {group} about --all"
        )
    for cmd in commands:
        ctx.out.line(_index_line(ctx, cmd))
    return "INFO", {"group": group}


def register_about(registry: Registry, group: str) -> None:
    """Register a group's ``about`` command (every group carries one)."""
    args = (
        Arg(
            "name",
            kind="positional",
            optional=True,
            help=(
                "One command of the group, named for its full text: "
                "the read serves that command's standing prose line. "
                "Omit for the index form."
            ),
        ),
        Arg(
            "all",
            kind="flag",
            help=(
                "Serve the whole listing: every command's full text "
                "(and, for status, the design/status.yaml worked "
                "example). The default serves the index — each "
                "command's name and one-line purpose."
            ),
        ),
    )
    if group == "look":
        # The look group alone carries the handler-path flag.
        args = args + (
            Arg(
                "verbose",
                kind="flag",
                help="Also show each command's handler path.",
            ),
        )
    registry.register(
        Command(
            name="about",
            group=group,
            help=f"List {group} commands; --all: whole, name: one text.",
            handler="gameright.core.definitions:about",
            args=args,
            access="read",
        )
    )
