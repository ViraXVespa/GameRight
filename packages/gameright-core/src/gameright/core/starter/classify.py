from __future__ import annotations
from pathlib import Path
from ..found import (
    Found,
    _missing_root,
    _rel,
    _root,
    _tree_root_from,
    github_stand_down,
    read_only_stand_down,
    read_routes,
)
from ..doclayout import canonical_rel, relocate_rel, relocate_text, tree_path
from .constants import CORPUS_EXEMPT_PREFIXES, _PROTOCOL_NAME_PREFIXES


def _header_status(text: str) -> str:
    for line in text.splitlines()[:15]:
        if line.startswith("Status:"):
            return line.split(":", 1)[1].strip()
        if line.startswith("## "):
            break
    return "(none)"


def _routes_roles(data: dict) -> dict[str, list[str]]:
    """path -> the roles the routes file gives it."""
    roles: dict[str, list[str]] = {}

    def add(path, role):
        if isinstance(path, str) and path.endswith(".md"):
            roles.setdefault(path, []).append(role)

    boot = data.get("boot") or {}
    if isinstance(boot, dict):
        add(boot.get("agents"), "boot")
        paths = boot.get("paths") or {}
        if isinstance(paths, dict):
            for value in paths.values():
                add(value, "boot path")

    def walk_requires(node):
        if isinstance(node, dict):
            for value in node.values():
                walk_requires(value)
        elif isinstance(node, list):
            for item in node:
                add(item, "required")

    walk_requires(data.get("requires") or {})
    indexes = data.get("indexes") or {}
    if isinstance(indexes, dict):
        for value in indexes.values():
            add(value, "index")
    doors = data.get("doors") or {}
    if isinstance(doors, dict):
        for door in doors.values():
            if isinstance(door, dict):
                add(door.get("file"), "door")
                jobs = door.get("jobs") or {}
                values = jobs.values() if isinstance(jobs, dict) else jobs
                for value in values:
                    add(value, "job doc")
    gates = data.get("gates") or {}
    if isinstance(gates, dict):
        for gate in gates.values():
            if isinstance(gate, dict):
                add(gate.get("file"), "gate")
    human = data.get("human") or []
    if isinstance(human, list):
        for item in human:
            add(item, "human")
    return roles


def _classify_doc(rel: str, status: str) -> tuple[str, str]:
    """(functional class, proposed destination) from the signals
    available without reading minds: the folder, the header
    kind, the filename family. A doc whose signals disagree is
    a hybrid, and the worksheet says so — a human decides those,
    per the #139 migration rule."""
    name = rel.rsplit("/", 1)[-1]
    kind = status.lower()
    if rel.startswith("protocol/"):
        return "protocol", "stays in protocol/"
    if name == "README.md" or kind.startswith("index"):
        return "index", "stays (an index stays where it fronts)"
    protocol_named = name.startswith(_PROTOCOL_NAME_PREFIXES)
    if "protocol" in kind:
        return "protocol", f"protocol/{name}"
    if protocol_named and kind.startswith("current plan"):
        return (
            "hybrid — header says design, name says protocol",
            "decide: split it, or assign it whole with the reason recorded",
        )
    if protocol_named:
        return "protocol (by name)", f"protocol/{name}"
    if "record" in kind:
        return "record", "stays in design/ (a record)"
    if kind.startswith("current plan"):
        return "design", "stays in design/"
    return "design (by folder; the header gives no other signal)", "stays in design/"


def classify_tree(root) -> Found:
    """The classification worksheet: every design/ and
    protocol/ doc with its routes role, header status,
    functional class and proposed destination. Writes nothing;
    the worksheet precedes any move (issue #139 §7)."""
    root_path = Path(root)
    if not root_path.is_dir():
        return _missing_root(root_path, "a tree to classify")
    data: dict = {}
    routes_path = tree_path(root_path, 'design/routes.yaml')
    if routes_path.is_file():
        data, problem = read_routes(routes_path)
        if problem:
            return Found(
                lines=[problem],
                status="FAIL",
                fields={"error": "routes-unreadable", "docs": 0},
            )
    roles = _routes_roles(data)
    lines: list[str] = []
    counts: dict[str, int] = {}
    total = 0
    for folder in ("design", "protocol"):
        base = tree_path(root_path, folder)
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*.md")):
            rel = _rel(root_path, path)
            if canonical_rel(root_path, rel).startswith(CORPUS_EXEMPT_PREFIXES):
                continue
            total += 1
            status = _header_status(path.read_text(encoding="utf-8", errors="replace"))
            cls, dest = _classify_doc(canonical_rel(root_path, rel), status)
            key = cls.split(" ")[0]
            counts[key] = counts.get(key, 0) + 1
            role = ", ".join(roles.get(rel, ["unrouted"]))
            lines.append(
                f"{rel} | role: {role} | status: {status} | class: {cls} | -> {dest}"
            )
    if total == 0:
        lines.append(
            "No design/ or protocol/ docs to classify — the tree "
            "has no corpus yet; `gameright setup starter` lays the "
            "core down directly."
        )
    else:
        lines.append(
            "The worksheet only: nothing was moved. Work it top "
            "to bottom — for each doc, confirm the class, then "
            "move it to its destination by hand (routes, indexes "
            "and citing docs move in the same change), or record "
            "why it stays."
        )
    fields: dict = {"docs": total}
    for key, count in sorted(counts.items()):
        fields[key] = count
    return Found(lines=lines, status="INFO", fields=fields)
