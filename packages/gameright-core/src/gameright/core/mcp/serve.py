from __future__ import annotations
import sys
from typing import TextIO
from ..registry import Command, Context, Registry
from .server import Server


def serve(
    registry: Registry,
    write: bool = False,
    inp: TextIO | None = None,
    out: TextIO | None = None,
) -> int:
    """Run the server on the given streams (standard input/output by default)."""
    server = Server(registry, write=write)
    inp = sys.stdin if inp is None else inp
    out = sys.stdout if out is None else out
    for line in inp:
        if not line.strip():
            continue
        response = server.handle(line)
        if response is not None:
            out.write(response + "\n")
            out.flush()
    return 0


def mcp(ctx: Context) -> tuple[str, dict]:
    """Handler for ``gameright doc mcp``: serve until stdin reaches EOF."""
    write = bool(getattr(ctx.args, "write", False))
    if bool(getattr(ctx.args, "progressive", False)):
        from ..progressive.server import serve_progressive

        serve_progressive(ctx.registry)
        return "INFO", {"tools": 3, "progressive": True, "write": False}
    serve(ctx.registry, write=write)
    return "INFO", {"tools": len(ctx.registry.commands()), "write": write}
