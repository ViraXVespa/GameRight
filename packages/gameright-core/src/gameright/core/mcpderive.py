"""Derivation: a declared server's live tool list becomes the record.

The enumeration act reads a server's ``tools/list`` answer and
denominates each entry (issue #998): the command name the remote
name denominates to, the access class the server's own annotation
earns, a fingerprint of the input schema, and the registry
arguments the schema maps onto. A tool whose schema does not map
is not half-served: it comes back as a :class:`Refused` carrying
its plain reason, and the enumeration records the refusal beside
the tools it denominated — accounted, never silent.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import replace

from .mcpdecl import Provider, Refused, Tool
from .registry import Arg

_ARG_NAME = re.compile(r"[A-Za-z][A-Za-z0-9_-]*\Z")
_SCALARS = {"string": "str", "integer": "int", "number": "float"}


def schema_fingerprint(schema: object) -> str:
    """A sha256 over the schema's canonical JSON — the drift judge."""
    canonical = json.dumps(
        schema if isinstance(schema, dict) else {},
        sort_keys=True, separators=(",", ":"), default=repr,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def denominate_name(remote: str) -> str | None:
    """The command name a remote tool name denominates to, or None
    when nothing nameable stands (``weather/get`` -> ``weather-get``)."""
    name = re.sub(r"[^a-z0-9]+", "-", remote.lower()).strip("-")
    return name or None


def _derive_args(schema: object) -> tuple[tuple[Arg, ...] | None, str | None]:
    """(args, None) when every property of the tool's input schema
    maps onto the registry's argument kinds, else (None, the plain
    reason the tool is refused). Options carry the schema's own
    names and required set; a boolean is a flag; an array of
    scalars is a repeatable option; anything richer — an object, a
    nested array, an untyped property — does not map."""
    if not isinstance(schema, dict):
        return None, "the tool declares no input schema object"
    props = schema.get("properties", {})
    if not isinstance(props, dict):
        return None, "the tool's input schema 'properties' is not an object"
    required = schema.get("required", [])
    required = set(required) if isinstance(required, list) else set()
    args: list[Arg] = []
    for pname, prop in props.items():
        if not _ARG_NAME.match(pname):
            return None, f"argument name {pname!r} is not a nameable argument"
        if not isinstance(prop, dict):
            return None, f"argument {pname!r} carries no schema object"
        ptype = prop.get("type")
        help_text = str(prop.get("description", ""))
        is_required = pname in required
        if ptype == "boolean":
            args.append(Arg(pname, kind="flag", help=help_text))
        elif ptype in _SCALARS:
            enum = prop.get("enum")
            choices = (
                tuple(str(c) for c in enum)
                if ptype == "string"
                and isinstance(enum, list)
                and all(isinstance(c, str) for c in enum)
                else ()
            )
            args.append(
                Arg(pname, type=_SCALARS[ptype], required=is_required,
                    help=help_text, choices=choices)
            )
        elif ptype == "array":
            items = prop.get("items")
            itype = items.get("type") if isinstance(items, dict) else None
            if itype not in _SCALARS:
                return None, (
                    f"argument {pname!r} is an array of "
                    f"{itype or 'unspecified'} items, which does not map "
                    "onto the registry's argument kinds"
                )
            args.append(
                Arg(pname, type=_SCALARS[itype], required=is_required,
                    many=True, help=help_text)
            )
        else:
            return None, (
                f"argument {pname!r} has type {ptype!r}, which does not "
                "map onto the registry's argument kinds"
            )
    return tuple(args), None


def tool_from_live(raw_tool: dict) -> Tool | Refused:
    """One live tools/list entry, denominated — or refused, with
    its reason. The access class is the server's own word: its
    ``readOnlyHint`` annotation earns "read"; anything else is
    "write", the safe side of a read-only default."""
    remote = str(raw_tool.get("name", ""))
    name = denominate_name(remote)
    if name is None:
        return Refused(remote, "its name denominates to no command name")
    schema = raw_tool.get("inputSchema") or {}
    args, refusal = _derive_args(schema)
    if refusal is not None:
        return Refused(remote, refusal)
    annotations = raw_tool.get("annotations")
    access = (
        "read"
        if isinstance(annotations, dict)
        and annotations.get("readOnlyHint") is True
        else "write"
    )
    return Tool(
        name=name,
        remote_name=remote,
        description=str(raw_tool.get("description", "")).strip(),
        access=access,
        schema_sha256=schema_fingerprint(schema),
        args=args or (),
    )


def enumerated(provider: Provider, live_tools: list) -> Provider:
    """The provider as a fresh enumeration denominates it: its
    tools and refusals replaced whole by the live list's reading."""
    tools: list[Tool] = []
    refused: list[Refused] = []
    for raw_tool in live_tools:
        if not isinstance(raw_tool, dict):
            continue
        outcome = tool_from_live(raw_tool)
        (tools if isinstance(outcome, Tool) else refused).append(outcome)
    return replace(
        provider,
        tools=tuple(sorted(tools, key=lambda t: t.name)),
        refused=tuple(sorted(refused, key=lambda r: r.remote_name)),
    )
