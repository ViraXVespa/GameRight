from __future__ import annotations
import re
from collections import defaultdict
from pathlib import Path
from .module import _ENTRY_RE, _HANDLER_RE, _Module, _is_test_module, _resolve_in_tree


def _import_edges(
    modules: dict[str, _Module],
) -> tuple[
    dict[str, set[str]],
    dict[str, set[str]],
    dict[str, set[str]],
    dict[str, set[str]],
]:
    """(import edges, reach edges, string edges, string reach edges).

    Import edges come from plain and from imports, resolved to
    tree modules (a from-import of a name that is itself a
    submodule names that submodule too); a bare single-name
    import resolves to the one same-directory module of that
    name. String edges come from string literals naming a tree
    module or carrying a ``module:attr`` handler string.

    The reach maps close every target over its ancestor
    packages — importing ``a.b.c`` executes ``a``'s and
    ``a.b``'s ``__init__`` on the way in — and serve
    reachability only: unit formation reads the direct edges,
    because a package module is imported by everything in its
    package and would otherwise be swallowed as a "piece" of
    every unit in it.
    """
    names = set(modules)
    by_dir_stem: dict[tuple[str, str], str] = {}
    for mod in modules.values():
        path = Path(mod.rel)
        by_dir_stem.setdefault((path.parent.as_posix(), path.stem), mod.name)

    def bare(name: str, importer: _Module) -> str | None:
        if "." in name:
            return None
        return by_dir_stem.get(
            (Path(importer.rel).parent.as_posix(), name)
        )

    def add(edge_map: dict[str, set[str]], importer: str, target: str | None) -> None:
        if target and target != importer:
            edge_map[importer].add(target)

    edges: dict[str, set[str]] = defaultdict(set)
    string_edges: dict[str, set[str]] = defaultdict(set)
    for mod in modules.values():
        for src in list(mod.from_imports) + list(mod.imports):
            add(edges, mod.name, _resolve_in_tree(names, src) or bare(src, mod))
        for src, imported in mod.from_imports.items():
            for item in imported:
                add(edges, mod.name, _resolve_in_tree(names, f"{src}.{item}"))
        for text in mod.strings:
            # A handler string is tried first: its module part
            # contains dots the plain walk-up would climb past,
            # resolving "a.b.c:func" to the package a.b instead.
            match = _HANDLER_RE.match(text)
            if match:
                add(string_edges, mod.name, _resolve_in_tree(names, match.group(1)))
                continue
            add(string_edges, mod.name, _resolve_in_tree(names, text))

    def closed(edge_map: dict[str, set[str]]) -> dict[str, set[str]]:
        out: dict[str, set[str]] = defaultdict(set)
        for importer, targets in edge_map.items():
            for target in targets:
                out[importer].add(target)
                parts = target.split(".")
                for cut in range(1, len(parts)):
                    ancestor = ".".join(parts[:cut])
                    if ancestor in names and ancestor != importer:
                        out[importer].add(ancestor)
        return out

    return edges, closed(edges), string_edges, closed(string_edges)


def _declared_roots(root: Path, roots: list[str], modules: dict[str, _Module]) -> set[str]:
    """Modules the tree's own declarations make entry points.

    Every pyproject in the tree (the root's and each package's)
    is read for ``module:attr`` strings — console scripts and
    entry points alike: the registry's definitions modules are
    named exactly that way, and a declaration is a root whatever
    section carries it.
    """
    names = set(modules)
    declared: set[str] = set()
    candidates = [root / "pyproject.toml"]
    for rel_root in roots:
        base = root / rel_root
        if base.is_dir():
            candidates.extend(sorted(base.rglob("pyproject.toml")))
    for path in candidates:
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for match in _ENTRY_RE.finditer(text):
            target = _resolve_in_tree(names, match.group(1))
            if target:
                declared.add(target)
    return declared


def _form_units(
    modules: dict[str, _Module],
    importers: dict[str, set[str]],
) -> list[tuple[str, frozenset[str]]]:
    """The unit partition: (front door, members), deterministic.

    A module joins a door's unit when every non-test importer of
    it already stands in the unit; growth is a fixpoint from the
    door. Doors seat largest-unit-first (name order on ties), so
    a module two doors could claim goes to the larger unit, and
    every module ends in exactly one unit.
    """

    def grow(door: str, claimed: set[str]) -> set[str]:
        unit = {door}
        changed = True
        while changed:
            changed = False
            for name, mod in modules.items():
                if name in unit or name in claimed or _is_test_module(mod.rel):
                    continue
                imps = importers.get(name, set())
                if imps and imps <= unit:
                    unit.add(name)
                    changed = True
        return unit

    sizes: list[tuple[int, str]] = []
    for name, mod in modules.items():
        if _is_test_module(mod.rel):
            continue
        unit = grow(name, set())
        if len(unit) > 1:
            sizes.append((len(unit), name))
    sizes.sort(key=lambda row: (-row[0], row[1]))
    claimed: set[str] = set()
    units: list[tuple[str, frozenset[str]]] = []
    for _size, door in sizes:
        if door in claimed:
            continue
        unit = grow(door, claimed)
        if len(unit) <= 1:
            continue
        units.append((door, frozenset(unit)))
        claimed.update(unit)
    for name in sorted(modules):
        if name not in claimed and not _is_test_module(modules[name].rel):
            units.append((name, frozenset({name})))
            claimed.add(name)
    units.sort(key=lambda row: row[0])
    return units


def _reach(
    edges: dict[str, set[str]], starts: set[str]
) -> set[str]:
    seen = set(starts)
    stack = list(starts)
    while stack:
        node = stack.pop()
        for target in edges.get(node, ()):
            if target not in seen:
                seen.add(target)
                stack.append(target)
    return seen


def _normalized_lines(text: str) -> list[tuple[str, int]]:
    """(normalized line, 1-based line number): comments and blank
    lines dropped, whitespace collapsed — the dupes block read's
    normalization, at module level."""
    out: list[tuple[str, int]] = []
    for lineno, raw in enumerate(text.splitlines(), 1):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        out.append((re.sub(r"\s+", " ", stripped), lineno))
    return out
