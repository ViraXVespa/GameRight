from __future__ import annotations
from pathlib import Path
from .. import docio
from gameright.core.found import Found, _action_result, _fail, _missing_root, _pass
from gameright.core.doclayout import tree_path
from .parse import Hit, MAIN_FILE, PREFERRED_ORDER, _Refused, find_hits, parse_hits


def _system_of(name: str) -> str | None:
    """The system a tunables file name declares, or None:
    ``tunables.md`` is ``main``; ``tunables-<system>.md`` declares
    ``<system>`` (an empty suffix declares nothing)."""
    if name == MAIN_FILE:
        return "main"
    if name.startswith("tunables-") and name.endswith(".md"):
        return name[len("tunables-") : -len(".md")] or None
    return None


def discover_systems(root: Path) -> list[tuple[str, str]]:
    """(system, file name) for every tunables doc the tree declares,
    in merged-read order: ``tunables.md`` first, then the demo's
    systems in their shipped order, then any other declared system
    suffix-alphabetical.

    Discovery is by filename alone — a name in ``design/`` declares
    its system whether or not routes or any other file mentions it.
    File names in a directory are unique and the name→system mapping
    is one-to-one, so no system can be declared twice."""
    design = tree_path(root, 'design')
    found: dict[str, str] = {}
    if design.is_dir():
        for entry in design.iterdir():
            system = _system_of(entry.name)
            if system is not None:
                found[system] = entry.name
    ordered: list[tuple[str, str]] = []
    if "main" in found:
        ordered.append(("main", found.pop("main")))
    for system in PREFERRED_ORDER:
        if system in found:
            ordered.append((system, found.pop(system)))
    for system in sorted(found):
        ordered.append((system, found[system]))
    return ordered


def _files_for(root: Path, system: str) -> tuple[list[str], str]:
    """(file names to read in order, the anchor name for messages).

    With ``--system``, exactly that system's file — and the system
    must be one the tree declares: an undeclared system refuses in
    plain words naming the declared ones, never a silent empty read
    over a vocabulary the caller invented (#64). Without it, every
    discovered file in merged-read order, anchored on
    ``tunables.md`` (the name the absent-tree messages have always
    used)."""
    declared = discover_systems(root)
    if system:
        for name_sys, fname in declared:
            if name_sys == system:
                return [fname], fname
        if declared:
            names = ", ".join(f"{s} (design/{f})" for s, f in declared)
            raise _Refused(
                f"--system {system!r} matches no tunables file under {root}: "
                f"this tree's tunables systems are {names}. "
                "A system is the suffix of its design/tunables-<system>.md file; "
                "design/tunables.md is 'main'."
            )
        raise _Refused(
            f"--system {system!r} matches no tunables file under {root}: "
            "this tree declares no tunables systems — it has no design/tunables*.md files."
        )
    return [fname for _s, fname in declared], MAIN_FILE


def _read_docs(
    root: Path, names: list[str]
) -> tuple[list[tuple[Path, str]], list[tuple[Path, str]]]:
    """((path, text) for every named doc that reads, (path, detail)
    for every one that exists but cannot be read as UTF-8 text).

    A tunables file that is present but unreadable — bad bytes, or a
    folder sitting at the file's path — must never be silently read
    as an empty table: one stray byte used to wipe a whole valid
    table from list's view and make diff report "no drift" over data
    it never read (round-19 audit F1). Absent files are not in
    either list; absence keeps the guide's INFO posture, and
    ``doc code-map check`` FAILing plainly on an unreadable map is
    the model for the unreadable side."""
    docs: list[tuple[Path, str]] = []
    unreadable: list[tuple[Path, str]] = []
    for name in names:
        path = tree_path(root, 'design') / name
        if path.is_file():
            try:
                docs.append((path, docio.read_text(path).text))
            except (OSError, UnicodeDecodeError) as exc:
                unreadable.append((path, str(exc)))
        elif path.exists():
            unreadable.append((path, "it is a folder, not a file"))
    return docs, unreadable


def _unreadable_found(root: Path, unreadable: list[tuple[Path, str]], **fields: object) -> Found:
    lines = [
        f"{_rel(root, path)} is not readable UTF-8 text: {detail}"
        for path, detail in unreadable
    ]
    lines.append(
        "A tunables doc is a hand-authored markdown file; re-save it as UTF-8 and try again. "
        "Its rows were not read, so no verdict was issued over them."
    )
    return _fail(lines, error="unreadable-tunables", **fields)


def _find(
    root: Path, key: str, names: list[str]
) -> tuple[list[tuple[Path, Hit]], bool, list[tuple[Path, str]]]:
    """((path, hit) for every row matching key, whether any named file
    exists, the present-but-unreadable docs)."""
    docs, unreadable = _read_docs(root, names)
    found: list[tuple[Path, Hit]] = []
    for path, text in docs:
        found += [(path, h) for h in find_hits(parse_hits(text), key)]
    return found, _any_exists(root, names), unreadable


def _all_rows(
    root: Path, names: list[str]
) -> tuple[list[tuple[Path, Hit]], bool, list[tuple[Path, str]]]:
    docs, unreadable = _read_docs(root, names)
    rows: list[tuple[Path, Hit]] = []
    for path, text in docs:
        rows += [(path, h) for h in parse_hits(text)]
    return rows, _any_exists(root, names), unreadable


def _any_exists(root: Path, names: list[str]) -> bool:
    """The tunables layer is present when any discovered file is a
    file — a tree whose only tunables doc is tunables-ai.md has a
    numbers layer, whatever tunables.md's absence says."""
    return any((tree_path(root, 'design') / name).is_file() for name in names)


def _no_tunables(anchor: str, root: Path, **fields: object) -> Found:
    """The read actions' answer when the tree carries no tunables doc:
    the adoption guide's state table promises "no rows to read" for an
    absent design/tunables*.md, so list/get/diff degrade to a
    plain-words INFO with zero rows. The write actions (set/add) keep
    refusing — there is no row to write to."""
    return Found(
        lines=[f"no design/{anchor} under {root} — no tunables rows to read."],
        fields=fields,
    )


def _rel(root: Path, path: Path) -> str:
    return f"design/{path.name}" if path.parent.name == "design" else str(path)


def _format_hit(root: Path, path: Path, hit: Hit) -> list[str]:
    return [
        f"{_rel(root, path)}:{hit.index + 1}  {hit.key_cell} = {hit.live_cell}  [{hit.section}]",
        f"  aliases: {', '.join(hit.aliases)}",
    ]
