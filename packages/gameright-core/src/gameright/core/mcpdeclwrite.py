"""The enumeration act's write: a declaration file's kept tail.

A declaration file is two writings in one document: the toolset's
own provider stanzas, authored, and below a per-provider marker
the machine-kept span the enumeration act owns — that provider's
denominated tools and refusals as TOML tables. Rewriting a
provider replaces exactly its span (or appends it when the file
carries none) and leaves every other byte — the authored stanzas,
another provider's span — as it stood. The span is regenerated
whole from the enumerated model, never edited in place, so the
file's kept tail is always the last enumeration's exact record.
"""
from __future__ import annotations

import json

from .mcpdecl import Provider


def _q(value: str) -> str:
    """A TOML basic string: JSON's escaping is TOML's for these."""
    return json.dumps(value)


def _start(provider: Provider) -> str:
    return (
        f"# gameright-mcp-providers: the enumerated tools of provider "
        f"{provider.name!r} — machine-kept, written by `gameright doc "
        "mcp-providers enumerate`; do not edit by hand"
    )


def _end(provider: Provider) -> str:
    return (
        f"# gameright-mcp-providers: end of the enumerated tools of "
        f"provider {provider.name!r}"
    )


def render_span(provider: Provider) -> str:
    """One provider's machine-kept span, as TOML text."""
    lines = [_start(provider)]
    head = f"[providers.{_q(provider.name)}"
    for tool in provider.tools:
        lines.append(f"{head}.tools.{tool.name}]")
        lines.append(f"remote_name = {_q(tool.remote_name)}")
        lines.append(f"description = {_q(tool.description)}")
        lines.append(f"access = {_q(tool.access)}")
        lines.append(f"schema_sha256 = {_q(tool.schema_sha256)}")
        for arg in tool.args:
            lines.append(f"{head}.tools.{tool.name}.args.{arg.name}]")
            lines.append(f"kind = {_q(arg.kind)}")
            lines.append(f"type = {_q(arg.type)}")
            lines.append(f"required = {'true' if arg.required else 'false'}")
            lines.append(f"many = {'true' if arg.many else 'false'}")
            if arg.help:
                lines.append(f"help = {_q(arg.help)}")
            if arg.choices:
                rendered = ", ".join(_q(c) for c in arg.choices)
                lines.append(f"choices = [{rendered}]")
        lines.append("")
    for refused in provider.refused:
        lines.append(f"{head}.refused.{_q(refused.remote_name)}]")
        lines.append(f"reason = {_q(refused.reason)}")
        lines.append("")
    lines.append(_end(provider))
    return "\n".join(lines)


def rewrite_declaration(provider: Provider) -> None:
    """Replace the provider's span in its declaration file with a
    fresh render of its enumerated record (appending the span when
    the file carries none). Raises OSError when the file cannot be
    written — an installed package's data is read-only in place,
    and the caller names that refusal plainly."""
    text = provider.path.read_text(encoding="utf-8")
    lines = text.splitlines()
    start = end = None
    for i, line in enumerate(lines):
        if line == _start(provider):
            start = i
        elif start is not None and line == _end(provider):
            end = i
            break
    span = render_span(provider).splitlines()
    if start is None or end is None:
        merged = lines + ([""] if lines and lines[-1] else []) + span
    else:
        merged = lines[:start] + span + lines[end + 1:]
    provider.path.write_text(
        "\n".join(merged) + "\n", encoding="utf-8", newline="\n"
    )
