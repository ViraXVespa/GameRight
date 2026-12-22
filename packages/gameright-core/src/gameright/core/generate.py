"""Generate the MCP tool list, the catalog, and the job index.

Redesign 2 from the tools audit — *one surface, generated twice*: commands
are defined once in ``registry.py``; this module renders the derived
surfaces into ``generated/``:

- ``mcp_tools.json`` — the MCP ``tools/list`` entries: one root per
  phase group plus the server root (the roots×actions projection).
  An unversioned instance (issue #1747): generated, not committed.
- ``catalog.md`` — the human/agent-readable command catalog.
  Committed.
- ``jobs.md`` — the job-first index: one row per command (the
  command, the first sentence of its help, its group), grouped
  by group. Committed beside the catalog. ``prove catalogs``
  fails when a command has no row or a row names no command
  (issue #1811). Byte-staleness stays a regeneration note
  (issue #732).

``python -m gameright.core.generate`` rewrites them;
``python -m gameright.core.generate --check`` exits 1 (RESULT FAIL) if one is
stale. Since issue #732 the surfaces are regenerated at landing: a
definition change lands on its own, and the landing machinery (the
auto-render on the default branch, the watcher's reconcile act)
regenerates the surfaces from the landed tree's own code —
:func:`run_tree_generate` — with ``--check`` as the verification that
the regeneration is clean and idempotent on the landed tree. No
PR-time gate taxes a change for its committed copies' freshness:
derived content carries no decisions, so it pays no adjudication
(issue #731). Output is deterministic: no timestamps, stable
ordering from the registry.

Every surface carries its *producer stamp* (waste-audit R4): the
gameright version that produced it, the command count, and a sha256
fingerprint of the registry content it was generated from, embedded in
the artefact itself. The fingerprint is the load-bearing part — the
2026-12-09 failures were same-version regenerations from stale or
partial-registry installs that silently produced truncated surfaces;
a version alone would not have caught them. The stamp is a pure
function of the registry and the version (no timestamps, no paths),
so identical inputs stamp identically on any machine. ``--check``
verifies each file's stamp against the current registry and names
both fingerprints when they disagree; a file with no stamp fails as
unstamped, never as matching.
"""
from __future__ import annotations

import argparse
import dataclasses
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from . import __version__, contract
from .registry import Arg, Command, Registry, load_registry

MCP_FILE = "mcp_tools.json"
CATALOG_FILE = "catalog.md"
JOBS_FILE = "jobs.md"
# Order is the registry surface's path order (catalog, job index,
# then the unversioned MCP list).
REGISTRY_FILES = (CATALOG_FILE, JOBS_FILE, MCP_FILE)


# ---------------------------------------------------------------------------
# producer stamp (R4)
# ---------------------------------------------------------------------------


def registry_fingerprint(registry: Registry) -> str:
    """A sha256 over the registry's canonical serialization.

    The canonical form is the group table plus every command
    definition (name, group, help, handler, arguments) as JSON with
    sorted keys — everything the generated surfaces are rendered
    from. Deterministic for identical inputs: no timestamps, no
    paths, no machine state.
    """
    payload = {
        "groups": [list(group) for group in registry.groups()],
        "commands": [dataclasses.asdict(c) for c in registry.commands()],
    }
    canonical = json.dumps(payload, sort_keys=True, default=repr)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def producer_stamp(registry: Registry) -> dict:
    """The identity of the producer of a generated surface."""
    return {
        "gameright": __version__,
        "commands": len(registry.commands()),
        "registry_sha256": registry_fingerprint(registry),
    }


def stamp_text(stamp: dict) -> str:
    """The stamp as one line of text — the form catalog.md and the
    showcase pages carry, and the form the check messages quote."""
    return (
        f"gameright {stamp['gameright']} · registry: "
        f"{stamp['commands']} commands · sha256: {stamp['registry_sha256']}"
    )


_STAMP_TEXT_RE = re.compile(
    r"gameright (\S+) · registry: (\d+) commands · sha256: ([0-9a-f]{64})"
)


def _stamp_from_text(text: str) -> dict | None:
    match = _STAMP_TEXT_RE.search(text)
    if match is None:
        return None
    return {
        "gameright": match.group(1),
        "commands": int(match.group(2)),
        "registry_sha256": match.group(3),
    }


def file_stamp(name: str, text: str) -> dict | None:
    """The producer stamp embedded in a generated file, or None.

    ``mcp_tools.json`` carries the stamp as the ``producer`` object
    of its JSON document; ``catalog.md`` and ``jobs.md`` carry it
    as a text line.
    A pre-stamp ``mcp_tools.json`` (a bare tools array) has no stamp.
    """
    if name == MCP_FILE:
        try:
            document = json.loads(text)
        except json.JSONDecodeError:
            return None
        if not isinstance(document, dict):
            return None
        producer = document.get("producer")
        if not isinstance(producer, dict):
            return None
        try:
            return {
                "gameright": str(producer["gameright"]),
                "commands": int(producer["commands"]),
                "registry_sha256": str(producer["registry_sha256"]),
            }
        except (KeyError, TypeError, ValueError):
            return None
    return _stamp_from_text(text)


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


def _command_schema(command: Command) -> dict:
    """One command's input schema, exactly as the flat list served it."""
    properties: dict = {}
    required: list[str] = []
    for arg in command.args:
        key = arg.name.replace("-", "_")
        properties[key] = _arg_schema(arg)
        if (arg.kind == "positional" and not arg.optional) or (
            arg.kind == "option" and arg.required
        ):
            required.append(key)
    input_schema: dict = {"type": "object", "properties": properties}
    if required:
        input_schema["required"] = required
    return input_schema


#: The server root: not a registry group — the server's own discovery
#: surface (``orient`` / ``server_info``), DepthDriver #563's shape.
#: It is served by the MCP server, never registered as a command; a
#: test pins the registry's command count against it staying out.
SERVER_ROOT = "gameright_server"
SERVER_OPS = ("orient", "server_info")


def root_name(group: str) -> str:
    """The MCP root tool name for a phase group."""
    return f"gameright_{group}"


def mcp_argument_key(command: Command, arg: Arg) -> str:
    """The key a command's argument carries in the MCP projection.

    Almost always the argument's own name (dashes as underscores) —
    the one exception is an argument itself named ``op`` (today only
    ``media clip``'s): ``op`` selects the command on a root call, so
    the command's own ``op`` rides as ``<command>_op`` (``clip_op``)
    and the server translates it back before validation, the ACCESS
    gate and dispatch, which all see the command's own key names.
    """
    key = arg.name.replace("-", "_")
    if key == "op":
        return f"{command.name.replace('-', '_')}_op"
    return key


def mcp_op_schema(command: Command) -> dict:
    """The schema one op serves under its root: the command's own
    schema, generated exactly as the flat list generated it, with
    any ``op``-named argument projected per ``mcp_argument_key``."""
    schema = _command_schema(command)
    renamed = [
        (arg.name.replace("-", "_"), mcp_argument_key(command, arg))
        for arg in command.args
        if mcp_argument_key(command, arg) != arg.name.replace("-", "_")
    ]
    if not renamed:
        return schema
    properties = {}
    for arg in command.args:
        key = arg.name.replace("-", "_")
        properties[mcp_argument_key(command, arg)] = schema["properties"][key]
    schema = dict(schema)
    schema["properties"] = properties
    if "required" in schema:
        schema["required"] = [
            dict(renamed).get(key, key) for key in schema["required"]
        ]
    return schema


def mcp_op_schemas(registry: Registry) -> dict[str, dict[str, dict]]:
    """{root name: {op name: input schema}} — the per-op schemas the
    server's ``orient`` op serves on demand and dispatch validates
    against, rendered from the same registry as the root list."""
    result: dict[str, dict[str, dict]] = {}
    for group, _purpose in registry.groups():
        commands = registry.commands(group)
        if not commands:
            continue
        result[root_name(group)] = {c.name: mcp_op_schema(c) for c in commands}
    return result


def _op_index_line(command: Command) -> str:
    line = f"- {command.name} — {command.help}"
    for arg in command.args:
        key = mcp_argument_key(command, arg)
        if key != arg.name.replace("-", "_"):
            line += (
                f" (its own `{arg.name}` argument is passed as `{key}`: "
                f"`op` selects the command)"
            )
    return line


def _root_tool(group: str, purpose: str, commands: list[Command]) -> dict:
    index = "\n".join(_op_index_line(c) for c in commands)
    description = (
        f"{purpose}\n\n"
        f"One root for the {group} commands: call it with `op` set to "
        f"a command name and that command's arguments beside it. "
        f"`gameright_server` op `orient` serves any op's full input "
        f"schema.\n\n"
        f"Operations:\n{index}"
    )
    return {
        "name": root_name(group),
        "description": description,
        "inputSchema": {
            "type": "object",
            "properties": {
                "op": {
                    "type": "string",
                    "enum": [c.name for c in commands],
                    "description": "the command to run",
                }
            },
            "required": ["op"],
        },
    }


def _server_tool() -> dict:
    return {
        "name": SERVER_ROOT,
        "description": (
            "The server itself: its discovery map and its identity.\n\n"
            "Operations:\n"
            "- orient — the map of this server's surface, composed from "
            "the live registry: with no arguments, every root with its "
            "purpose and op count; with `root`, that root's ops with "
            "their full help; with `root` and `operation`, that op's "
            "full help and complete input schema.\n"
            "- server_info — the server's name, version, surface shape, "
            "and its distance from origin/main."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "op": {
                    "type": "string",
                    "enum": list(SERVER_OPS),
                    "description": "the server operation to run",
                },
                "root": {
                    "type": "string",
                    "description": "orient: a root name (gameright_doc) "
                    "or its group name (doc); omit for the whole map",
                },
                "operation": {
                    "type": "string",
                    "description": "orient with root: an op (command) "
                    "name in that root",
                },
            },
            "required": ["op"],
        },
    }


def mcp_tools(registry: Registry) -> list[dict]:
    """The MCP tool list: one root per phase group, plus the server
    root — the restored roots×actions format (issue #524).

    The list used to be flat — one tool per command, 102 full
    schemas broadcast to every attaching session. The restored
    shape serves the same commands consolidated: each root's schema
    declares only `op` (the group's command names as an enum), the
    command's own arguments ride beside `op` and are validated
    server-side against the command's own schema (``mcp_op_schema``,
    served on demand by the server root's `orient` op). The CLI,
    the registry and the handlers do not move; this projection is
    the only change of shape.
    """
    tools = []
    for group, purpose in registry.groups():
        commands = registry.commands(group)
        if not commands:
            continue
        tools.append(_root_tool(group, purpose, commands))
    tools.append(_server_tool())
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
        f"Producer: {stamp_text(producer_stamp(registry))}",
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


# A period ends a sentence only when it is followed by whitespace or
# the end of the text. These tokens are not sentence ends.
_JOB_ABBREVIATIONS = frozenset({"e.g.", "i.e.", "vs.", "etc."})
_COMMAND_CELL = re.compile(
    r"^`gameright ([a-z0-9-]+) ([a-z][a-z0-9-]*)`$"
)
_GROUP_HEADING = re.compile(r"^## ([a-z0-9-]+) — ")
_CATALOG_COMMAND = re.compile(
    r"^### `gameright ([a-z0-9-]+) ([a-z][a-z0-9-]*)`$"
)


def job_line(help_text: str) -> str:
    """The one-line job: the first sentence of a command's help.

    Whitespace collapses. A ``|`` becomes ``/`` so the cell cannot
    split the table. The command's name is not added here — the
    row's command cell carries it, which is what a grep for the
    command word hits when the first sentence does not say it
    (``signal populate``'s first sentence says "population").
    """
    text = " ".join(help_text.split())
    end = len(text)
    for index, char in enumerate(text):
        if char != ".":
            continue
        if index + 1 < len(text) and not text[index + 1].isspace():
            continue
        token = text[: index + 1].split()[-1]
        if token.casefold() in _JOB_ABBREVIATIONS:
            continue
        end = index + 1
        break
    return text[:end].strip().replace("|", "/")


def jobs_md(registry: Registry) -> str:
    """The job index as markdown: one row per command, grouped."""
    lines = [
        "# Job index",
        "",
        "Generated from the command registry by "
        "`python -m gameright.core.generate`.",
        "Do not edit by hand; change the definition and regenerate.",
        "",
        "One row per command: the command, the first sentence of its "
        "help, and its group.",
        "",
        f"Producer: {stamp_text(producer_stamp(registry))}",
        "",
    ]
    for group, purpose in registry.groups():
        commands = registry.commands(group)
        if not commands:
            continue
        lines.append(f"## {group} — {purpose}")
        lines.append("")
        lines.append("| Command | Job | Group |")
        lines.append("| --- | --- | --- |")
        for command in commands:
            lines.append(
                f"| `gameright {command.id}` | {job_line(command.help)} "
                f"| {command.group} |"
            )
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def parse_job_rows(text: str) -> tuple[list[tuple[str, str]], list[str]]:
    """Data rows of a job index: ``(group, name)`` and parse problems.

    A row is a line whose command cell is ``gameright <group> <name>``.
    Header and rule lines are not rows. A row that does not parse, a
    repeated command, and a group cell that disagrees with the command
    cell are problems. A group mismatch still counts the command, so
    the caller does not also report it missing.
    """
    rows: list[tuple[str, str]] = []
    problems: list[str] = []
    seen: set[tuple[str, str]] = set()
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line.startswith("| `gameright "):
            continue
        parts = [part.strip() for part in line.strip("|").split("|")]
        if len(parts) != 3:
            problems.append(
                f"jobs index row {lineno} does not parse as "
                "command, job, group"
            )
            continue
        command, _job, group = parts
        match = _COMMAND_CELL.fullmatch(command)
        if match is None:
            problems.append(
                f"jobs index row {lineno} names no command: {command}"
            )
            continue
        cmd_group, name = match.group(1), match.group(2)
        if group != cmd_group:
            problems.append(
                f"jobs index row {lineno} names group {group} for "
                f"gameright {cmd_group} {name}"
            )
        key = (cmd_group, name)
        if key in seen:
            problems.append(
                f"jobs index repeats gameright {cmd_group} {name}"
            )
            continue
        seen.add(key)
        rows.append(key)
    return rows, problems


def jobs_disagreements(text: str, registry: Registry) -> list[str]:
    """Structural disagreement between a job index and a registry.

    A row that names no registered command, and a registered command
    with no row, are the failures. Byte-staleness of a file that still
    names every command is not a disagreement — that stays the
    regeneration note (issue #732).
    """
    rows, problems = parse_job_rows(text)
    present = set(rows)
    known = {(command.group, command.name) for command in registry.commands()}
    for group, name in sorted(present - known):
        problems.append(
            f"jobs index row names no command: gameright {group} {name}"
        )
    for command in registry.commands():
        if (command.group, command.name) not in present:
            problems.append(
                f"jobs index carries no row for gameright {command.id}"
            )
    return problems


def _unique_text(chunks: list[str]) -> str:
    """Lines of the chunks, in order, each distinct line once."""
    seen: set[str] = set()
    kept: list[str] = []
    for chunk in chunks:
        for line in chunk.splitlines():
            if line in seen:
                continue
            seen.add(line)
            kept.append(line)
    return "\n".join(kept)


def _about_text(registry: Registry, group: str) -> str:
    """The text ``gameright <group> about`` prints for this registry.

    The line shape is the handler's (``definitions.about``). The
    status group's worked example is included, because that about
    prints it.
    """
    purpose = dict(registry.groups())[group]
    lines = [f"{group} — {purpose}"]
    for command in registry.commands(group):
        lines.append(f"  gameright {command.id:<18} {command.help}")
    if group == "status":
        from .statuspacket import about_lines

        lines.extend(about_lines())
    return "\n".join(lines)


def index_reading(jobs: str, query: str, owner: str) -> tuple[str, bool]:
    """What a seat reads to grep the job index for ``query``.

    Hit rows are the reading. The owner is found when one of them
    contains ``owner``. When none does, and a group heading contains
    the query, the seat reads that group's rows — the group's menu,
    the index's counterpart of ``gameright <group> about``.
    """
    query_cf = query.casefold()
    groups: list[tuple[str, list[str]]] = []
    heading: str | None = None
    rows: list[str] = []
    for line in jobs.splitlines():
        if _GROUP_HEADING.match(line):
            if heading is not None:
                groups.append((heading, rows))
            heading = line
            rows = []
            continue
        if heading is not None and line.startswith("| `gameright "):
            rows.append(line)
    if heading is not None:
        groups.append((heading, rows))
    read: list[str] = []
    heading_hits: list[tuple[str, list[str]]] = []
    for group_heading, group_rows in groups:
        if query_cf in group_heading.casefold():
            heading_hits.append((group_heading, group_rows))
        for row in group_rows:
            if query_cf in row.casefold():
                read.append(row)
    if not any(owner in line for line in read):
        for group_heading, group_rows in heading_hits:
            read.append(group_heading)
            read.extend(group_rows)
    text = _unique_text(read)
    return text, owner in text


def catalog_reading(
    catalog: str, registry: Registry, query: str, owner: str
) -> tuple[str, bool]:
    """What a seat reads to grep the catalog, then group about.

    Hit lines are the reading. A hit in a command's body also reads
    that command's heading, which is how the seat learns the command
    the paragraph belongs to. The owner is found when the text read
    contains ``owner``. When it does not, and a group heading contains
    the query, the seat reads ``gameright <group> about`` for each
    such group.
    """
    query_cf = query.casefold()
    lines = catalog.splitlines()
    heading_of: list[str | None] = [None] * len(lines)
    group_of: list[str | None] = [None] * len(lines)
    group: str | None = None
    heading: str | None = None
    for index, line in enumerate(lines):
        group_match = _GROUP_HEADING.match(line)
        if group_match:
            group = group_match.group(1)
            heading = None
            group_of[index] = group
            continue
        if _CATALOG_COMMAND.match(line):
            heading = line
            group_of[index] = group
            heading_of[index] = heading
            continue
        group_of[index] = group
        heading_of[index] = heading
    read: list[str] = []
    groups_hit: list[str] = []
    for index, line in enumerate(lines):
        if query_cf not in line.casefold():
            continue
        if _GROUP_HEADING.match(line):
            if group_of[index] is not None:
                groups_hit.append(group_of[index])
            read.append(line)
            continue
        read.append(line)
        owner_heading = heading_of[index]
        if owner_heading is not None and owner_heading != line:
            read.append(owner_heading)
    if not any(owner in line for line in read):
        seen: set[str] = set()
        for group_name in groups_hit:
            if group_name in seen:
                continue
            seen.add(group_name)
            read.append(_about_text(registry, group_name))
    text = _unique_text(read)
    return text, owner in text


# The fixed set the #1811 comparison measures. Each query is the
# substring a seat greps; the owner is the command that job belongs
# to. "check whether this PR is green" owns ``watch register``: the
# watch group's charter is the settled green-or-red event, and
# register is the command that starts that watch.
RETRIEVAL_JOBS: tuple[tuple[str, str, str, str], ...] = (
    ("populate the corpus", "populate", "signal", "populate"),
    ("check whether this PR is green", "green", "watch", "register"),
    ("what changed", "changed", "look", "changed"),
    ("print a route card", "routes.yaml", "look", "route"),
    ("capture a postcard", "postcard", "shot", "capture"),
    ("claim an issue", "claim", "status", "claim"),
)


def retrieval_verdict(rows: list[dict]) -> str:
    """``index`` when the index is strictly better, else ``grep``.

    Better means: it finds every owner the catalog method finds, and
    it either finds more or reads strictly fewer bytes. Otherwise
    grep performs as well, and routing stays.
    """
    index_found = sum(1 for row in rows if row["index_found"])
    catalog_found = sum(1 for row in rows if row["catalog_found"])
    if index_found < catalog_found:
        return "grep"
    index_bytes = sum(row["index_bytes"] for row in rows)
    catalog_bytes = sum(row["catalog_bytes"] for row in rows)
    if index_found > catalog_found or index_bytes < catalog_bytes:
        return "index"
    return "grep"


def compare_retrieval(
    catalog: str,
    jobs: str,
    registry: Registry,
    jobs_spec: tuple[tuple[str, str, str, str], ...] | None = None,
) -> dict:
    """Measure the two retrieval methods over a fixed job set.

    Method (a) is :func:`catalog_reading` (grep of the catalog, plus
    group about when the grep has not named the owner). Method (b) is
    :func:`index_reading`. Cost is the UTF-8 size of the lines read.
    ``index_bytes`` and ``index_lines`` describe the index file itself.
    """
    spec = RETRIEVAL_JOBS if jobs_spec is None else jobs_spec
    measured = []
    for label, query, group, name in spec:
        owner = f"gameright {group} {name}"
        index_text, index_found = index_reading(jobs, query, owner)
        catalog_text, catalog_found = catalog_reading(
            catalog, registry, query, owner
        )
        measured.append({
            "label": label,
            "query": query,
            "owner": owner,
            "index_found": index_found,
            "index_bytes": len(index_text.encode("utf-8")),
            "catalog_found": catalog_found,
            "catalog_bytes": len(catalog_text.encode("utf-8")),
        })
    return {
        "jobs": measured,
        "index_bytes": len(jobs.encode("utf-8")),
        "index_lines": len(jobs.splitlines()) if jobs else 0,
        "verdict": retrieval_verdict(measured),
    }


def mcp_document(registry: Registry) -> dict:
    """The ``mcp_tools.json`` document: the producer stamp, then the tools.

    The file used to be a bare JSON array of tools. The stamp has to
    live *in* the artefact (R4), and a JSON array has no room for
    anything but its elements — so the document is an object with a
    ``producer`` stamp and the ``tools`` array the generator
    renders. Nothing in the repo parsed the file as a bare array
    (the MCP server renders its tool list from ``mcp_tools()``
    directly); the file is the published record of that list.
    """
    return {"producer": producer_stamp(registry), "tools": mcp_tools(registry)}


def render_all(registry: Registry) -> dict[str, str]:
    """Every generated file, as {filename: content}."""
    return {
        MCP_FILE: json.dumps(mcp_document(registry), indent=2) + "\n",
        CATALOG_FILE: catalog_md(registry),
        JOBS_FILE: jobs_md(registry),
    }


def stale_files(root: Path, registry: Registry) -> list[str]:
    """Generated files whose committed content differs from the registry."""
    stale = []
    for name, content in render_all(registry).items():
        path = root / "generated" / name
        if not path.is_file() or path.read_text(encoding="utf-8") != content:
            stale.append(name)
    return stale


def _stamp_report(root: Path, registry: Registry) -> list[tuple[str, str]]:
    """(filename, plain-words problem) for every generated file whose
    producer stamp or content disagrees with the current registry.

    This is the R4 check: the stamp is verified *from the artefact*,
    so a surface regenerated by a stale or partial install is caught
    by what the file itself says produced it — and the message names
    both fingerprints, so the stale regen reads as what it is.
    """
    current = producer_stamp(registry)
    rendered = render_all(registry)
    problems: list[tuple[str, str]] = []
    for name, content in rendered.items():
        path = root / "generated" / name
        if not path.is_file():
            problems.append((
                name,
                f"missing: generated/{name} — the file is absent, so it "
                "carries no producer stamp; regenerate it",
            ))
            continue
        text = path.read_text(encoding="utf-8")
        stamp = file_stamp(name, text)
        if stamp is None:
            problems.append((
                name,
                f"unstamped: generated/{name} carries no producer stamp — "
                "it predates producer stamps, or was written by something "
                "other than this generator; regenerate it so its producer "
                "is on record",
            ))
            continue
        if stamp["registry_sha256"] != current["registry_sha256"]:
            problems.append((
                name,
                f"stale: generated/{name} was generated from a different "
                f"registry — its stamp names {stamp_text(stamp)}, but the "
                f"current registry is {stamp_text(current)}; a stale or "
                "partial install produced it — regenerate from a full "
                "install",
            ))
            continue
        if stamp["gameright"] != current["gameright"]:
            problems.append((
                name,
                f"stale: generated/{name} was generated by gameright "
                f"{stamp['gameright']}, but this generator is gameright "
                f"{current['gameright']} — the same registry under a "
                "different producer version; regenerate it",
            ))
            continue
        if text != content:
            problems.append((
                name,
                f"stale: generated/{name} — its producer stamp matches "
                "the current registry, but its content differs from a "
                "fresh generation (the generator changed, or the file "
                "was edited by hand); regenerate it",
            ))
    return problems


def write_all(root: Path, registry: Registry) -> list[str]:
    target = root / "generated"
    target.mkdir(parents=True, exist_ok=True)
    written = []
    for name, content in render_all(registry).items():
        # The write form is stated (issue #946): the
        # generated surfaces carry \n line endings on every
        # platform, so the write names newline="\n" rather
        # than leaving the endings to the platform's text
        # mode (which would write \r\n on Windows).
        (target / name).write_text(content, encoding="utf-8", newline="\n")
        written.append(name)
    return written


# ---------------------------------------------------------------------------
# regeneration from the tree's own code (the landing machinery, #732)
# ---------------------------------------------------------------------------

#: The file whose presence in a tree says the tree is the
#: registry's own source tree. Only that tree's generated/
#: surfaces are this generator's to regenerate at landing: an
#: adopter tree carries the surfaces' consumers, never their
#: source, and no landing machinery renders there.
SOURCE_MODULE_REL = "packages/gameright-core/src/gameright/core/generate.py"


def tree_source_paths(root: Path) -> list[Path]:
    """The checkout's package source dirs, in the order the
    repo's own CI puts them on PYTHONPATH: the root ``src``
    when a tree carries one, then each ``packages/*/src``."""
    paths = []
    if (root / "src").is_dir():
        paths.append(root / "src")
    packages = root / "packages"
    if packages.is_dir():
        paths += sorted(p for p in packages.glob("*/src") if p.is_dir())
    return paths


def run_tree_generate(root: Path) -> tuple[bool, list[str]]:
    """Regenerate the surfaces from the tree's OWN code, then
    verify them with the tree's own ``--check``.

    The landing machinery's regeneration (issue #732): the
    surfaces derive from the running code's registry, so the
    installed gameright that drives a landing — the auto-render
    workflow's latest-published install, the watcher's pinned
    machinery — must not render them: it would render its own
    registry and stamp its own fingerprint, the stale-producer
    failure the producer stamp exists to catch. This runs the
    tree's generator as a subprocess with the tree's source
    dirs on PYTHONPATH — the invocation the repo's CI uses —
    so the registry rendered is the tree's; the installed
    distributions supply only their entry-point metadata and
    third-party deps.

    The verification is the property the landing checks:
    ``--check`` passing on the regenerated tree says the
    regeneration is clean (the committed surfaces equal a
    fresh render) and idempotent (rendering again changes
    nothing — the generator is deterministic, a suite-pinned
    property).

    Returns (True, the runs' output lines) on success;
    (False, plain-words problem lines) when the tree does not
    carry the registry's source — nothing is written then —
    or when either run fails.
    """
    if not (root / SOURCE_MODULE_REL).is_file():
        return False, [
            f"{root} does not carry the registry's source "
            f"({SOURCE_MODULE_REL}), so its generated surfaces "
            "cannot be regenerated from its own code. Nothing "
            "was written."
        ]
    env = dict(os.environ)
    paths = [str(p) for p in tree_source_paths(root)]
    if env.get("PYTHONPATH"):
        paths.append(env["PYTHONPATH"])
    env["PYTHONPATH"] = os.pathsep.join(paths)
    lines: list[str] = []
    for extra in ([], ["--check"]):
        proc = subprocess.run(
            [
                sys.executable, "-m", "gameright.core.generate",
                "--root", str(root), *extra,
            ],
            capture_output=True, text=True, env=env, cwd=root,
        )
        lines += [
            line
            for line in (proc.stdout + proc.stderr).splitlines()
            if line.strip()
        ]
        if proc.returncode != 0:
            return False, lines
    return True, lines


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
        description=(
            "Regenerate the MCP tool list, the catalog, and the job "
            "index from the registry."
        ),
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
            report = _stamp_report(root, registry)
            if report:
                for _name, line in report:
                    out.line(line)
                return "FAIL", {"stale": ",".join(name for name, _ in report)}
            out.line(
                "generated surfaces are current — producer: "
                f"{stamp_text(producer_stamp(registry))}"
            )
            return "PASS", {"files": len(render_all(registry))}
        written = write_all(root, registry)
        for name in written:
            out.line(f"wrote generated/{name}")
        return "INFO", {"files": len(written)}

    return contract.run(body)


if __name__ == "__main__":
    sys.exit(main())
