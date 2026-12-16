"""affectedmap — the import graph affected-test selection reads.

Split out of ``affected`` (issue #844): the tree's module names,
read off each Python file's place in the tree, its files'
imports, and the reverse import graph over them, so a changed
module can name the tests that reach it.
"""
from __future__ import annotations

import ast
import fnmatch
from pathlib import Path



_SKIP_DIRS = {".git", "__pycache__", "build", "dist", "node_modules", ".venv"}


def _walk(base: Path):
    import os

    for dirpath, dirnames, filenames in os.walk(base):
        yield Path(dirpath), dirnames, filenames

def module_name(root: Path, rel: str) -> str:
    """A Python file's module name, read off its place in the tree:
    the path under a ``src/`` segment when the tree uses a src
    layout, else the repo-relative path, dotted, ``__init__``
    naming its package."""
    parts = list(Path(rel).parts)
    if parts and parts[-1].endswith(".py"):
        parts[-1] = parts[-1][:-3]
    if "src" in parts:
        parts = parts[parts.index("src") + 1:]
    if parts and parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts)


def test_module(rel: str) -> str:
    """A test file's dotted module name, from its repo-relative path."""
    return ".".join(
        p[:-3] if p.endswith(".py") else p for p in Path(rel).parts
    )


def _imports_of(path: Path) -> set[str]:
    """The module names a Python file imports, read from its AST
    (a file that does not parse falls back to no imports — its own
    change still selects it directly when it is a test)."""
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="ignore"))
    except (OSError, SyntaxError, ValueError):
        return set()
    out: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                out.add(alias.name)
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                out.add(node.module)
                for alias in node.names:
                    out.add(f"{node.module}.{alias.name}")
    return out


def _import_graph(root: Path) -> dict[str, set[str]]:
    """module -> the tree modules that import it (reverse edges),
    over every Python file in the tree."""
    files: list[str] = []
    for dirpath, dirnames, filenames in _walk(root):
        dirnames[:] = [
            d for d in dirnames if d not in _SKIP_DIRS and not d.endswith(".egg-info")
        ]
        for name in filenames:
            if name.endswith(".py"):
                files.append((Path(dirpath) / name).relative_to(root).as_posix())
    by_module: dict[str, str] = {}
    for rel in files:
        by_module.setdefault(module_name(root, rel), rel)
    reverse: dict[str, set[str]] = {}
    for rel in files:
        importer = module_name(root, rel)
        for imported in _imports_of(root / rel):
            # An import names a tree module when it is one, or when
            # its parent chain reaches one (from pkg import sub).
            target = imported
            while target and target not in by_module:
                target = target.rpartition(".")[0]
            if target and target != importer:
                reverse.setdefault(target, set()).add(importer)
    return reverse


def _match(path: str, pattern: str) -> bool:
    if pattern.endswith("/"):
        return path.startswith(pattern)
    if "*" in pattern:
        return fnmatch.fnmatch(path, pattern)
    return path == pattern


