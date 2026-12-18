"""``gameright doc mcp-providers``: the declared MCP providers, worked.

Three acts over the declarations the installed toolsets bundle
(issue #998; the record and its fold live in
``gameright.core.mcpdecl``):

- ``list`` (the default) prints every declared provider — its
  owner, transport and endpoint, the group its tools serve — with
  its denominated tools and its recorded refusals. A provider no
  enumeration has denominated yet is named as standing owed.
- ``enumerate`` is the declaration act: it speaks the MCP
  handshake to each declared server and rewrites that provider's
  machine-kept span in its declaration file with what the server
  declares. It writes, and it is the only act here that does.
- ``check`` re-reads each declared server's live tool list
  against the record and names every difference — served but not
  denominated, denominated but no longer served, a schema
  changed, a provider unreachable or never enumerated. It writes
  nothing.

A provider named with ``--provider`` that no installed toolset
declares refuses in plain words on every act: undeclared servers
are not enumerated, checked, or served — the declined form of
issue #998's candidate, enforced at the door.
"""
from __future__ import annotations

from . import mcpclient, mcpdecl, mcpdeclfind, mcpdeclwrite, mcpderive
from .registry import Context


def _select(
    providers: list[mcpdecl.Provider], wanted: str
) -> tuple[list[mcpdecl.Provider], str | None]:
    """The providers an act works on, or (none, the refusal)."""
    if not wanted:
        return providers, None
    matches = [p for p in providers if p.name == wanted]
    if not matches:
        return [], (
            f"no installed toolset declares an MCP provider named "
            f"{wanted!r} — undeclared servers are not enumerated, "
            "checked, or served. Nothing was done."
        )
    if len(matches) > 1:
        owners = ", ".join(sorted(p.owner for p in matches))
        return [], (
            f"the name {wanted!r} is declared by more than one "
            f"toolset ({owners}); name a provider only its own "
            "toolset declares. Nothing was done."
        )
    return matches, None


def _list(providers: list[mcpdecl.Provider], out) -> tuple[str, dict]:
    tools = 0
    for provider in providers:
        out.line(
            f"{provider.name} — declared by {provider.owner}: "
            f"{provider.transport} at {provider.endpoint}; its tools "
            f"serve in the {provider.group} group"
        )
        if not provider.tools and not provider.refused:
            out.line(
                "  declared, not yet enumerated — no tools are served "
                "for it until `gameright doc mcp-providers enumerate` "
                "denominates them"
            )
        for tool in provider.tools:
            tools += 1
            out.line(
                f"  gameright {provider.group} {tool.name} — serves the "
                f"provider's {tool.remote_name} ({tool.access})"
            )
        for refused in provider.refused:
            out.line(
                f"  refused: {refused.remote_name} — {refused.reason}"
            )
    return "INFO", {"providers": len(providers), "tools": tools}


def _enumerate(
    providers: list[mcpdecl.Provider], out
) -> tuple[str, dict]:
    failed = 0
    tools = 0
    for provider in providers:
        try:
            live = mcpclient.list_tools(provider)
        except mcpclient.WireRefusal as exc:
            out.line(str(exc))
            failed += 1
            continue
        updated = mcpderive.enumerated(provider, live)
        try:
            mcpdeclwrite.rewrite_declaration(updated)
        except OSError as exc:
            out.line(
                f"declared MCP provider {provider.name!r} "
                f"({provider.owner}): its declaration at {provider.path} "
                f"could not be rewritten: {exc}. Enumeration writes the "
                "toolset's own declaration, in the toolset's source "
                "tree; an installed package's data may stand read-only."
            )
            failed += 1
            continue
        tools += len(updated.tools)
        out.line(
            f"{provider.name} ({provider.owner}): enumerated "
            f"{len(updated.tools)} tool(s) into {provider.path}"
        )
        for refused in updated.refused:
            out.line(f"  refused: {refused.remote_name} — {refused.reason}")
    fields = {"providers": len(providers), "tools": tools}
    if failed:
        return "FAIL", {**fields, "failed": failed}
    return "PASS", fields


def _drift_lines(
    provider: mcpdecl.Provider, live: list
) -> list[str]:
    """The named differences between the record and the live list."""
    live_by_name = {
        str(t.get("name", "")): t for t in live if isinstance(t, dict)
    }
    denominated = {t.remote_name: t for t in provider.tools}
    lines = []
    for remote in sorted(set(live_by_name) - set(denominated)):
        lines.append(
            f"{provider.name}: the server serves {remote!r}, which the "
            "record does not denominate — `enumerate` re-declares it"
        )
    for remote in sorted(set(denominated) - set(live_by_name)):
        lines.append(
            f"{provider.name}: {remote!r} is denominated but the "
            "server no longer serves it"
        )
    for remote in sorted(set(denominated) & set(live_by_name)):
        live_schema = live_by_name[remote].get("inputSchema") or {}
        if mcpderive.schema_fingerprint(live_schema) != (
            denominated[remote].schema_sha256
        ):
            lines.append(
                f"{provider.name}: {remote!r}'s input schema changed "
                "since declaration"
            )
    return lines


def _check(providers: list[mcpdecl.Provider], out) -> tuple[str, dict]:
    failed = 0
    checked = 0
    for provider in providers:
        if not provider.tools and not provider.refused:
            out.line(
                f"{provider.name} ({provider.owner}): declared but "
                "never enumerated — there is no record to check "
                "against; `enumerate` denominates it first"
            )
            failed += 1
            continue
        try:
            live = mcpclient.list_tools(provider)
        except mcpclient.WireRefusal as exc:
            out.line(str(exc))
            failed += 1
            continue
        checked += 1
        lines = _drift_lines(provider, live)
        for line in lines:
            out.line(line)
        if lines:
            failed += 1
        else:
            out.line(
                f"{provider.name} ({provider.owner}): the live tool "
                "list matches the record"
            )
    fields = {"providers": len(providers), "checked": checked}
    if failed:
        return "FAIL", {**fields, "failed": failed}
    return "PASS", fields


def mcp_providers(ctx: Context) -> tuple[str, dict]:
    """``gameright doc mcp-providers``: list, enumerate, or check
    the MCP providers the installed toolsets declare."""
    out = ctx.out
    action = str(getattr(ctx.args, "action", "") or "list")
    wanted = str(getattr(ctx.args, "provider", "") or "")
    providers = mcpdeclfind.load_declarations()
    if not providers:
        out.line(
            "no installed toolset declares an MCP provider — a "
            "toolset declares one in its bundled data/mcp-providers.toml, "
            "and undeclared servers are not served"
        )
        return "INFO", {"providers": 0}
    selected, problem = _select(providers, wanted)
    if problem is not None:
        out.line(problem)
        return "FAIL", {"error": "no-such-provider"}
    if action == "enumerate":
        return _enumerate(selected, out)
    if action == "check":
        return _check(selected, out)
    return _list(selected, out)
