"""Core's doc command definitions, from ``doc mcp-verify`` onward."""
from __future__ import annotations

from ..registry import Arg, Command, Registry, flag, read_form, stand_down


def register_doc_mcp_verify(registry: Registry) -> None:
    registry.register(
        Command(
            name="mcp-verify",
            group="doc",
            help="Verify an MCP attachment mechanically: launch the server (this install's own `gameright doc mcp` unless --server names another command), read its server_info, compare its served catalogue against the tree's generated one, prove dispatch with one read-class call, and print the lag verdict.",
            handler="gameright.core.mcpverify:mcp_verify",
            args=(
                Arg(
                    "root",
                    help="Tree to verify against: its generated/mcp_tools.json is the tree's side of the comparison (default: the project tree the working directory is in).",
                ),
                Arg(
                    "server",
                    help="The server command line to launch and verify (default: this install's own `gameright doc mcp`). Name another build's server here to prove it serves this tree's surface.",
                ),
                Arg(
                    "write",
                    kind="flag",
                    help="Launch the server in its write posture (--write is appended to the server command) and report that posture; without it the server is launched read-only.",
                ),
            ),
            access="write",
            posture=stand_down(
        "The mcp-verify surface", "its launched-server probe"
    ),
        )
    )
    registry.register(
        Command(
            name="mcp-fresh",
            group="doc",
            help="Read the version an attached MCP serve carries and its distance from landed main — the served checkout's head against origin/main, or the installed build's provenance where no checkout stands behind the serve — then refuse or refresh a stale serve for a setup or a walk, and say which.",
            handler="gameright.core.mcpfreshcmd:mcp_fresh",
            args=(
                Arg(
                    "form",
                    required=True,
                    choices=("setup", "walk"),
                    help="Which form is reading: setup or walk. A stale serve is refused, or fast-forwarded when --refresh is set, and the line names which. The surface does not proceed on a version this read did not return.",
                ),
                Arg(
                    "refresh",
                    kind="flag",
                    help="Fast-forward the served checkout to origin/main when the serve is behind. The process already attached still carries the code it started with until it is started again and read again.",
                ),
                Arg(
                    "server",
                    help="The server command line to launch and read (default: this install's own `gameright doc mcp`). Name another build's server here, as `gameright doc mcp-verify` does.",
                ),
                Arg(
                    "root",
                    help="Working directory for the launched server (default: the project tree the working directory is in).",
                ),
            ),
            access=lambda a: flag(a, "refresh"),
            posture=read_form(
        (("refresh", False),), "the read, without a refresh", specimens=({"refresh": True}, {})),
        )
    )

#: The definitions composition entry (GR #2460): the package's
#: definitions entry composes every module exposing ``register``.
register = register_doc_mcp_verify
