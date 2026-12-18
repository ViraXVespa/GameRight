"""Declared MCP providers: the declaration, the record, the fold.

The denomination (issue #998): an MCP server enters GameRight's
surface only as a *declaration*. A toolset bundles
``data/mcp-providers.toml`` in its package (the deps.toml form,
issue #96), naming each provider's transport and endpoint and the
phase group its tools serve. The enumeration act (``gameright doc
mcp-providers enumerate``) speaks the MCP handshake to a declared
server and writes what it declares into the file's machine-kept
tail: per tool, the denominated command name, its access class, a
fingerprint of its input schema, and its arguments derived from
that schema (the derivation lives in ``gameright.core.mcpderive``;
discovery of the files in ``gameright.core.mcpdeclfind``).
:func:`fold_into` — called by ``load_registry`` after every
provider has registered — enters those denominated tools into the
registry as ordinary commands behind the one proxy handler
(``gameright.core.mcpproxy``). The registry never contacts a
server: the surface is exactly what the record denominates, a
re-enumeration is a re-declaration act rather than a live sync,
and a server no toolset declares is not served at all.
"""
from __future__ import annotations

import tomllib
import weakref
from dataclasses import dataclass
from pathlib import Path

from .registry import GROUP_NAMES, Arg, Command, Registry

DECLARATION_NAME = "mcp-providers.toml"
PROXY_HANDLER = "gameright.core.mcpproxy:call"
TRANSPORTS = ("stdio", "http")
CORE_OWNER = "gameright-core"


@dataclass(frozen=True)
class Tool:
    """One denominated tool: the record the enumeration act wrote."""

    name: str  # the denominated command name
    remote_name: str  # the name the server calls it
    description: str
    access: str  # "read" | "write"
    schema_sha256: str
    args: tuple[Arg, ...] = ()


@dataclass(frozen=True)
class Refused:
    """A tool the enumeration would not denominate, with its reason."""

    remote_name: str
    reason: str


@dataclass(frozen=True)
class Provider:
    """One declared MCP server, as a toolset's command provider."""

    name: str
    owner: str  # the declaring distribution
    group: str  # the phase group its tools serve in
    transport: str
    command: str  # stdio: the server's command line, named whole
    url: str  # http: the endpoint
    path: Path  # the declaration file carrying this provider
    tools: tuple[Tool, ...] = ()
    refused: tuple[Refused, ...] = ()

    @property
    def endpoint(self) -> str:
        return self.command if self.transport == "stdio" else self.url


@dataclass(frozen=True)
class Route:
    """Where a denominated command routes: its provider and tool."""

    provider: Provider
    tool: Tool


# ---- the record: parsing a declaration file ---------------------

def _arg_from_record(tool: str, name: str, table: object) -> Arg:
    if not isinstance(table, dict):
        raise ValueError(f"tool {tool!r}: argument {name!r} is not a table")
    kind = str(table.get("kind", ""))
    if kind not in ("option", "flag"):
        raise ValueError(f"tool {tool!r}: argument {name!r}: bad kind {kind!r}")
    return Arg(
        name,
        kind=kind,
        type=str(table.get("type", "str")),
        required=bool(table.get("required", False)) and kind != "flag",
        many=bool(table.get("many", False)),
        help=str(table.get("help", "")),
        choices=tuple(str(c) for c in table.get("choices", ())),
    )


def _tool_from_record(name: str, table: object) -> Tool:
    if not isinstance(table, dict):
        raise ValueError(f"tool {name!r}: not a table")
    args = tuple(
        _arg_from_record(name, arg_name, arg_table)
        for arg_name, arg_table in (table.get("args") or {}).items()
    )
    return Tool(
        name=name,
        remote_name=str(table.get("remote_name", name)),
        description=str(table.get("description", "")),
        access=str(table.get("access", "write")),
        schema_sha256=str(table.get("schema_sha256", "")),
        args=args,
    )


def _provider_from_record(
    name: str, table: object, owner: str, path: Path
) -> Provider:
    if not isinstance(table, dict):
        raise ValueError(f"{path}: provider {name!r} is not a table")
    transport = str(table.get("transport", ""))
    if transport not in TRANSPORTS:
        raise ValueError(
            f"{path}: provider {name!r}: transport must be one of "
            f"{', '.join(TRANSPORTS)}"
        )
    command = str(table.get("command", ""))
    url = str(table.get("url", ""))
    if transport == "stdio" and not command:
        raise ValueError(
            f"{path}: provider {name!r}: a stdio provider names its "
            "'command' — the server's command line, named whole"
        )
    if transport == "http" and not url:
        raise ValueError(
            f"{path}: provider {name!r}: an http provider names its 'url'"
        )
    group = str(table.get("group", ""))
    if group not in GROUP_NAMES:
        raise ValueError(
            f"{path}: provider {name!r}: group {group!r} is not a phase "
            f"group (one of {', '.join(GROUP_NAMES)})"
        )
    tools = tuple(
        _tool_from_record(tool_name, tool_table)
        for tool_name, tool_table in (table.get("tools") or {}).items()
    )
    refused = tuple(
        Refused(str(remote), str((t or {}).get("reason", "")))
        for remote, t in (table.get("refused") or {}).items()
    )
    return Provider(
        name=name, owner=owner, group=group, transport=transport,
        command=command, url=url, path=path, tools=tools, refused=refused,
    )


def parse_declaration(text: str, owner: str, path: Path) -> list[Provider]:
    """The providers one declaration file denominates.

    Parse and shape errors raise ValueError in plain words: a
    declaration that cannot be read is a broken install, and its
    error propagates like a provider module that cannot import.
    """
    try:
        raw = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        raise ValueError(
            f"{path}: the MCP provider declaration does not parse: {exc}"
        ) from exc
    providers = raw.get("providers", {})
    if not isinstance(providers, dict):
        raise ValueError(f"{path}: 'providers' must be a table of providers")
    return sorted(
        (
            _provider_from_record(name, table, owner, path)
            for name, table in providers.items()
        ),
        key=lambda p: p.name,
    )


# ---- the fold: denominated tools enter the registry -------------

_routes: weakref.WeakKeyDictionary = weakref.WeakKeyDictionary()


def routes_for(registry: Registry) -> dict[str, Route]:
    """The registry's denominated routes, {command id: Route} —
    held beside the registry the way the MCP server holds its
    per-registry parser: a registry is fully folded before it is
    served, so the table cannot go stale in a session."""
    routes = _routes.get(registry)
    if routes is None:
        routes = {}
        _routes[registry] = routes
    return routes


def fold_into(
    registry: Registry, sources: list[tuple[str, Path]] | None = None
) -> list[Provider]:
    """Register every denominated tool as a command, behind the
    one proxy handler, and record its route. A denominated name
    colliding with a standing command is a hard error naming the
    provider, like any duplicate registration."""
    from . import mcpdeclfind

    providers = mcpdeclfind.load_declarations(sources)
    routes = routes_for(registry)
    for provider in providers:
        for tool in provider.tools:
            first = tool.description.splitlines()[0] if tool.description else ""
            help_text = first or (
                f"Tool {tool.remote_name} of the declared MCP provider "
                f"{provider.name} ({provider.owner})."
            )
            command = Command(
                name=tool.name, group=provider.group, help=help_text,
                handler=PROXY_HANDLER, args=tool.args,
            )
            try:
                registry.register(command)
            except ValueError as exc:
                raise ValueError(
                    f"declared MCP provider {provider.name!r} "
                    f"({provider.owner}): {exc}"
                ) from exc
            routes[command.id] = Route(provider=provider, tool=tool)
    return providers
