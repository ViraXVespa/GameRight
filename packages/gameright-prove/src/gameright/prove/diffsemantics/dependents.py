from __future__ import annotations
import ast
import functools
import json
import posixpath
import re
from dataclasses import dataclass, field
from pathlib import Path
from gameright.core.found import Found, _git, _missing_root
from .diffmodel import _Diff
from .scope import _DiffProblem, _in_scope


def _load_diff(root: Path, range_spec: str | None, check: str) -> _Diff | Found:
    """The change set for a check, or its plain-words refusal."""
    if not root.is_dir():
        return _missing_root(root, "a change set")
    code, _, _ = _git(root, "rev-parse", "--git-dir")
    if code != 0:
        return Found(
            lines=[
                f"{root} is not a git working tree.",
                f"{check} reads the change set from git; pass --root "
                "with a repo checkout.",
            ],
            status="FAIL",
            fields={"error": "not-a-git-tree", "findings": 0},
        )
    try:
        return _Diff(root, range_spec)
    except _DiffProblem as problem:
        return Found(
            lines=[str(problem)],
            status="FAIL",
            fields={"error": "diff-unreadable", "findings": 0},
        )


def _module_stems(diff: _Diff) -> dict[str, str]:
    """Module stem -> path for every .py file in the new tree."""
    out: dict[str, str] = {}
    for path in diff.files:
        if path.endswith(".py"):
            out.setdefault(Path(path).stem, path)
    return out


def _dependents(diff: _Diff, owner: str) -> set[str]:
    """Surviving files that name `owner`: by its path, by an
    import of its module, or — in a doc — by its ``stem.py`` or,
    for an underscore stem distinctive enough to be a name and
    not a word, the stem itself. The demo's reference graph,
    reduced to the namings a general tree makes."""
    stem = Path(owner).stem
    out: set[str] = set()
    for path in diff.files:
        if path == owner or not _in_scope(path):
            continue
        text = diff.new_text(path) or ""
        if not text:
            continue
        if owner in text or f"{stem}.py" in text:
            out.add(path)
        elif path.endswith(".py") and re.search(
            rf"^\s*(?:import\s+[\w.]*\b{re.escape(stem)}\b"
            rf"|from\s+[\w.]*\b{re.escape(stem)}\s+import\b)",
            text,
            re.M,
        ):
            out.add(path)
        elif (
            path.endswith(".md")
            and "_" in stem
            and re.search(rf"\b{re.escape(stem)}\b", text)
        ):
            out.add(path)
    return out


@functools.lru_cache(maxsize=64)
def _doc_spans(src: str) -> tuple:
    """(first, last) line spans of the docstrings in a .py source."""
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return ()
    out = []
    for node in ast.walk(tree):
        if isinstance(
            node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
        ) and node.body:
            first = node.body[0]
            if (
                isinstance(first, ast.Expr)
                and isinstance(getattr(first, "value", None), ast.Constant)
                and isinstance(first.value.value, str)
            ):
                out.append((first.lineno, first.end_lineno or first.lineno))
    return tuple(out)


def _is_prose(change_path: str, line_no: int, line: str, new_src: str) -> bool:
    """An added line is prose: a comment, or inside a docstring of
    the new file (the demo's test, ast spans and all)."""
    if line.strip().startswith("#"):
        return True
    if not change_path.endswith(".py"):
        return False
    return any(a <= line_no <= b for a, b in _doc_spans(new_src))


_PY_DEF = re.compile(r"^\s*def\s+(\w+)\s*\(", re.M)


_GD_DEF = re.compile(r"^\s*(?:static\s+)?func\s+(\w+)\s*\(", re.M)


_FLAG = re.compile(r"add_argument\(\s*[\"'](--[\w-]+)")


_SKIP_DEFS = ("main", "selftest")


_GONE_LABELS = {
    "path": "removed path",
    "flag": "removed flag",
    "def": "removed function",
    "key": "removed data key",
}


def _resolves_beside(
    files: set[str], folders: set[str], mention_file: str, symbol: str
) -> bool:
    """Whether `symbol`, read as a path relative to the folder of
    `mention_file`, names a file or folder in the new tree. A
    relative link to a moved file is not a naming of the old path."""
    folder = posixpath.dirname(mention_file)
    target = posixpath.normpath(posixpath.join(folder, symbol))
    if target in (".", "..") or target.startswith("../"):
        return False
    return target in files or target.rstrip("/") in folders


def _folders(files: set[str]) -> set[str]:
    """Every folder of the new tree, from its file paths."""
    out: set[str] = set()
    for f in files:
        parts = f.split("/")[:-1]
        for i in range(1, len(parts) + 1):
            out.add("/".join(parts[:i]))
    return out


@dataclass
class _Gone:
    what: str
    symbol: str
    owner: str
    ctx: tuple = ()  # flag: a hit line must also name one of these


def _json_keys(src: str) -> set[str]:
    try:
        data = json.loads(src)
    except ValueError:
        return set()
    out: set[str] = set()
    if isinstance(data, dict):
        for key, value in data.items():
            out.add(key)
            if isinstance(value, dict):
                out |= set(value)
    return {key for key in out if len(key) >= 4}


def _head_defs(diff: _Diff, rx: re.Pattern, ext: str) -> set[str]:
    """Function names the new tree still defines in any `ext`
    file: a def that moved is not removed."""
    out: set[str] = set()
    for path in diff.files:
        if path.endswith(ext) and _in_scope(path):
            out |= set(rx.findall(diff.new_text(path) or ""))
    return out
