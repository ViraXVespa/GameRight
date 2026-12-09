"""``gameright prove`` static checks, generic half: the engine-free checks.

Extracted from the root distribution's prove module (GameRight
reorganization, step 4) — the checks that ask their question of any
tree, with no Godot runtime:

    contracts   the CLI contract (demo: tool-cli) — every registered
                command's handler resolves, the CLI parser carries
                every command, MCP tool names are unique, help exists
    catalogs    catalog vs definitions (demo: tool-docs) — a tree's
                generated surfaces match the registry, and ``gameright ...``
                command references in its docs name real commands
    load-graph  design/routes.yaml vs the design docs it routes
                (demo: load-graph, its generic core)
    docs-size   the doc size sweep (demo: docs-size)
    file-cap    per-file-type size cap and duplicate basenames over
                the tree's code roots, the types declared as a
                ``file_types`` section in design/routes.yaml (or the
                python + gdscript defaults) — the generic answer to
                the Godot toolset's script-cap (issue #101)
    selftests   run a target repo's own selftests (demo: selftests)
    prove       diff-driven: pick the checks a change set needs, run
                them, one verdict (demo: prove)

The prove group's Godot half lives in the Godot toolset
(``gameright.godot``, step 5): ``script-cap`` and the godot-qa
bridges (``dupes`` / ``unused``) in ``gameright.godot.prove``, and
the Godot-runtime gates (gd-load, import, smoke, warnscan, build)
in ``gameright.godot.gates``. The umbrella below still *selects*
script-cap (and gd-load, under ``--gates``) for .gd changes, but
both checks live on the Godot side, so it reaches them through a
lazy, optional import of ``gameright.godot`` — with the Godot
toolset absent they degrade to a plain-words INFO result, the same
shape as the godot-qa bridges' missing-package result. This package
stands on gameright-core alone; the Godot checks must not become a
hard dependency of it.

Rebuilt, not copied: the demo's modules lean on its boot/agent_log stack,
and several of its checks are married to that repo's own routing
machinery (citation budgets, parked jobs, boot chains). What carries
over is each check's *question*, asked generically of any tree passed
with ``--root``: a target that legitimately lacks the thing being
checked degrades to a plain-words INFO result with exit 0; real
violations are FAIL with exit 1. The builders are pure (tree in, lines
out) so they are testable without the CLI; the handlers at the bottom
are thin registry adapters.
"""
from __future__ import annotations

import importlib
import re
import subprocess
import sys
import time
from pathlib import Path

from gameright.core import generate as _generate
from gameright.core.registry import Registry, load_registry

from gameright.core.found import (
    FILE_CAP_BYTES,
    Found,
    _git,
    _missing_root,
    _rel,
    _root,
    _walk,
    code_roots,
    default_file_types,
    file_types,
    read_routes,
    routes_jobs,
)

# The demo's docs-size default: docs at or over 8 KB are listed OVER.
DOCS_SIZE_BYTES = 8_000

# Doc folders whose size is not the sweep's business (demo: SIZE_SKIP).
DOC_SKIP_PREFIXES = ("design/changelog/", "design/refs/", "design/tasks/")


def _emit(ctx, found: Found) -> tuple[str, dict]:
    ctx.out.extend(found.lines)
    return found.status, found.fields


# --------------------------------------------------------------------------
# docs-size — the doc size sweep
# --------------------------------------------------------------------------


def _doc_files(root: Path) -> list[Path]:
    out: list[Path] = list(root.glob("*.md"))
    for base in ("design", "docs", ".grok/skills"):
        folder = root / base
        if folder.is_dir():
            out += list(folder.rglob("*.md"))
    result = []
    for path in out:
        if path.is_file() and not _rel(root, path).startswith(DOC_SKIP_PREFIXES):
            result.append(path)
    return sorted(set(result))


def docs_size(root: Path, *, limit: int = DOCS_SIZE_BYTES, list_all: bool = False) -> Found:
    """List docs at or over the size limit, largest first (a sweep)."""
    if limit < 0:
        return Found(
            lines=[
                f"--limit must be 0 or more, got {limit}: a negative "
                "limit names no byte size — every doc is at or over "
                "it, so the sweep would report the whole tree as "
                "over. Nothing was swept."
            ],
            status="FAIL",
            fields={"error": "negative-limit", "limit": limit},
        )
    if not root.is_dir():
        return _missing_root(root, "docs to size")
    files = _doc_files(root)
    if not files:
        return Found(
            lines=[
                f"No Markdown docs under {root} (root, design/, docs/, .grok/skills/).",
                "Docs-size sweeps a documented tree; this one has no docs to size.",
            ],
            fields={"files": 0, "over": 0},
        )
    rows = sorted(
        ((path.stat().st_size, _rel(root, path)) for path in files),
        key=lambda row: (-row[0], row[1]),
    )
    over_rows = [row for row in rows if row[0] >= limit]
    lines = [f"docs-size: {len(files)} docs, {len(over_rows)} at or over {limit} bytes"]
    for size, rel in rows if list_all else over_rows:
        lines.append(f"{'OVER ' if size >= limit else ''}{rel} bytes={size}")
    if not over_rows and not list_all:
        lines.append("no docs at or over the limit")
    return Found(
        lines=lines,
        status="INFO",
        fields={"files": len(files), "over": len(over_rows), "limit": limit},
    )


# --------------------------------------------------------------------------
# file-cap — per-type size cap and duplicate basenames (issue #101)
# --------------------------------------------------------------------------


def _typed_files(root: Path, roots: list[str], exts: tuple[str, ...]) -> list[Path]:
    """Files of one type under the tree's code roots, sorted."""
    out: list[Path] = []
    for rel_root in roots:
        base = root / rel_root
        if not base.is_dir():
            continue
        for dirpath, filenames in _walk(base):
            for name in filenames:
                if name.lower().endswith(exts):
                    out.append(dirpath / name)
    return sorted(out)


def file_cap(
    root: Path,
    *,
    type_name: str | None = None,
    limit: int | None = None,
) -> Found:
    """Size cap and duplicate basenames, per configured file type.

    The generic surface the Godot script-cap never tried to be
    (issue #101): the tree declares its file types — name,
    extensions, an independent byte limit per type — as a
    ``file_types`` section in design/routes.yaml, and this check
    caps every file of each type under the tree's code roots and
    fails on duplicate basenames within a type. Undeclared, the
    types are the defaults (python + gdscript at 10,000 bytes).
    The Godot stray-file rule does not carry over: the universe
    is the code roots, full stop — where a project's code lives
    is its own layout, not a Godot assumption.

    The dupe rule counts in the type's declared scope (issue
    #165): ``roots`` across the whole code-root set, ``package``
    within one directory only, ``off`` not at all, with
    ``dupe_allow`` naming basenames the rule allows anyway.
    Undeclared, the scope follows the type's extensions —
    gdscript ``roots`` (class_name registration is project-wide),
    python ``package`` (modules resolve by dotted path, so a
    basename in another package is a different module, and an
    ``__init__.py`` — one per directory by construction — is
    never a dupe). A Godot tree's verdicts are unchanged unless
    its declaration opts into another scope.

    ``limit`` overrides the cap of the single type named by
    ``type_name``; without a type it has no honest meaning (each
    type carries its own limit), so it is refused in plain words.
    A run whose selected types hold no files at all examined
    nothing, and says so as an INFO — never a vacuous PASS
    (issue #64's rule)."""
    if limit is not None and limit < 0:
        return Found(
            lines=[
                f"--limit must be 0 or more, got {limit}: a negative "
                "cap puts every file over it. Nothing was checked."
            ],
            status="FAIL",
            fields={"error": "negative-limit", "limit": limit},
        )
    if limit is not None and not type_name:
        return Found(
            lines=[
                "--limit overrides one type's cap, but no --type "
                "names which: each configured type carries its own "
                "limit, so a bare override has nothing honest to "
                "apply to. Name the type, e.g. "
                "--type python --limit 12000. Nothing was checked."
            ],
            status="FAIL",
            fields={"error": "limit-without-type", "limit": limit},
        )
    if not root.is_dir():
        return _missing_root(root, "files to cap-check")
    types, problem = file_types(root)
    if problem:
        return Found(
            lines=[
                "design/routes.yaml declares the file types file-cap "
                f"checks, but they could not be read: {problem}",
                "Fix the declaration (a top-level file_types mapping "
                "of type name to extensions, limit and dupe scope) "
                "or remove it to use the default types (python .py, "
                f"gdscript .gd; {FILE_CAP_BYTES} bytes each). "
                "Nothing was checked.",
            ],
            status="FAIL",
            fields={"error": "file-types-unreadable", "checked": 0},
        )
    roots, problem = code_roots(root)
    if problem:
        return Found(
            lines=[
                "design/routes.yaml declares the code roots file-cap "
                f"checks under, but they could not be read: {problem}",
                "Fix the declaration (a top-level code_roots list of "
                "tree-relative directories) or remove it to use the "
                "default roots (scripts/, tools/data/). Nothing was checked.",
            ],
            status="FAIL",
            fields={"error": "code-roots-unreadable", "checked": 0},
        )
    if type_name:
        selected = [entry for entry in types if entry.name == type_name]
        if not selected:
            known = ", ".join(entry.name for entry in types)
            return Found(
                lines=[
                    f"--type {type_name} names no configured file "
                    f"type: this tree configures {known}. Nothing "
                    "was checked."
                ],
                status="FAIL",
                fields={"error": "unknown-type", "type": type_name},
            )
        types = selected
    if limit is not None:
        types = [entry._replace(limit=limit) for entry in types]

    lines: list[str] = []
    over_rows: list[tuple[int, str, str, int]] = []
    dupe_rows: list[tuple[str, str, list[str]]] = []
    checked = 0
    for entry in types:
        files = _typed_files(root, roots, entry.extensions)
        checked += len(files)
        lines.append(
            f"{entry.name} ({', '.join(entry.extensions)}): "
            f"{len(files)} file(s), cap {entry.limit} bytes, "
            f"dupes {entry.dupes}"
        )
        by_key: dict[tuple[str, str], list[str]] = {}
        for path in files:
            size = path.stat().st_size
            if size >= entry.limit:
                over_rows.append((size, _rel(root, path), entry.name, entry.limit))
            if entry.dupes == "off":
                continue
            base = path.name.lower()
            if base in entry.dupe_allow:
                continue
            # "roots" keys on the basename alone; "package" keys
            # on the directory too, so a basename only counts
            # against files beside it.
            key = (str(path.parent), base) if entry.dupes == "package" else ("", base)
            by_key.setdefault(key, []).append(_rel(root, path))
        for (_where, base), paths in sorted(by_key.items()):
            if len(paths) > 1:
                dupe_rows.append((base, entry.name, paths))
    if not checked:
        wanted = ", ".join(
            f"{entry.name} ({', '.join(entry.extensions)})" for entry in types
        )
        return Found(
            lines=[
                f"No files of the configured types ({wanted}) under "
                f"the code roots ({', '.join(roots)}) in {root}.",
                "File-cap examined nothing, so this is not a PASS: "
                "point the tree's code_roots at its code, or declare "
                "its file types in design/routes.yaml.",
            ],
            fields={"checked": 0, "roots": ",".join(roots)},
        )
    over_rows.sort(key=lambda row: (-row[0], row[1]))
    lines += [
        f"OVER\t{size}\t{rel} ({name}, cap {cap} bytes)"
        for size, rel, name, cap in over_rows
    ]
    lines += [
        f"DUPE\t{base}\t" + " | ".join(paths) + f" ({name})"
        for base, name, paths in dupe_rows
    ]
    header = (
        f"file-cap: {checked} file(s) of {len(types)} type(s) "
        f"under {', '.join(roots)}"
    )
    if not (over_rows or dupe_rows):
        lines.append("no oversize files, no duplicate basenames")
    problems = len(over_rows) + len(dupe_rows)
    return Found(
        lines=[header] + lines,
        status="FAIL" if problems else "PASS",
        fields={
            "checked": checked,
            "types": len(types),
            "over": len(over_rows),
            "dupes": len(dupe_rows),
            "roots": ",".join(roots),
        },
    )


# --------------------------------------------------------------------------
# load-graph — routes.yaml vs the design docs it routes
# --------------------------------------------------------------------------

# The doc paths a routes file can name: the design docs it routes,
# a tree's docs/ folder, and — since the two-folder split (issue
# #95) — protocol/ docs. Routes name protocol docs in their boot,
# requires, gates and indexes sections (the starter's skeleton in
# issue #139 does exactly that), and a named file is existence-
# checked whatever folder it lives in. Protocol docs are NOT
# required to be routed: the protocol index is their front door
# (docs/doc.md), so the "doc not routed" failure below stays a
# design-only rule.
_ROUTE_REF_RE = re.compile(r"(?:design|docs|protocol)/[\w./-]+\.md")


# --------------------------------------------------------------------------
# load-graph — the status vocabularies (issue #178)
# --------------------------------------------------------------------------
#
# docs/doc.md (issue #155) closes two vocabularies per tree, each
# declared in a folder index's status key and nowhere else: a
# design doc's *kind*, carried in its Status: header, and the
# *lifecycle* words, carried in the indexes' Status columns and
# repeated in a protocol doc's Status line. The axes stay
# separate: a header is judged against the kinds, a Status column
# or protocol Status line against the lifecycle, never the other
# axis's words. The starter's templates (issue #139) write the
# declarations in one shape — a "## Status key" section whose
# Kinds / Lifecycle paragraphs list the words as backticked spans
# with parenthesised glosses — and this section reads exactly
# that shape. A tree whose indexes declare no vocabulary for an
# axis is not judged on that axis: the check says so in a note
# line rather than inventing a default (the demo's eleven
# drifted Status strings, audit issue #141, are what an
# undeclared, unchecked vocabulary becomes).

_STATUS_KEY_HEADING_RE = re.compile(r"^#{1,6}\s+Status key\b")
_HEADING_RE = re.compile(r"^#{1,6}\s")
_BACKTICK_RE = re.compile(r"`([^`]+)`")
_PARENS_RE = re.compile(r"\([^()]*\)")


def _status_key_paragraphs(text: str) -> list[str]:
    """The paragraphs of an index's ## Status key section, wrapped
    lines joined; [] when the index carries no status key."""
    lines = text.splitlines()
    start = None
    for i, line in enumerate(lines):
        if _STATUS_KEY_HEADING_RE.match(line.strip()):
            start = i + 1
            break
    if start is None:
        return []
    paragraphs: list[str] = []
    current: list[str] = []
    for line in lines[start:]:
        if _HEADING_RE.match(line.strip()):
            break
        if line.strip():
            current.append(line.strip())
        elif current:
            paragraphs.append(" ".join(current))
            current = []
    if current:
        paragraphs.append(" ".join(current))
    return paragraphs


def _declared_words(paragraph: str) -> list[str]:
    """The backticked words a status-key paragraph declares, its
    parenthesised glosses removed first (a gloss may itself quote
    a word — the `Status:` in the Kinds lead-in is not a kind).
    The words are the list the paragraph declares: spans joined
    by list punctuation alone. The first span whose lead-in is
    prose ends the list — the protocol key's closing sentence
    names `design/README.md` as the other declaring index, and
    that cross-reference is not a fourth lifecycle word."""
    text = _PARENS_RE.sub(" ", paragraph)
    words: list[str] = []
    end = 0
    for match in _BACKTICK_RE.finditer(text):
        if words:
            separator = text[end:match.start()].strip(" ,;:")
            separator = re.sub(r"^(and|or)\b", "", separator).strip(" ,;:")
            if separator:
                break
        word = match.group(1).strip()
        if word and word not in words:
            words.append(word)
        end = match.end()
    return words


def _index_vocabulary(index_path: Path) -> tuple[list[str], list[str]]:
    """(kinds, lifecycle) declared by one folder index's status
    key; either list is empty when the index declares nothing for
    that axis. The protocol key names its lifecycle in the
    paragraph about the docs' Status lines rather than under a
    Lifecycle lead word, so that paragraph is its declaration."""
    if not index_path.is_file():
        return [], []
    text = index_path.read_text(encoding="utf-8-sig", errors="replace")
    kinds: list[str] = []
    lifecycle: list[str] = []
    for paragraph in _status_key_paragraphs(text):
        lead = paragraph.lstrip("*_ ").casefold()
        if lead.startswith("kinds"):
            kinds = _declared_words(paragraph) or kinds
        elif lead.startswith("lifecycle") or (
            "status line" in lead and "lifecycle" in lead
        ):
            lifecycle = _declared_words(paragraph) or lifecycle
    return kinds, lifecycle


def _status_header(text: str) -> str | None:
    """A doc's Status: header value, read the way the starter
    reads it: the first Status: line in the head of the doc,
    before the first section heading. The value is the word(s)
    before the " — " the protocol shape hangs its decided-by
    tail on, with any emphasis wrapping removed; None when the
    doc carries no Status line."""
    for line in text.splitlines()[:15]:
        if line.startswith("Status:"):
            value = line.split(":", 1)[1].split(" — ")[0]
            return value.strip().strip("*_`").strip()
        if line.startswith("## "):
            break
    return None


def _index_status_rows(text: str) -> list[tuple[str, str]]:
    """(doc, status) pairs from an index's tables that carry a
    Status column: every body row's Status cell, verbatim."""
    rows: list[tuple[str, str]] = []
    status_col: int | None = None
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            status_col = None
            continue
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if cells and all(cell and set(cell) <= set("-: ") for cell in cells):
            continue  # the |---|---| separator row
        header = [i for i, cell in enumerate(cells) if cell.casefold() == "status"]
        if header:
            status_col = header[0]
            continue
        if status_col is not None and len(cells) > status_col:
            rows.append((cells[0], cells[status_col].strip("` ")))
    return rows


def _status_vocabulary_problems(
    root: Path, docs: list[str], referenced: set[str]
) -> tuple[list[str], list[str]]:
    """(problems, notes): the routed docs' Status headers and the
    indexes' Status columns against the vocabularies the indexes
    declare (issue #178). An axis with surfaces but no declaration
    earns a note, not a judgement. The protocol index itself is
    not Status-line-checked: it is the declaring document, and
    its own standing is its table."""
    problems: list[str] = []
    notes: list[str] = []
    kinds, design_lifecycle = _index_vocabulary(root / "design" / "README.md")
    _, protocol_lifecycle = _index_vocabulary(root / "protocol" / "README.md")

    def read(rel: str) -> str:
        return (root / rel).read_text(encoding="utf-8-sig", errors="replace")

    if kinds:
        for rel in docs:
            value = _status_header(read(rel))
            if value is None:
                problems.append(
                    f"{rel}: no Status header — design/README.md declares "
                    f"the kind vocabulary ({', '.join(kinds)}), and a "
                    "routed design doc names its kind in its Status header"
                )
            elif value not in kinds:
                problems.append(
                    f"{rel}: Status header names kind '{value}', which "
                    "design/README.md does not declare (declared kinds: "
                    f"{', '.join(kinds)})"
                )
    elif docs:
        notes.append(
            "load-graph: design/README.md declares no kind vocabulary "
            "in a status key — the design docs' Status headers are "
            "not judged"
        )

    for index_rel, lifecycle in (
        ("design/README.md", design_lifecycle),
        ("protocol/README.md", protocol_lifecycle),
    ):
        if not (root / index_rel).is_file():
            continue
        rows = _index_status_rows(read(index_rel))
        if lifecycle:
            for doc, value in rows:
                if not value:
                    problems.append(
                        f"{index_rel}: the row for {doc} names no lifecycle "
                        "status (declared lifecycle: "
                        f"{', '.join(lifecycle)})"
                    )
                elif value not in lifecycle:
                    problems.append(
                        f"{index_rel}: the row for {doc} carries lifecycle "
                        f"status '{value}', which the index's status key "
                        "does not declare (declared lifecycle: "
                        f"{', '.join(lifecycle)})"
                    )
        elif rows:
            notes.append(
                f"load-graph: {index_rel} declares no lifecycle vocabulary "
                "in a status key — its Status column is not judged"
            )

    routed_protocol = sorted(
        rel
        for rel in referenced
        if rel.startswith("protocol/")
        and rel != "protocol/README.md"
        and (root / rel).is_file()
    )
    if protocol_lifecycle:
        for rel in routed_protocol:
            value = _status_header(read(rel))
            if value is None:
                problems.append(
                    f"{rel}: no Status line — protocol/README.md declares "
                    f"the lifecycle vocabulary "
                    f"({', '.join(protocol_lifecycle)}), and a routed "
                    "protocol doc repeats its lifecycle in its Status line"
                )
            elif value not in protocol_lifecycle:
                problems.append(
                    f"{rel}: Status line names lifecycle '{value}', which "
                    "protocol/README.md does not declare (declared "
                    f"lifecycle: {', '.join(protocol_lifecycle)})"
                )
    elif routed_protocol:
        notes.append(
            "load-graph: protocol/README.md declares no lifecycle "
            "vocabulary in a status key — the routed protocol docs' "
            "Status lines are not judged"
        )
    return problems, notes


def load_graph(root: Path) -> Found:
    """Routes vs docs: routed docs exist; design docs are routed;
    and where the folder indexes declare the status vocabularies,
    the routed docs' Status headers and the indexes' Status
    columns use only the declared words (issue #178)."""
    if not root.is_dir():
        return _missing_root(root, "routes")
    routes_path = root / "design" / "routes.yaml"
    if not routes_path.exists():
        return Found(
            lines=[
                f"No routes file at design/routes.yaml under {root}.",
                "Load-graph checks a tree whose design docs are routed from "
                "design/routes.yaml (the game repos carry one; this tools "
                "repo does not).",
            ],
            fields={"found": 0},
        )
    docs: list[str] = []
    design_dir = root / "design"
    if design_dir.is_dir():
        for path in sorted(design_dir.rglob("*.md")):
            rel = _rel(root, path)
            if not rel.startswith(DOC_SKIP_PREFIXES):
                docs.append(rel)
    if not routes_path.is_file():
        return Found(
            lines=[
                "load-graph: design/routes.yaml is not a file",
                "FAIL\tdesign/routes.yaml is a directory, not a file: "
                "no routes were read",
            ],
            status="FAIL",
            fields={"doors": 0, "jobs": 0, "docs": len(docs), "problems": 1},
        )
    data, problem = read_routes(routes_path)
    if problem:
        # A present-but-unreadable routes file is a problem in its own
        # right: the cross-checks below would run over an empty map and
        # either pass vacuously (a doc-less tree) or name only the
        # symptom (unrouted docs), never the unreadable root cause.
        return Found(
            lines=[
                "load-graph: design/routes.yaml could not be read",
                f"FAIL\t{problem}",
            ],
            status="FAIL",
            fields={"doors": 0, "jobs": 0, "docs": len(docs), "problems": 1},
        )
    text = routes_path.read_text(encoding="utf-8-sig", errors="replace")
    doors = data.get("doors") if isinstance(data.get("doors"), dict) else {}
    gates = data.get("gates") if isinstance(data.get("gates"), dict) else {}

    fails: list[str] = []
    door_files: dict[str, str] = {}
    for name, spec in sorted(doors.items()):
        if isinstance(spec, dict) and spec.get("file"):
            target = str(spec["file"])
            if target in door_files:
                fails.append(f"duplicate door file: {target} ({door_files[target]}, {name})")
            door_files[target] = name

    referenced = set(_ROUTE_REF_RE.findall(text))
    for rel in sorted(referenced):
        if not (root / rel).is_file():
            fails.append(f"routes names a doc that is not in the tree: {rel}")

    for rel in docs:
        if rel not in referenced:
            fails.append(f"design doc not routed in routes.yaml: {rel}")

    job_count = 0
    for name, spec in sorted(doors.items()):
        jobs, problem = routes_jobs(spec)
        if problem:
            fails.append(f"door {name}: {problem}")
        job_count += len(jobs)
    vocab_problems, vocab_notes = _status_vocabulary_problems(
        root, docs, referenced
    )
    fails += vocab_problems
    lines = [
        f"load-graph: {len(doors)} doors, {job_count} jobs, {len(gates)} gates, "
        f"{len(docs)} design docs"
    ]
    lines += vocab_notes
    lines += [f"FAIL\t{fail}" for fail in fails]
    if not fails:
        lines.append("every routed doc exists and every design doc is routed")
    return Found(
        lines=lines,
        status="FAIL" if fails else "PASS",
        fields={
            "doors": len(doors),
            "jobs": job_count,
            "docs": len(docs),
            "problems": len(fails),
        },
    )


# --------------------------------------------------------------------------
# contracts — the CLI contract (demo: tool-cli)
# --------------------------------------------------------------------------


def contracts_check(registry: Registry | None = None) -> Found:
    """Every registered command resolves, parses, and is uniquely named."""
    registry = registry if registry is not None else load_registry()
    from gameright.core import cli as cli_module

    commands = registry.commands()
    problems: list[str] = []

    for command in commands:
        if not command.help.strip():
            problems.append(f"{command.id}: missing help text")
        module_name, _, func_name = command.handler.partition(":")
        try:
            module = importlib.import_module(module_name)
            target = getattr(module, func_name, None)
        except Exception as exc:  # a handler that cannot import is a finding
            problems.append(
                f"{command.id}: handler {command.handler} does not import "
                f"({exc.__class__.__name__}: {exc})"
            )
            continue
        if not callable(target):
            problems.append(f"{command.id}: handler {command.handler} is not callable")

    for key in ("id", "tool_name"):
        seen: set[str] = set()
        for command in commands:
            value = getattr(command, key)
            if value in seen:
                problems.append(f"duplicate {key}: {value}")
            seen.add(value)

    parser = cli_module.build_parser(registry)
    group_action = next((a for a in parser._actions if a.dest == "group"), None)
    if group_action is None or not group_action.choices:
        problems.append("the CLI parser has no group subparsers")
    else:
        from gameright.core.registry import GROUP_NAMES

        for group in GROUP_NAMES:
            group_parser = group_action.choices.get(group)
            if group_parser is None:
                problems.append(f"the CLI parser has no {group} group")
                continue
            command_action = next(
                (a for a in group_parser._actions if a.dest == "command"), None
            )
            parsed = sorted(command_action.choices) if command_action else []
            expected = sorted(c.name for c in registry.commands(group))
            if parsed != expected:
                problems.append(
                    f"CLI parser commands for {group} differ from the registry: "
                    f"parser={parsed} registry={expected}"
                )

    lines = [f"contracts: {len(commands)} commands checked"]
    lines += [f"FAIL\t{problem}" for problem in problems]
    if not problems:
        lines.append(
            "every handler resolves, every command is in the CLI parser, "
            "MCP tool names are unique"
        )
    return Found(
        lines=lines,
        status="FAIL" if problems else "PASS",
        fields={"commands": len(commands), "problems": len(problems)},
    )


# --------------------------------------------------------------------------
# catalogs — generated surfaces and doc references (demo: tool-docs)
# --------------------------------------------------------------------------


def _ref_re(registry: Registry) -> re.Pattern:
    """The ``gameright <group> <command>`` doc-reference pattern.

    The group set is derived from the registry itself: the hardcoded
    list this replaces (look|prove|shot|ship|doc) silently stopped
    covering the media, lint and img groups, so references to those
    commands were never checked."""
    groups = sorted({c.group for c in registry.commands()})
    return re.compile(
        r"gameright\s+(" + "|".join(map(re.escape, groups)) + r")\s+([a-z][a-z0-9-]*)"
    )


_RELEASE_HEADING_RE = re.compile(r"## \[?\d")


def _changelog_current(text: str) -> str:
    """A CHANGELOG.md's current surface: everything above the first
    release heading (``## M.m.p`` / ``## [M.m.p]``). Below that heading
    the file is assembled history, not live documentation."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if _RELEASE_HEADING_RE.match(line):
            return "\n".join(lines[:i])
    return text


def catalogs_check(root: Path, registry: Registry | None = None) -> Found:
    """A tree's generated surfaces match the registry; its docs' ``gameright``
    command references name real commands. A CHANGELOG.md is scanned
    only down to its first release heading — the assembled history
    below it legitimately names retired commands."""
    if not root.is_dir():
        return _missing_root(root, "catalogs")
    registry = registry if registry is not None else load_registry()
    problems: list[str] = []
    notes: list[str] = []

    stale: list[str] = []
    if (root / "generated").is_dir():
        stale = _generate.stale_files(root, registry)
        for name in stale:
            problems.append(
                f"generated/{name} is stale against the registry (regenerate it)"
            )
    else:
        notes.append(
            "no generated/ folder in this tree — the generated-surface "
            "check does not apply here"
        )

    ref_re = _ref_re(registry)
    known = {(c.group, c.name) for c in registry.commands()}
    refs = 0
    bad_refs: set[str] = set()
    for dirpath, filenames in _walk(root):
        for name in filenames:
            if not name.endswith(".md"):
                continue
            text = (dirpath / name).read_text(encoding="utf-8-sig", errors="replace")
            if name.lower() == "changelog.md":
                # A changelog's assembled release sections are history:
                # they record commands that have since been retired or
                # renamed (this repo's own 0.1.1 section records the
                # retirement of `gameright ship hash`). Only the current
                # surface — the preamble and any unreleased section
                # above the first release heading — is live material
                # whose references must name real commands.
                text = _changelog_current(text)
            for match in ref_re.finditer(text):
                refs += 1
                if (match.group(1), match.group(2)) not in known:
                    bad_refs.add(
                        f"{_rel(root, dirpath / name)}: `gameright {match.group(1)} "
                        f"{match.group(2)}` is not a registered command"
                    )
    problems += sorted(bad_refs)

    lines = [
        f"catalogs: {refs} gameright command references in docs, "
        f"{len(stale)} stale generated files"
    ]
    lines += notes
    lines += [f"FAIL\t{problem}" for problem in problems]
    if not problems:
        lines.append(
            "generated surfaces are current and every gameright reference "
            "names a real command"
        )
    return Found(
        lines=lines,
        status="FAIL" if problems else "PASS",
        fields={"refs": refs, "stale": len(stale), "problems": len(problems)},
    )


# --------------------------------------------------------------------------
# selftests — run a target repo's own selftests
# --------------------------------------------------------------------------

# A selftest that cannot run because an optional executable or module is
# missing is a SKIP, never a FAIL (demo: check_selftests classify).
_SKIP_RE = re.compile(
    r"ModuleNotFoundError: No module named '[\w.]+'"
    r"|No such file or directory: '[^']*(?:godot|grok|ffmpeg|ffprobe|tesseract"
    r"|chrome|chromium|msedge)[^']*'"
    r"|RESULT SKIP\b",
    re.I,
)

_DISCOVER_MAX_BYTES = 2_000_000

# An actual main guard, not a prose mention of one: this module's own
# source talks about ``__main__`` blocks and --selftest in its docs, and
# a substring test would discover (and run) the checker itself.
_MAIN_GUARD_RE = re.compile(r"^if __name__ == ['\"]__main__['\"]", re.M)

# A real --selftest flag, the demo's own test (check_prove SELFTEST_FLAG):
# an add_argument('--selftest'...) call or a '--selftest' in sys.argv
# test — not a prose or dispatch-table mention of the word.
_SELFTEST_FLAG_RE = re.compile(
    r"""^\s*(?:\w+\.add_argument\(\s*['"]--selftest|.*['"]--selftest['"]\s+in\s+(?:sys\.)?argv\b)""",
    re.M,
)

# Entry dispatchers (a COMMANDS/MODULE table) carry their subcommands'
# flags in prose; the flags live in the modules they dispatch to.
_DISPATCHER_RE = re.compile(r"^(?:COMMANDS|MODULE)\s*=", re.M)


def _classify(rc: int | None, text: str) -> tuple[str, str]:
    if rc is None:
        return "FAIL", "timeout"
    match = _SKIP_RE.search(text)
    if rc == 0:
        if match and match.group(0).upper().startswith("RESULT SKIP"):
            return "SKIP", match.group(0).strip()[:120]
        return "PASS", ""
    if match:
        return "SKIP", match.group(0).strip()[:120]
    lines = [line for line in text.splitlines() if line.strip()]
    # With a traceback, the detail is the exception line after it, not
    # the "Traceback" header or an earlier planted failure (demo's rule).
    tb = max(
        (i for i, line in enumerate(lines) if line.startswith("Traceback")),
        default=-1,
    )
    if tb >= 0:
        exc = [line for line in lines[tb + 1:] if not line[:1].isspace()]
        if exc:
            return "FAIL", ("Traceback: " + exc[0].strip())[:160]
    first = next(
        (line for line in lines if re.search(r"FAIL|Error|Traceback", line)),
        lines[-1] if lines else f"exit {rc}",
    )
    return "FAIL", first.strip()[:160]


def _run(root: Path, argv: list[str], timeout: int) -> tuple[str, str, float]:
    start = time.time()
    try:
        proc = subprocess.run(
            argv,
            cwd=root,
            capture_output=True,
            text=True,
            timeout=timeout,
            stdin=subprocess.DEVNULL,
        )
        status, why = _classify(proc.returncode, proc.stdout + "\n" + proc.stderr)
    except subprocess.TimeoutExpired:
        status, why = _classify(None, "")
    except OSError as exc:
        status, why = "SKIP", f"could not run: {exc}"[:120]
    return status, why, time.time() - start


def discover_selftests(root: Path) -> list[tuple[str, list[str]]]:
    """Standalone ``--selftest`` scripts: any .py outside a tests/
    folder that advertises the flag and has a ``__main__`` block. Test
    files are run through unittest discovery instead — a tests/ folder
    excludes its files wherever it sits in the tree (a path component,
    not a leading prefix: packages/<pkg>/tests/ counts too)."""
    items: list[tuple[str, list[str]]] = []
    for dirpath, filenames in _walk(root):
        for name in filenames:
            if not name.endswith(".py"):
                continue
            path = dirpath / name
            rel = _rel(root, path)
            if "tests" in Path(rel).parts:
                continue
            try:
                if path.stat().st_size > _DISCOVER_MAX_BYTES:
                    continue
                src = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            if (
                _SELFTEST_FLAG_RE.search(src)
                and _MAIN_GUARD_RE.search(src)
                and not _DISPATCHER_RE.search(src)
            ):
                items.append((rel, [sys.executable, rel, "--selftest"]))
    return sorted(items)


def _git_status(root: Path) -> str | None:
    code, out = _git(root, "status", "--porcelain", "--untracked-files=all")
    return out if code == 0 else None


def _negative_timeout(timeout: int) -> Found | None:
    """The refusal for a negative --timeout, or None when it is sane.

    A negative timeout expires before anything runs, so every check
    would report a timeout that never happened — the same silent
    acceptance the negative thresholds had (round-14 audit F1 sweep).
    """
    if timeout >= 0:
        return None
    return Found(
        lines=[
            f"--timeout must be 0 or more, got {timeout}: a negative "
            "timeout expires before anything runs, so every check "
            "would report a timeout that never happened. "
            "Nothing was run."
        ],
        status="FAIL",
        fields={"error": "negative-timeout", "timeout": timeout},
    )


def selftests_run(root: Path, *, timeout: int = 120) -> Found:
    """Run the target's unittest suite and its --selftest scripts."""
    if (bad := _negative_timeout(timeout)) is not None:
        return bad
    if not root.is_dir():
        return _missing_root(root, "selftests")
    before = _git_status(root)

    rows: list[tuple[str, str, str, float]] = []
    tests_dir = root / "tests"
    if tests_dir.is_dir() and any(tests_dir.glob("test_*.py")):
        status, why, secs = _run(
            root, [sys.executable, "-m", "unittest", "discover", "-s", "tests"], timeout
        )
        rows.append((status, "tests/ (unittest discover)", why, secs))
    for rel, argv in discover_selftests(root):
        status, why, secs = _run(root, argv, timeout)
        rows.append((status, rel, why, secs))

    if not rows:
        return Found(
            lines=[
                f"No selftests found under {root}: no tests/test_*.py and "
                "no --selftest scripts.",
                "Nothing was run; a tree without selftests is not a failure.",
            ],
            fields={"run": 0},
        )

    tree_changed = before is not None and _git_status(root) != before
    lines = [
        f"{status:4} {secs:5.1f}s {label}" + (f" :: {why}" if why else "")
        for status, label, why, secs in rows
    ]
    if tree_changed:
        lines.append(
            "FAIL\tthe sweep changed the working tree "
            "(git status differs before/after)"
        )
    elif before is None:
        lines.append(
            "NOTE\tthe dirty-tree guard did not run: git status is "
            "unavailable at this root (not a git working tree), so a "
            "sweep that writes files would not be caught"
        )
    counts = {key: sum(1 for row in rows if row[0] == key) for key in ("PASS", "FAIL", "SKIP")}
    failed = counts["FAIL"] + (1 if tree_changed else 0)
    return Found(
        lines=lines,
        status="FAIL" if failed else "PASS",
        fields={
            "run": len(rows),
            "passed": counts["PASS"],
            "failed": failed,
            "skipped": counts["SKIP"],
            "tree_guard": "git" if before is not None else "none",
        },
    )


# --------------------------------------------------------------------------
# prove — diff-driven selection over the checks above
# --------------------------------------------------------------------------


def _godot_tool(module_name: str, func_name: str):
    """Resolve one Godot-side prove check from the ``gameright.godot``
    toolset, or None when that toolset is not installed.

    The prove group's Godot half (script-cap in ``gameright.godot``'s
    prove module, the runtime gates in its gates module) lives in
    the Godot toolset since step 5; on any install without it this
    returns None and the caller degrades to a plain-words INFO.
    Lazy and optional on purpose: the Godot checks must not become
    a hard dependency of this package."""
    try:
        module = importlib.import_module(module_name)
    except ImportError:
        return None
    return getattr(module, func_name, None)


def _godot_missing(what: str) -> Found:
    return Found(
        lines=[
            f"{what} needs the Godot toolset (gameright-godot), which "
            "is not installed for this Python.",
            "The prove group's Godot-side checks live there; install "
            "it to run them from the prove umbrella.",
        ],
        fields={"gameright_godot": "missing"},
    )


def _changed_paths(root: Path, range_spec: str | None) -> list[str] | None:
    """Changed paths for a git range, or the working tree when omitted.

    Returns None when git cannot read the range."""
    if range_spec:
        code, out = _git(root, "diff", "--name-only", range_spec)
        if code != 0:
            return None
        return sorted({line for line in out.splitlines() if line.strip()})
    paths: set[str] = set()
    code, out = _git(root, "diff", "--name-only", "HEAD")
    if code == 0:
        paths |= {line for line in out.splitlines() if line.strip()}
    code, out = _git(root, "ls-files", "--others", "--exclude-standard")
    if code == 0:
        paths |= {line for line in out.splitlines() if line.strip()}
    return sorted(paths)


def prove_diff(
    root: Path,
    *,
    range_spec: str | None = None,
    timeout: int = 120,
    registry: Registry | None = None,
    gates: bool = False,
) -> Found:
    """Select the checks a change set needs, run them, one verdict."""
    if (bad := _negative_timeout(timeout)) is not None:
        return bad
    if not root.is_dir():
        return _missing_root(root, "a change set")
    code, _ = _git(root, "rev-parse", "--git-dir")
    if code != 0:
        return Found(
            lines=[
                f"{root} is not a git working tree.",
                "Prove reads the change set from git; pass --root with a "
                "repo checkout.",
            ],
            fields={"checks": 0},
        )
    changed = _changed_paths(root, range_spec)
    if changed is None:
        return Found(
            lines=[
                f"git could not read the range {range_spec!r} in {root}.",
                "Pass --range with a range git understands (e.g. "
                "origin/main...HEAD), or omit it for the working tree.",
            ],
            fields={"checks": 0},
        )

    registry = registry if registry is not None else load_registry()
    has_gd = any(path.endswith(".gd") for path in changed)
    has_docs = any(
        path.startswith("design/") or path.endswith(".md") for path in changed
    )
    has_py = any(path.endswith(".py") for path in changed)
    # file-cap (issue #101) is selected by the tree's configured
    # file types: a change touching a configured extension runs it.
    # The .gd overlap is script-cap's, not file-cap's: when a
    # script-cap command is registered in this registry (the Godot
    # toolset is installed), .gd changes are already script-cap's
    # selection above — and when .gd changes are in the set at all,
    # that selection has run (or degraded) on them — so file-cap
    # never double-runs .gd inside the umbrella. A standalone
    # `prove file-cap` still covers .gd under the default types.
    # A malformed file_types declaration falls back to the default
    # extensions for *selection* only: selecting file-cap then
    # surfaces the declaration problem as its FAIL.
    configured, ft_problem = file_types(root)
    if ft_problem:
        configured = default_file_types()
    cap_exts = {ext for entry in configured for ext in entry.extensions}
    script_cap_registered = any(
        c.group == "prove" and c.name == "script-cap" for c in registry.commands()
    )
    if script_cap_registered or has_gd:
        cap_exts.discard(".gd")
    has_cap = any(
        Path(path).suffix.lower() in cap_exts for path in changed
    )
    # A tools-shaped tree carries the registry surfaces the contracts /
    # catalogs checks apply to. The sniff used to test only for a
    # generated/ folder or the old src/wdbtools layout; since step 4
    # the toolsets live in packages/gameright-* beside the root
    # distribution, so a packages/ row of them is the same signal.
    # (The src/wdbtools clause went with issue #98: the root
    # distribution is a pure metapackage now and lives nowhere.)
    packages_dir = root / "packages"
    tools_shaped = (
        (root / "generated").is_dir()
        or (packages_dir.is_dir() and any(packages_dir.glob("gameright-*")))
    )

    plan: list[tuple[str, Found]] = []

    def run(name: str, found: Found) -> None:
        plan.append((name, found))

    if has_gd:
        script_cap = _godot_tool("gameright.godot.prove", "script_cap")
        if script_cap is None:
            run("script-cap", _godot_missing("script-cap"))
        else:
            run("script-cap", script_cap(root))
        if gates:
            gd_load = _godot_tool("gameright.godot.gates", "gd_load")
            if gd_load is None:
                run("gd-load", _godot_missing("gd-load"))
            else:
                run(
                    "gd-load",
                    gd_load(root, base=range_spec, timeout=timeout),
                )
    if has_cap:
        run("file-cap", file_cap(root))
    if has_docs:
        run("load-graph", load_graph(root))
        run("docs-size", docs_size(root))
    if tools_shaped and (has_py or any(p.startswith("generated/") for p in changed)):
        run("contracts", contracts_check(registry))
        run("catalogs", catalogs_check(root, registry))
    if has_py:
        run("selftests", selftests_run(root, timeout=timeout))

    scope = f"range {range_spec}" if range_spec else "working tree"
    if not plan:
        return Found(
            lines=[
                f"prove: {len(changed)} changed path(s) in the {scope}; "
                "no checks selected for them.",
                "Checks are selected by what changed: .gd -> script-cap "
                "(+ gd-load with --gates), a configured file type's "
                "extensions -> file-cap, design/docs -> load-graph + "
                "docs-size, .py -> selftests (+ contracts/catalogs in a "
                "tools-shaped tree).",
            ],
            fields={"changed": len(changed), "checks": 0},
        )

    lines = [
        f"prove: {len(changed)} changed path(s) in the {scope}, "
        f"{len(plan)} check(s) selected"
    ]
    failed = 0
    saw_pass = False
    for name, found in plan:
        lines.append(f"check {name}: {found.status}")
        if found.status == "FAIL":
            failed += 1
            lines += ["  " + line for line in found.lines]
        elif found.fields.get("gameright_godot") == "missing":
            # A Godot-side check skipped for want of the toolset says
            # why, in plain words — a bare INFO would read as a pass.
            lines += ["  " + line for line in found.lines]
        elif found.status == "PASS":
            saw_pass = True
    status = "FAIL" if failed else ("PASS" if saw_pass else "INFO")
    return Found(
        lines=lines,
        status=status,
        fields={"changed": len(changed), "checks": len(plan), "failed": failed},
    )


# --------------------------------------------------------------------------
# handlers — thin registry adapters
# --------------------------------------------------------------------------


def contracts(ctx) -> tuple[str, dict]:
    return _emit(ctx, contracts_check(ctx.registry))


def catalogs(ctx) -> tuple[str, dict]:
    return _emit(ctx, catalogs_check(_root(ctx), ctx.registry))


def load_graph_cmd(ctx) -> tuple[str, dict]:
    return _emit(ctx, load_graph(_root(ctx)))


def docs_size_cmd(ctx) -> tuple[str, dict]:
    return _emit(
        ctx,
        docs_size(
            _root(ctx),
            limit=int(getattr(ctx.args, "limit", DOCS_SIZE_BYTES) or DOCS_SIZE_BYTES),
            list_all=bool(getattr(ctx.args, "all", False)),
        ),
    )


def file_cap_cmd(ctx) -> tuple[str, dict]:
    raw_limit = getattr(ctx.args, "limit", None)
    return _emit(
        ctx,
        file_cap(
            _root(ctx),
            type_name=getattr(ctx.args, "type", None) or None,
            limit=int(raw_limit) if raw_limit is not None else None,
        ),
    )


def selftests(ctx) -> tuple[str, dict]:
    return _emit(
        ctx, selftests_run(_root(ctx), timeout=int(getattr(ctx.args, "timeout", 120) or 120))
    )


def prove(ctx) -> tuple[str, dict]:
    return _emit(
        ctx,
        prove_diff(
            _root(ctx),
            range_spec=getattr(ctx.args, "range", None),
            timeout=int(getattr(ctx.args, "timeout", 120) or 120),
            registry=ctx.registry,
            gates=bool(getattr(ctx.args, "gates", False)),
        ),
    )
