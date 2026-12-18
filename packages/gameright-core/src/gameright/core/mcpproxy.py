"""The proxy handler: every denominated MCP tool routes here.

A denominated command's handler is this one function (issue #998).
The registry denominated the tool at declaration time; the call
routes to the declared server and returns under the surface's own
contract — the tool's text as the body, the run's RESULT line as
the sign-off, the output store behind the budget — exactly as a
native command's answer stands. The call first reads the server's
live tool list and judges the denominated tool against it: a
provider that cannot be reached, a tool the server no longer
serves, a schema changed since declaration — each refuses in its
named state, and a drifted call is never dispatched. There is no
route for an undeclared server: a command this handler serves
without one refuses by name, because the registry denominates
nothing it routes to.
"""
from __future__ import annotations

from . import mcpclient, mcpdecl, mcpderive
from .registry import Context


def _arguments(route: mcpdecl.Route, args: object) -> dict:
    """The call's JSON arguments, from the parsed surface arguments:
    keyed by the schema's own property names (the denominated
    arguments carry them), flags always present as booleans,
    absent options omitted."""
    values: dict = {}
    for arg in route.tool.args:
        value = getattr(args, arg.name.replace("-", "_"), None)
        if arg.kind == "flag":
            values[arg.name] = bool(value)
        elif value is not None:
            values[arg.name] = list(value) if arg.many else value
    return values


def call(ctx: Context) -> tuple[str, dict]:
    """Serve one denominated tool call through its declared provider."""
    out = ctx.out
    route = mcpdecl.routes_for(ctx.registry).get(ctx.command.id)
    if route is None:
        out.line(
            f"{ctx.command.id}: no declared MCP provider serves this "
            "command — the registry denominates no route for it, and a "
            "server is served only where a toolset declares it. Nothing "
            "was called."
        )
        return "FAIL", {"error": "undeclared"}
    provider, tool = route.provider, route.tool
    provider_name = provider.name
    fields = {"provider": provider.name, "tool": tool.remote_name}
    try:
        live = mcpclient.list_tools(provider)
    except mcpclient.WireRefusal as exc:
        out.line(str(exc))
        return "FAIL", {**fields, "error": "provider-unreachable"}
    match = next(
        (t for t in live if str(t.get("name", "")) == tool.remote_name),
        None,
    )
    if match is None:
        out.line(
            f"declared MCP provider {provider.name!r} ({provider.owner}) "
            f"no longer serves {tool.remote_name!r} — its tool list "
            "changed since declaration (drift). The call was not "
            "dispatched; `gameright doc mcp-providers check` names the "
            "whole drift, and `enumerate` re-declares it."
        )
        return "FAIL", {**fields, "error": "tool-drift"}
    if mcpderive.schema_fingerprint(match.get("inputSchema") or {}) != (
        tool.schema_sha256
    ):
        out.line(
            f"declared MCP provider {provider.name!r} ({provider.owner}) "
            f"serves {tool.remote_name!r} under a changed input schema "
            "since declaration (drift). The call was not dispatched; "
            "`gameright doc mcp-providers check` names the whole drift, "
            "and `enumerate` re-declares it."
        )
        return "FAIL", {**fields, "error": "tool-drift"}
    try:
        result = mcpclient.call_tool(
            provider, tool.remote_name, _arguments(route, ctx.args)
        )
    except mcpclient.WireRefusal as exc:
        out.line(str(exc))
        return "FAIL", {**fields, "error": "call-failed"}
    texts = [
        str(block.get("text", ""))
        for block in result.get("content", [])
        if isinstance(block, dict) and block.get("type") == "text"
    ]
    for text in texts:
        for line in text.splitlines():
            out.line(line)
    if not texts:
        out.line("(the tool answered with no text content)")
    if result.get("isError"):
        return "FAIL", {**fields, "error": "tool-error"}
    return "INFO", fields
