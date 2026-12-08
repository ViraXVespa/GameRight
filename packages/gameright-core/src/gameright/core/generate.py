"""Generate the MCP tool list and the catalog from the command registry.

Redesign 2 from the tools audit — *one surface, generated twice*: commands
are defined once in ``registry.py``; this module renders the two derived
surfaces into ``generated/``:

- ``mcp_tools.json`` — the MCP ``tools/list`` entries for every command.
- ``catalog.md`` — the human/agent-readable command catalog.

Both are committed. ``python -m gameright.core.generate`` rewrites them;
``python -m gameright.core.generate --check`` exits 1 (RESULT FAIL) if either is
stale, so a definition change can never land without its surfaces. Output
is deterministic: no timestamps, stable ordering from the registry.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import contract
from .registry import Arg, Command, Registry, load_registry

MCP_FILE = "mcp_tools.json"
CATALOG_FILE = "catalog.md"


_JSON_TYPES = {"str": "string", "int": "integer", "float": "number"}


def _typed(arg: Arg, value: object) -> object:
    if arg.type == "int":
        return int(value)  # type: ignore[arg-type]
    if arg.type == "float":
        return float(value)  # type: ignore[arg-type]
    return value


def _arg_schema(arg: Arg) -> dict:
    if arg.kind == "flag":
        schema: dict = {"type": "boolean", "default": False}
    elif arg.many:
        schema = {"type": "array", "items": {"type": _JSON_TYPES[arg.type]}}
    else:
        schema = {"type": _JSON_TYPES[arg.type]}
    if arg.choices:
        enum = [_typed(arg, c) for c in arg.choices]
        if arg.many:
            schema["items"] = {"type": _JSON_TYPES[arg.type], "enum": enum}
        else:
            schema["enum"] = enum
    if arg.kind == "option" and not arg.many and arg.default is not None:
        schema["default"] = _typed(arg, arg.default)
    if arg.help:
        schema["description"] = arg.help
    return schema


def mcp_tools(registry: Registry) -> list[dict]:
    """The MCP tool list for every command in the registry."""
    tools = []
    for command in registry.commands():
        properties: dict = {}
        required: list[str] = []
        for arg in command.args:
            key = arg.name.replace("-", "_")
            properties[key] = _arg_schema(arg)
            if arg.kind == "positional" or (arg.kind == "option" and arg.required):
                required.append(key)
        input_schema: dict = {"type": "object", "properties": properties}
        if required:
            input_schema["required"] = required
        tools.append(
            {
                "name": command.tool_name,
                "description": command.help,
                "inputSchema": input_schema,
            }
        )
    return tools


def _arg_line(arg: Arg) -> str:
    if arg.kind == "positional":
        label = arg.name
    else:
        label = f"--{arg.name}"
    kind = arg.kind if arg.kind != "option" else f"option, {arg.type}"
    if arg.kind == "positional":
        kind = f"positional, {arg.type}"
    if arg.many:
        kind += ", one or more" if arg.kind == "positional" else ", repeatable"
    if arg.required:
        kind += ", required"
    if arg.default is not None:
        kind += f", default {arg.default}"
    line = f"- `{label}` ({kind})"
    if arg.help:
        line += f" — {arg.help}"
    return line


def catalog_md(registry: Registry) -> str:
    """The command catalog as markdown."""
    lines = [
        "# Command catalog",
        "",
        "Generated from the command registry by `python -m gameright.core.generate`.",
        "Do not edit by hand; change the definition and regenerate.",
        "",
    ]
    for group, purpose in registry.groups():
        lines.append(f"## {group} — {purpose}")
        lines.append("")
        for command in registry.commands(group):
            lines.append(f"### `gameright {command.id}`")
            lines.append("")
            lines.append(command.help)
            lines.append("")
            if command.args:
                lines.append("Arguments:")
                lines.append("")
                for arg in command.args:
                    lines.append(_arg_line(arg))
                lines.append("")
            else:
                lines.append("Arguments: none.")
                lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def render_all(registry: Registry) -> dict[str, str]:
    """Every generated file, as {filename: content}."""
    return {
        MCP_FILE: json.dumps(mcp_tools(registry), indent=2) + "\n",
        CATALOG_FILE: catalog_md(registry),
    }


def stale_files(root: Path, registry: Registry) -> list[str]:
    """Generated files whose committed content differs from the registry."""
    stale = []
    for name, content in render_all(registry).items():
        path = root / "generated" / name
        if not path.is_file() or path.read_text(encoding="utf-8") != content:
            stale.append(name)
    return stale


def write_all(root: Path, registry: Registry) -> list[str]:
    target = root / "generated"
    target.mkdir(parents=True, exist_ok=True)
    written = []
    for name, content in render_all(registry).items():
        (target / name).write_text(content, encoding="utf-8")
        written.append(name)
    return written


def repo_root() -> Path | None:
    """The checkout holding this package, or None when there is none.

    Core lives at ``packages/gameright-core`` in the checkout, so the
    root is found by walking up to the nearest ancestor carrying the
    repo's markers (``deps.toml`` + ``generated/``), not by counting
    parents — the count changed when this module moved out of
    ``src/wdbtools``.

    There is deliberately no fallback: the old one counted parents
    and landed in the venv's ``site-packages`` for a pip-installed
    package, so ``--check`` reported the checkout's current files
    "stale" against a phantom root and write mode created a
    ``generated/`` folder inside site-packages (round-19 audit
    F6). No markers found means no checkout — the caller refuses
    plainly rather than inventing a root."""
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "deps.toml").is_file() and (parent / "generated").is_dir():
            return parent
    return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="gameright-generate",
        description="Regenerate the MCP tool list and catalog from the registry.",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Write nothing; fail if a generated file is stale.",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=None,
        help="Repo root (default: the checkout holding this package).",
    )
    args = parser.parse_args(argv)
    root = args.root if args.root is not None else repo_root()
    registry = load_registry()

    def body(out: contract.Reporter) -> tuple[str, dict]:
        if root is None:
            out.line(
                "generate needs a GameRight checkout: no ancestor of this "
                "package carries the checkout markers (deps.toml + "
                "generated/), so there is no generated/ folder to check "
                "or write. Run it from inside a checkout, or pass --root "
                "with the checkout path. Nothing was written."
            )
            return "FAIL", {"error": "no-checkout"}
        if args.check:
            stale = stale_files(root, registry)
            if stale:
                for name in stale:
                    out.line(f"stale: generated/{name}")
                return "FAIL", {"stale": ",".join(stale)}
            out.line("generated surfaces are current")
            return "PASS", {"files": len(render_all(registry))}
        written = write_all(root, registry)
        for name in written:
            out.line(f"wrote generated/{name}")
        return "INFO", {"files": len(written)}

    return contract.run(body)


if __name__ == "__main__":
    sys.exit(main())
