"""readers — the consumer graph a removed surface's
selection reads.

The import graph (``affectedmap``) carries module edges,
but a tree's files also consume other paths as data: a
surface read by path at test time, a module loaded by
path. Those consumptions are the only standing record of
who reads such a surface, and a removed surface's readers
stand on paths the change never touches, so no path-based
derivation sees them (issue #2123). This module derives
them: the consumer graph over the tree's Python files —
consumed path -> the files that consume it, and how (by
path reference, or by import) — read from each file's
read positions (a ``read_text`` receiver, an ``open`` in
a read mode, a module loader's argument, over constants
and path-part chains alike: ``root / "generated" /
"catalog.md"`` and their kin) and from its imports under
any naming the tree executes (the canonical module name,
or the name relative to the importer's own directory —
the shape the suite runner runs, its directory on the
child's path). Walked from a removed path, the graph
names the tests that reach the surface, each with its
chain.

Readers standing in non-Python text are not derived: the
graph's population is the tree's Python files, as the
import graph's is.
"""
from __future__ import annotations

import ast
from pathlib import Path

from ..affectedmap import _imports_of, _walk, module_name
from .declaration import all_test_files
from .discover import Declaration

_SKIP_DIRS = {".git", "__pycache__", "build", "dist", "node_modules", ".venv"}

_BY_PATH = "reads"
_BY_IMPORT = "imports"


def _python_files(root: Path) -> list[str]:
    files: list[str] = []
    for dirpath, dirnames, filenames in _walk(root):
        dirnames[:] = [
            d for d in dirnames if d not in _SKIP_DIRS and not d.endswith(".egg-info")
        ]
        for name in filenames:
            if name.endswith(".py"):
                files.append((Path(dirpath) / name).relative_to(root).as_posix())
    return sorted(files)


def _chain_parts(node: ast.AST) -> list[str | None]:
    """A ``/``-chain flattened: its string constants in
    order, None for any non-constant operand."""
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
        return _chain_parts(node.left) + _chain_parts(node.right)
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return [node.value]
    return [None]


def _runs(parts: list[str | None]) -> list[str]:
    """The joined paths in a flattened operand run: each
    maximal run of two or more consecutive string constants,
    joined by ``/``."""
    out: list[str] = []
    run: list[str] = []
    for part in parts + [None]:
        if part is None:
            if len(run) >= 2:
                out.append("/".join(run))
            run = []
        else:
            run.append(part)
    return out


def _path_of_expr(node: ast.AST) -> str | None:
    """The tree path one expression names, when it names
    exactly one: a string constant carrying a ``/``, or a
    path-part chain with one joined run."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        value = node.value
        if "/" in value:
            return value[2:] if value.startswith("./") else value
        return None
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
        runs = _runs(_chain_parts(node))
        return runs[0] if len(runs) == 1 else None
    return None


def _open_mode(node: ast.Call) -> str:
    """An ``open`` call's mode constant, positional or
    keyword; empty when no constant mode stands."""
    mode = ""
    if len(node.args) > 1:
        second = node.args[1]
        if isinstance(second, ast.Constant) and isinstance(second.value, str):
            mode = second.value
    for keyword in node.keywords:
        if keyword.arg == "mode" and isinstance(
            keyword.value, ast.Constant
        ) and isinstance(keyword.value.value, str):
            mode = keyword.value.value
    return mode


def _references_of(path: Path) -> set[str]:
    """The tree paths one Python file reads: the paths
    standing in a read position in the file — a
    ``read_text`` / ``read_bytes`` receiver, an ``open``
    in a read mode (its receiver or first argument), a
    module loader's argument (``spec_from_file_location``
    and its kin) — with a name assigned a path expression
    resolving to that path, one hop, in the same file.
    Less the paths the file itself writes (a
    ``write_text`` / ``write_bytes`` receiver, an ``open``
    in a write mode, an argument to a ``write(...)``
    staging helper): a file that writes a path authors
    its own copy of it — a fixture's map, a regenerated
    surface — and is its producer, not a reader of the
    tree's standing surface.

    A path merely named as data — a constant in a list of
    surfaces, a declaration's tuple, a dict key — is not a
    reference: root-parameterized machinery names every
    subject tree's paths the same way, and only a read in
    the file ties the name to this tree's surface. That is
    the derivation's stated boundary: a read assembled
    through a variable the file never resolves, or standing
    in another file's data, derives nothing here."""
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="ignore"))
    except (OSError, SyntaxError, ValueError):
        return set()
    assigned: dict[str, str] = {}
    for node in ast.walk(tree):
        value: ast.AST | None = None
        targets: list[ast.AST] = []
        if isinstance(node, ast.Assign):
            value, targets = node.value, list(node.targets)
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            value, targets = node.value, [node.target]
        if value is not None:
            target_path = _path_of_expr(value)
            if target_path:
                for target in targets:
                    if isinstance(target, ast.Name):
                        assigned[target.id] = target_path

    def resolve(node: ast.AST) -> str | None:
        if isinstance(node, ast.Name):
            return assigned.get(node.id)
        return _path_of_expr(node)

    out: set[str] = set()
    written: set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")
        if name in {"read_text", "read_bytes"} and isinstance(func, ast.Attribute):
            target = resolve(func.value)
            if target:
                out.add(target)
        elif name in {"write_text", "write_bytes"} and isinstance(func, ast.Attribute):
            target = resolve(func.value)
            if target:
                written.add(target)
        elif name == "open":
            if isinstance(func, ast.Attribute):
                target = resolve(func.value)
            else:
                target = resolve(node.args[0]) if node.args else None
            if target:
                if any(flag in _open_mode(node) for flag in "wax"):
                    written.add(target)
                else:
                    out.add(target)
        elif name in {"spec_from_file_location", "SourceFileLoader", "FileLoader"}:
            for arg in node.args:
                target = resolve(arg)
                if target:
                    out.add(target)
        elif name == "write":
            for arg in node.args:
                target = resolve(arg)
                if target:
                    written.add(target)
    return out - written


def _consumer_graph(
    root: Path, files: list[str]
) -> dict[str, set[tuple[str, str]]]:
    """consumed path -> {(consuming file, how)} over the
    tree's Python files: by path reference, and by import
    under the canonical name or the name relative to the
    importer's directory (parent chains walked, as the
    import graph walks them)."""
    by_module: dict[str, str] = {}
    by_local: dict[tuple[str, str], str] = {}
    for rel in files:
        by_module.setdefault(module_name(root, rel), rel)
        parts = list(Path(rel).parts)
        for i in range(1, len(parts)):
            by_local.setdefault(
                ("/".join(parts[:i]), module_name(root, "/".join(parts[i:]))), rel
            )
    consumers: dict[str, set[tuple[str, str]]] = {}
    for rel in files:
        for ref in _references_of(root / rel):
            consumers.setdefault(ref, set()).add((rel, _BY_PATH))
        directory = "/".join(Path(rel).parts[:-1])
        for imported in _imports_of(root / rel):
            target = imported
            hit: str | None = None
            while target:
                hit = by_local.get((directory, target)) or by_module.get(target)
                if hit is not None:
                    break
                target = target.rpartition(".")[0]
            if hit is not None and hit != rel:
                consumers.setdefault(hit, set()).add((rel, _BY_IMPORT))
    return consumers


def removed_surface_tests(
    root: Path, decl: Declaration, removed: list[str]
) -> tuple[dict[str, str], set[str]]:
    """(test file -> derivation, the removed paths that
    derived at least one test): the tests that reach a
    removed surface through the consumer graph, each named
    with its chain — ``<surface> removed; <file> reads it
    by path; <file> imports it; ...``. A removed path no
    standing file consumes derives nothing and stands
    outside the answered set: its standing treatment
    stands."""
    tests = set(all_test_files(root, decl))
    consumers = _consumer_graph(root, _python_files(root))
    found: dict[str, str] = {}
    answered: set[str] = set()
    for surface in removed:
        seen = {surface}
        frontier = [
            (f, f"{f} reads {surface} by path" if how == _BY_PATH else f"{f} imports {surface}")
            for f, how in sorted(consumers.get(surface, ()))
        ]
        while frontier:
            nxt: list[tuple[str, str]] = []
            for f, chain in frontier:
                if f in seen:
                    continue
                seen.add(f)
                if f in tests:
                    found.setdefault(f, f"{surface} removed; {chain}")
                    answered.add(surface)
                    continue
                for g, how in sorted(consumers.get(f, ())):
                    edge = (
                        f"{g} reads {f} by path"
                        if how == _BY_PATH
                        else f"{g} imports {f}"
                    )
                    nxt.append((g, f"{edge}; {chain}"))
            frontier = nxt
    return found, answered
