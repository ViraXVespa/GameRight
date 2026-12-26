"""Python side of the unused chunk view: definitions no other line names.

A function or class defined in a chunk's .py file is a row when its name
appears nowhere else in the tree's Python, GDScript, scene or config text
(outside its own definition line). Names starting with an underscore that
are dunders, and definitions decorated as fixtures, overrides or
registered entry points, are left alone: a decorator usually means
something calls them by registration.
"""
from __future__ import annotations

import ast
import re
from collections import Counter
from pathlib import Path

SKIP_DIRS = {"_logs", ".git", "__pycache__", ".venv", "venv", "node_modules", "build", "dist", ".godot"}
TEXT_SUFFIXES = {".py", ".gd", ".tscn", ".tres", ".cfg", ".toml", ".json", ".md", ".txt", ".yaml", ".yml", ".godot"}
WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def _files(root: Path, suffixes: set[str]) -> list[Path]:
    out = []
    for p in root.rglob("*"):
        if p.suffix in suffixes and p.is_file() and not (SKIP_DIRS & set(p.relative_to(root).parts)):
            out.append(p)
    return sorted(out)


def _defs(path: Path) -> list[tuple[str, int, bool]]:
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
    except SyntaxError:
        return []
    found = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            name = node.name
            if name.startswith("__") and name.endswith("__"):
                continue
            if name.startswith("test_") or name in ("setUp", "tearDown", "setUpClass", "tearDownClass"):
                continue
            found.append((name, node.lineno, bool(node.decorator_list)))
    return found


def python_rows(root: Path, in_chunk) -> tuple[list[str], dict[str, list[dict]]]:
    """(chunk .py files, rows by kind) for the Python files the chunk holds."""
    py = _files(root, {".py"})
    files = [p.relative_to(root).as_posix() for p in py if in_chunk(p.relative_to(root).as_posix())]
    if not files:
        return [], {}
    counts: Counter = Counter()
    for p in _files(root, TEXT_SUFFIXES):
        counts.update(WORD.findall(p.read_text(encoding="utf-8", errors="replace")))
    rows: dict[str, list[dict]] = {}
    wanted = set(files)
    for p in py:
        rel = p.relative_to(root).as_posix()
        if rel not in wanted or p.name.startswith("test_") or "tests" in p.relative_to(root).parts:
            continue  # test cases are run by the test runner, never named
        lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
        for name, line, decorated in _defs(p):
            own = WORD.findall(lines[line - 1]).count(name) if line - 1 < len(lines) else 1
            uses = counts[name] - own
            if uses > 0:
                continue
            kind = "py_decorated" if decorated else "py_unused"
            why = "decorated: likely called by registration" if decorated else "no other mention of the name in the tree"
            rows.setdefault(kind, []).append({"rel": rel, "line": line, "name": name, "why": why, "keep": why})
    return files, rows
