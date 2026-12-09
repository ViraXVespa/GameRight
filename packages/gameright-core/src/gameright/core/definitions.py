"""Core's own command definitions: ``doc changelog``, ``prove deps``, ``doc mcp``, ``setup ci``.

The registry is federated (see ``registry.load_registry``): toolsets
register through the ``gameright.commands`` entry point, but these four
commands are core's own — their handlers live in this package
(``changelog``, ``deps``, ``mcp`` and ``cisetup``), they are the load-bearing mechanics every
consumer repo needs, and they must work with nothing but gameright-core
installed. Core registers them itself, before any discovered provider.
The ``setup`` group is core's own too, so core registers its ``about``
itself (no toolset provider carries that group).

This module also carries the one handler every group shares:
``about``, which describes its group and lists the group's commands
*from the registry*, so what the user sees at runtime is the same data
the MCP list and the catalog are generated from. It lives in core —
not in any one toolset — because every toolset needs it; a provider
registers its group's ``about`` through ``register_about`` below.
"""
from __future__ import annotations

from .registry import Arg, Command, Context, Registry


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
            handler="gameright.core.definitions:about",
            args=args,
        )
    )


def register(registry: Registry) -> None:
    register_about(registry, "setup")
    registry.register(
        Command(
            name="ci",
            group="setup",
            help="Generate the GitHub Actions workflow for this tree's GameRight checks (.github/workflows/gameright.yml); --auto-render also generates the workflow that keeps generated surfaces fresh on the default branch.",
            handler="gameright.core.cisetup:ci",
            args=(
                Arg(
                    "root",
                    help="Repo tree to set up (default: the project tree the working directory is in).",
                ),
                Arg(
                    "check",
                    kind="flag",
                    help="Drift read only: PASS while the installed workflow is what this tree and version would generate; write nothing.",
                ),
                Arg(
                    "force",
                    kind="flag",
                    help="Overwrite an existing workflow that differs from a fresh generation (without it, a differing file is a refusal).",
                ),
                Arg(
                    "auto-render",
                    kind="flag",
                    help="Also generate .github/workflows/gameright-autorender.yml: on every push to the default branch it re-renders the tree's generated surfaces (the roadmap render today) and commits any changes back, so they never sit stale on the default branch.",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="changelog",
            group="doc",
            help="Changelog mechanics: check entries, derive the next version, assemble a release.",
            handler="gameright.core.changelog:changelog",
            args=(
                Arg(
                    "action",
                    kind="positional",
                    help="What to do: check a change set, derive the next version, or assemble a release.",
                    choices=("check", "next", "assemble"),
                ),
                Arg(
                    "root",
                    help="Repo tree to work on (default: the project tree the working directory is in).",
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
    registry.register(
        Command(
            name="mcp",
            group="doc",
            help="Serve the command registry as an MCP server over stdio: every command as a tool, read-only unless --write.",
            handler="gameright.core.mcp:mcp",
            args=(
                Arg(
                    "write",
                    kind="flag",
                    help="Allow write commands; without it the server is read-only and write commands refuse plainly.",
                ),
            ),
        )
    )
    registry.register(
        Command(
            name="deps",
            group="prove",
            help="Check this machine against the installed toolsets' deps.toml manifests: every external dep they need, found or missing.",
            handler="gameright.core.deps:deps",
            args=(),
        )
    )
