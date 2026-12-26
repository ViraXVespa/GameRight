"""lint pysplit: a Python module read as top-level units.

A unit is one top-level statement plus the comment-only lines directly
above it (no blank line between). Units are the atoms a split plan
moves: their text is sliced verbatim by line range, so comments,
docstrings and formatting survive untouched.
"""
from __future__ import annotations

import ast
import builtins
import io
import tokenize
from dataclasses import dataclass, field
from pathlib import Path

BUILTINS = set(dir(builtins)) | {
    "__file__", "__name__", "__doc__", "__package__", "__spec__", "__loader__", "__builtins__",
}
DEF = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)


@dataclass
class Unit:
    key: str
    node: ast.stmt
    start: int  # first line, 1-based, leading comments included
    end: int  # last line, inclusive
    names: list[str]
    kind: str  # doc | future | import | all | main | code
    keys: list[str] = field(default_factory=list)


def comment_lines(src: str) -> set[int]:
    found: set[int] = set()
    try:
        for tok in tokenize.generate_tokens(io.StringIO(src).readline):
            if tok.type == tokenize.COMMENT and tok.line[: tok.start[1]].strip() == "":
                found.add(tok.start[0])
    except (tokenize.TokenError, IndentationError):
        pass
    return found


def target_names(t: ast.AST) -> list[str]:
    if isinstance(t, ast.Name):
        return [t.id]
    if isinstance(t, (ast.Tuple, ast.List)):
        return [n for e in t.elts for n in target_names(e)]
    if isinstance(t, ast.Starred):
        return target_names(t.value)
    return []


def bound_names(node: ast.stmt) -> list[str]:
    if isinstance(node, DEF):
        return [node.name]
    if isinstance(node, ast.Assign):
        return [n for t in node.targets for n in target_names(t)]
    if isinstance(node, (ast.AnnAssign, ast.AugAssign)):
        return target_names(node.target)
    if isinstance(node, (ast.Import, ast.ImportFrom)):
        return [(a.asname or a.name).split(".")[0] for a in node.names if a.name != "*"]
    if isinstance(node, (ast.For, ast.AsyncFor)):
        return target_names(node.target)
    if isinstance(node, (ast.With, ast.AsyncWith)):
        return [n for it in node.items if it.optional_vars is not None for n in target_names(it.optional_vars)]
    if isinstance(node, (ast.Try, ast.If, ast.While, ast.TryStar)):
        out: list[str] = []
        for sub in ast.walk(node):
            if isinstance(sub, DEF):
                out.append(sub.name)
            elif isinstance(sub, ast.Assign):
                out += [n for t in sub.targets for n in target_names(t)]
        return out
    return []


def is_main_guard(node: ast.stmt) -> bool:
    t = getattr(node, "test", None)
    return (
        isinstance(node, ast.If) and isinstance(t, ast.Compare)
        and isinstance(t.left, ast.Name) and t.left.id == "__name__"
        and len(t.comparators) == 1 and isinstance(t.comparators[0], ast.Constant)
        and t.comparators[0].value == "__main__"
    )


def loads(nodes) -> set[str]:
    """Every name read anywhere inside ``nodes`` (an over-approximation that only ever adds an import)."""
    out: set[str] = set()
    for n in nodes:
        for sub in ast.walk(n):
            if isinstance(sub, ast.Name) and isinstance(sub.ctx, ast.Load):
                out.add(sub.id)
            elif isinstance(sub, ast.Global):
                out.update(sub.names)
    return out


class Module:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.src = self.path.read_bytes().decode("utf-8")
        self.lines = self.src.splitlines(keepends=True)
        self.tree = ast.parse(self.src)
        self.comments = comment_lines(self.src)
        self.units: list[Unit] = []
        self._build()

    def text(self, a: int, b: int) -> str:
        return "".join(self.lines[a - 1 : b])

    def unit_text(self, u: Unit) -> str:
        return self.text(u.start, u.end)

    def size(self, u: Unit) -> int:
        return len(self.unit_text(u).encode("utf-8"))

    @staticmethod
    def node_start(node: ast.stmt) -> int:
        return min([node.lineno] + [d.lineno for d in getattr(node, "decorator_list", [])])

    def lead(self, ns: int, floor: int) -> int:
        s = ns
        while s - 1 > floor and (s - 1) in self.comments:
            s -= 1
        return s

    def _build(self) -> None:
        prev_end = 0
        for i, node in enumerate(self.tree.body):
            ns = self.node_start(node)
            s = self.lead(ns, prev_end)
            names = bound_names(node)
            if isinstance(node, ast.ImportFrom) and node.module == "__future__":
                kind = "future"
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                kind = "import"
            elif i == 0 and isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) \
                    and isinstance(node.value.value, str):
                kind = "doc"
            elif is_main_guard(node):
                kind = "main"
            elif "__all__" in names:
                kind = "all"
            else:
                kind = "code"
            key = "@doc" if kind == "doc" else (names[0] if names else f"@{ns}")
            u = Unit(key, node, s, node.end_lineno, names, kind)
            u.keys = [key] + [n for n in names if n != key]
            self.units.append(u)
            prev_end = node.end_lineno
        self.tail = self.text(prev_end + 1, len(self.lines)) if prev_end < len(self.lines) else ""
        seen: dict[str, int] = {}
        for u in self.units:
            if u.key in seen and u.kind != "import":
                u.key = f"{u.key}@{u.node.lineno}"
                u.keys[0] = u.key
            seen.setdefault(u.key, 1)

    def keymap(self) -> dict[str, Unit]:
        km: dict[str, Unit] = {}
        for u in self.units:
            if u.kind in ("import", "future"):
                continue
            for k in u.keys:
                km.setdefault(k, u)
        return km

    def top_names(self) -> dict[str, Unit]:
        out: dict[str, Unit] = {}
        for u in self.units:
            if u.kind in ("code", "all", "main"):
                for n in u.names:
                    out.setdefault(n, u)
        return out
