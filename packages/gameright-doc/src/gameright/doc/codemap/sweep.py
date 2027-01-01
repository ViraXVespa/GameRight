from __future__ import annotations
from collections.abc import Callable
from pathlib import Path
from gameright.core.found import DEFAULT_CODE_ROOTS, Found, _missing_root, _root, code_roots
from gameright.core.doclayout import tree_path
from . import dbrows
from .loading import _MapUnreadable, _RowsRefused, _load_rows, _missing_map, _refused_map, _unreadable_map
from .patch import _no_rows_refusal
from .format import _resolve_ticks
from .cm_rows import find_system, system_choices


def _sweep_resolved(live_cell: str) -> list[str]:
    """Sweep's resolution: full ticks, and bare ticks resolved against
    the last folder (a bare tick before any full path resolves to
    nothing here — unlike row_paths, which also keeps the bare name
    for matching). Deduped, order kept."""
    seen: set[str] = set()
    uniq: list[str] = []
    for _m, token, resolved, inherited in _resolve_ticks(live_cell):
        if "/" not in token and not inherited:
            continue
        if resolved not in seen:
            seen.add(resolved)
            uniq.append(resolved)
    return uniq


# ---------------------------------------------------------------------------
# cluster shapes — one per language, registered by file suffix (issue #106)
#
# A shape function takes the tree root and one listed path (repo-relative
# posix) and returns the cluster-member paths (repo-relative posix) that
# belong with it — the files a reader navigates to from the listed one.
# build_sweep consults CLUSTER_SHAPES by suffix and holds no per-language
# conditionals; a suffix with no registered shape gets no cluster lines.
# Cluster lines are a coverage aid only: they never affect the verdict.
# To add a language: write one shape function, register it here, add
# tests. A shape never returns the listed path itself (the sweep already
# prints it as a path line).
# ---------------------------------------------------------------------------


def _gdscript_cluster(root: Path, listed: str) -> list[str]:
    """The GDScript facade shape (the demo's): the helpers in the
    sibling folder named after the listed file's stem."""
    folder = root / Path(listed).parent / Path(listed).stem
    if not folder.is_dir():
        return []
    return [h.relative_to(root).as_posix() for h in sorted(folder.glob("*.gd"))]


def _python_cluster(root: Path, listed: str) -> list[str]:
    """The Python shape: the package is the cluster unit.

    A listed package anchor (``<pkg>/__init__.py``) clusters the
    package's own modules — the ``*.py`` files directly in ``<pkg>/`` —
    plus the ``__init__.py`` of each direct subpackage. A listed module
    with a sibling package directory of the same stem (containing
    ``__init__.py``) clusters that package's direct ``*.py`` modules,
    the mirror of the GDScript facade shape. A plain module with
    neither has no cluster.
    """
    path = Path(listed)
    if path.name == "__init__.py":
        pkg = root / path.parent
        if not pkg.is_dir():
            return []
        members = [
            m.relative_to(root).as_posix()
            for m in sorted(pkg.glob("*.py"))
            if m.relative_to(root).as_posix() != listed
        ]
        for sub in sorted(d for d in pkg.iterdir() if d.is_dir()):
            anchor = sub / "__init__.py"
            if anchor.is_file():
                members.append(anchor.relative_to(root).as_posix())
        return members
    sibling = root / path.parent / path.stem
    if sibling.is_dir() and (sibling / "__init__.py").is_file():
        return [m.relative_to(root).as_posix() for m in sorted(sibling.glob("*.py"))]
    return []


CLUSTER_SHAPES: dict[str, Callable[[Path, str], list[str]]] = {
    ".gd": _gdscript_cluster,
    ".py": _python_cluster,
}


def build_sweep(root: Path, system: str = "") -> Found:
    """A coverage checklist for one system, or every system."""
    if not root.is_dir():
        return _missing_root(root, "a code-map sweep")
    try:
        # The database form first (GR #3065), as the row read's.
        loaded = dbrows.load_rows(root) or _load_rows(root)
    except _MapUnreadable as exc:
        return _unreadable_map(root, "sweep", str(exc))
    except _RowsRefused as exc:
        return _refused_map(root, "sweep", str(exc))
    if loaded is None:
        return _missing_map(root, "sweep")
    rows, _text = loaded
    targets = [r for r in rows if not system or find_system([r], system)]
    lines = [
        f"# code-map sweep: {system or 'all systems'}",
        f"root: {root}",
    ]
    if system and not targets:
        if rows:
            lines += [
                f"No system row matches {system!r}.",
                "systems: " + ", ".join(system_choices(rows, system)),
            ]
        else:
            lines += _no_rows_refusal(system, "then run the sweep again.")
        return Found(
            lines=lines,
            status="FAIL",
            fields={"action": "sweep", "found": 0, "systems": 0, "error": "unknown-system"},
        )
    missing_total = 0
    for r in targets:
        lines.append(f"system: {r.system}")
        uniq = _sweep_resolved(r.live)
        for p in uniq:
            # A tick is tested as what it names — folder tick
            # (trailing /) by is_dir(), file tick by is_file()
            # (issue #299; the demo used is_file() for both).
            target = root / p
            exists = target.is_dir() if p.endswith("/") else target.is_file()
            lines.append(f"  path: {p} exists: {'yes' if exists else 'NO'}")
            if not exists:
                missing_total += 1
        for p in uniq:
            shape = CLUSTER_SHAPES.get(Path(p).suffix)
            if shape is None:
                continue
            for rel in shape(root, p):
                if rel != p:
                    lines.append(f"  cluster: {rel}")
        design = tree_path(root, 'design') / f"{r.system.lower().replace(' ', '-')}.md"
        if design.is_file():
            lines.append(f"  design: {design.relative_to(root).as_posix()}")
        lines.append("")
    return Found(
        lines=lines,
        status="FAIL" if missing_total else "PASS",
        fields={
            "action": "sweep",
            "found": 1,
            "systems": len(targets),
            "missing": missing_total,
        },
    )
