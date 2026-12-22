"""Verify an MCP attachment mechanically: ``gameright doc mcp-verify``.

The attach-and-verify check used to be a bundled skill
(``attach-and-verify-mcp``): an agent launched the server, read
``server_info``'s answers, compared the served catalogue against
the tree's generated one and proved dispatch with one read-class
call — deterministic comparisons carried as agent prose, at token
prices, every time. The Author's stated form (issue #583) named
it a pinning dependent skill — tool-shaped work — and her verdict
(issue #717) mechanized it: this command performs the comparisons
itself and prints the lag verdict, and the skill retired on this
command's landing. The verification survives as machinery, which
is the form it always wanted.

The command launches the named server command (by default this
install's own ``gameright doc mcp``), speaks one stdio session
(the wire half, :mod:`gameright.core.mcpwire`) — ``initialize``,
``tools/list``, the ``gameright_server`` root's ``server_info``
and ``orient`` ops, and one read-class dispatch probe
(``gameright_doc`` op ``skills``) — and judges what the server
answered against the tree's side (the judgement half,
:mod:`gameright.core.mcpjudge`): the running version and the
tree's generated catalogue, ``generated/mcp_tools.json``.

A surface that cannot be read at all — the server command does
not start, the server never answers, the tree's catalogue file
is missing or unparseable — refuses in plain words before any
verdict: the command never fabricates a verdict over an unread
surface. The one write is the catalogue's own
materialization: the file is an unversioned instance (issue
#1747), so a tree where it does not stand has it generated
from its own registry before the read. The launched server
is the only process, and the probe is verified read-class
against the registry's own classification before it is
dispatched.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from . import platformfact

from . import __version__, mcp, platformfact
from .found import _root
from .mcpjudge import judge
from .mcpwire import PROBE_OP, PROBE_ROOT, _Refusal, _session
from .registry import Context

__all__ = ["mcp_verify", "judge", "_Refusal", "PROBE_OP", "PROBE_ROOT"]


def _tree_catalogue(root: Path) -> list:
    """The tree's generated catalogue: the file the tree's own
    generator writes, read as the tree's side of the comparison.
    A file that cannot be read refuses the run in plain words —
    no verdict is ever fabricated over an unread surface."""
    path = root / "generated" / "mcp_tools.json"
    if not path.is_file():
        # The catalogue is an unversioned instance (issue
        # #1747): a tree that carries the registry's source
        # materializes it on the read, from its own code —
        # the one write this command makes, of a derived
        # file git does not carry. A tree without the source
        # has no tree side to materialize, and refuses as
        # before.
        from . import generate

        ok, lines = generate.run_tree_generate(root)
        if not ok or not path.is_file():
            detail = lines[-1] if lines else "the generation failed"
            raise _Refusal(
                "the tree's generated catalogue does not stand "
                f"at {path} and could not be materialized from "
                f"the tree's registry: {detail}. Without it "
                "there is no tree side to verify against, and "
                "nothing was verified."
            )
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise _Refusal(
            f"the tree's generated catalogue at {path} could not be "
            f"read: {exc}. Nothing was verified."
        ) from exc
    tools = data.get("tools") if isinstance(data, dict) else None
    if not isinstance(tools, list) or not tools:
        raise _Refusal(
            f"the tree's generated catalogue at {path} carries no tools "
            "list — it is not the generated catalogue's shape, and "
            "nothing was verified."
        )
    return tools




def _default_server_command(write: bool) -> list[str]:
    """This install's own server: the gameright executable beside
    the running interpreter (the wheelsmoke/watchact shape)."""
    command = [str(platformfact.sibling_program("gameright")), "doc", "mcp"]
    if write:
        command.append("--write")
    return command


def mcp_verify(ctx: Context) -> tuple[str, dict]:
    """``gameright doc mcp-verify``: launch the server, judge its
    answers against the tree, print the lag verdict."""
    out = ctx.out
    probe_command = ctx.registry.get("doc", PROBE_OP)
    if mcp.command_writes(probe_command, {}):
        out.line(
            f"the dispatch probe ({PROBE_ROOT} op {PROBE_OP}) is not "
            "read-class in this registry, so it cannot prove dispatch; "
            "nothing was verified."
        )
        return "FAIL", {"error": "probe-not-read-class"}
    root = _root(ctx)
    try:
        tree_tools = _tree_catalogue(root)
    except _Refusal as exc:
        out.line(str(exc))
        return "FAIL", {"error": "catalogue-unreadable"}
    write = bool(getattr(ctx.args, "write", False))
    server_arg = str(getattr(ctx.args, "server", "") or "")
    if server_arg:
        server_cmd = platformfact.split_command(server_arg)
        if write:
            server_cmd.append("--write")
    else:
        server_cmd = _default_server_command(write)
    if not server_cmd:
        out.line("the server command is empty; nothing was verified.")
        return "FAIL", {"error": "no-server-command"}
    try:
        responses = _session(server_cmd, root)
        lines, fields = judge(responses, tree_tools, __version__, write)
    except _Refusal as exc:
        out.line(str(exc))
        return "FAIL", {"error": "server-unreadable"}
    out.line(
        f"Attach and verify: {' '.join(server_cmd)} against the tree "
        f"at {root}"
    )
    for line in lines:
        out.line(line)
    if fields["lag"] == "none" and fields["problems"] == "none":
        out.line(
            "verdict: verified — the attachment serves this tree's surface"
        )
        return "PASS", fields
    out.line(
        "verdict: lag — the attachment does not serve this tree's "
        "surface; the lines above name the differences"
    )
    return "FAIL", fields
