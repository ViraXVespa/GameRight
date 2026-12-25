from __future__ import annotations
import ast
import re
from pathlib import Path
from ..affectedmap import module_name


# The repeated-block read's defaults: the dupes gate's own
# (godot_qa.dupes DEFAULT_MIN_BLOCK / DEFAULT_GATE_SCORE), kept
# as literals because the kit cannot be imported from this
# package — the same deliberate mirror gameright.godot.prove
# keeps for those constants, named at its site as here.
MIN_BLOCK = 8


GATE_SCORE = 12


_SKIP_DIRS = {".git", "__pycache__", "build", "dist", "node_modules", ".venv"}


_HANDLER_RE = re.compile(r"^([A-Za-z_][\w.]*):([\w.]+)$")


_ENTRY_RE = re.compile(r"""["']([A-Za-z_][\w.]*):([\w.]+)["']""")


_TEST_PREFIX = "test_"


_TEST_SUFFIX = "_test.py"


def _is_test_module(rel: str) -> bool:
    """A collected test module: a runner's root, never a judged unit."""
    name = Path(rel).name
    return (
        name.startswith(_TEST_PREFIX)
        or name.endswith(_TEST_SUFFIX)
        or name == "conftest.py"
    )


def _is_test_path(rel: str) -> bool:
    """Any file standing in a tests directory (support modules included)."""
    return "tests" in Path(rel).parts or _is_test_module(rel)


class _Module:
    """One module's read: the names the unit rule is made of."""

    def __init__(self, name: str, rel: str) -> None:
        self.name = name
        self.rel = rel
        self.defs: set[str] = set()
        self.functions: list[tuple[str, int, int]] = []  # (name, lineno, span)
        self.from_imports: dict[str, set[str]] = {}
        self.imports: set[str] = set()
        self.all: set[str] | None = None
        self.strings: list[str] = []
        self.main_guard = False
        self.lines = 0


def _package_parts(name: str, rel: str) -> list[str]:
    """The package a module's relative imports resolve against."""
    parts = name.split(".") if name else []
    if Path(rel).name == "__init__.py":
        return parts
    return parts[:-1]


def _resolve_relative(pkg: list[str], module: str | None, level: int) -> str:
    if level == 0:
        return module or ""
    base = pkg[: len(pkg) - level + 1] if level <= len(pkg) else []
    return ".".join(base + ([module] if module else []))


def _read_module(root: Path, rel: str) -> _Module:
    mod = _Module(module_name(root, rel), rel)
    try:
        text = (root / rel).read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return mod
    mod.lines = text.count("\n") + (1 if text and not text.endswith("\n") else 0)
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return mod
    pkg = _package_parts(mod.name, rel)
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            mod.defs.add(node.name)
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    mod.defs.add(target.id)
                    if target.id == "__all__" and isinstance(
                        node.value, (ast.List, ast.Tuple)
                    ):
                        mod.all = {
                            elt.value
                            for elt in node.value.elts
                            if isinstance(elt, ast.Constant)
                            and isinstance(elt.value, str)
                        }
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            mod.defs.add(node.target.id)
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            span = (node.end_lineno or node.lineno) - node.lineno + 1
            mod.functions.append((node.name, node.lineno, span))
        elif isinstance(node, ast.ImportFrom):
            src = _resolve_relative(pkg, node.module, node.level)
            if src:
                mod.from_imports.setdefault(src, set()).update(
                    alias.name for alias in node.names
                )
        elif isinstance(node, ast.Import):
            mod.imports.update(alias.name for alias in node.names)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            mod.strings.append(node.value)
        elif isinstance(node, ast.If) and _is_main_guard(node):
            mod.main_guard = True
    return mod


def _is_main_guard(node: ast.If) -> bool:
    test = node.test
    if not isinstance(test, ast.Compare) or len(test.ops) != 1:
        return False
    if not isinstance(test.ops[0], ast.Eq):
        return False
    sides = [test.left, *test.comparators]
    names = {
        side.id for side in sides if isinstance(side, ast.Name)
    }
    values = {
        side.value for side in sides if isinstance(side, ast.Constant)
    }
    return "__name__" in names and "__main__" in values


def _tree_modules(root: Path, roots: list[str]) -> dict[str, _Module]:
    """Every Python module under the tree's code roots, by name."""
    modules: dict[str, _Module] = {}
    for rel_root in roots:
        base = root / rel_root
        if not base.is_dir():
            continue
        for dirpath, dirnames, filenames in _walk(base):
            dirnames[:] = [
                d
                for d in dirnames
                if d not in _SKIP_DIRS and not d.endswith(".egg-info")
            ]
            for filename in sorted(filenames):
                if not filename.endswith(".py"):
                    continue
                rel = (Path(dirpath) / filename).relative_to(root).as_posix()
                mod = _read_module(root, rel)
                modules.setdefault(mod.name, mod)
    return modules


def _walk(base: Path):
    import os

    yield from os.walk(base)


def _resolve_in_tree(names: set[str], dotted: str) -> str | None:
    """The tree module a dotted name denotes, walking up parents."""
    target = dotted
    while target and target not in names:
        target = target.rpartition(".")[0]
    return target or None
