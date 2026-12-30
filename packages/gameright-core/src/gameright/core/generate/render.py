from __future__ import annotations
import json
import re
from pathlib import Path
from ..registry import Arg, Command, Registry, load_registry
from .stamps import CATALOG_FILE, JOBS_FILE, MCP_FILE, file_stamp, producer_stamp, stamp_text
from .schema import mcp_tools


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


def catalog_md(registry: Registry, stamp: dict | None = None) -> str:
    """The command catalog as markdown.

    The producer stamp is the caller's to thread in (render_all
    derives it once for the whole render); where none is threaded,
    the surface derives its own, as it always has.
    """
    if stamp is None:
        stamp = producer_stamp(registry)
    lines = [
        "# Command catalog",
        "",
        "Generated from the command registry by `python -m gameright.core.generate`.",
        "Do not edit by hand; change the definition and regenerate.",
        "",
        f"Producer: {stamp_text(stamp)}",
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


def jobs_md(registry: Registry, stamp: dict | None = None) -> str:
    """The job index as markdown: one row per command, grouped.

    The producer stamp is threaded as in catalog_md.
    """
    if stamp is None:
        stamp = producer_stamp(registry)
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
        f"Producer: {stamp_text(stamp)}",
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

    The line shape is the handler's (``definitions.about``): the
    default index form — the header, each command's one-line
    purpose (the job line), and the closing pointer to the whole
    form. The status group's worked example stands in the whole
    form only, so it is not part of this text.
    """
    purpose = dict(registry.groups())[group]
    lines = [f"{group} — {purpose}"]
    for command in registry.commands(group):
        lines.append(
            f"  gameright {command.id:<18} {job_line(command.help)}"
        )
    if group == "status":
        lines.append(
            "  every command's full text, and the design/status.yaml "
            "worked example: gameright status about --all"
        )
    else:
        lines.append(
            f"  every command's full text: gameright {group} about --all"
        )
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


def mcp_document(registry: Registry, stamp: dict | None = None) -> dict:
    """The ``mcp_tools.json`` document: the producer stamp, then the tools.

    The file used to be a bare JSON array of tools. The stamp has to
    live *in* the artefact (R4), and a JSON array has no room for
    anything but its elements — so the document is an object with a
    ``producer`` stamp and the ``tools`` array the generator
    renders. Nothing in the repo parsed the file as a bare array
    (the MCP server renders its tool list from ``mcp_tools()``
    directly); the file is the published record of that list.
    """
    if stamp is None:
        stamp = producer_stamp(registry)
    return {"producer": stamp, "tools": mcp_tools(registry)}


def render_all(registry: Registry, stamp: dict | None = None) -> dict[str, str]:
    """Every generated file, as {filename: content}.

    The producer stamp is derived once for the whole render and
    threaded to the three surfaces — the stamp is a pure function
    of the registry and nothing in a render mutates the registry,
    so the surfaces' own derivations were the same value derived
    three times. A caller that already holds the stamp (the stamp
    report) threads its own in; where none is threaded, the render
    derives it.
    """
    if stamp is None:
        stamp = producer_stamp(registry)
    return {
        MCP_FILE: json.dumps(mcp_document(registry, stamp), indent=2) + "\n",
        CATALOG_FILE: catalog_md(registry, stamp),
        JOBS_FILE: jobs_md(registry, stamp),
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
    rendered = render_all(registry, stamp=current)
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
