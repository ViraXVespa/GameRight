from __future__ import annotations
import ast
import re
from pathlib import Path
from .walk import GATED_KWARGS, GATED_NAMES, _bindings, _dotted, _label


def check_source(source: str, name: str, floor: tuple[int, int]) -> list[str]:
    """The floor problems in one file's source (empty = floor-clean)."""
    label = _label(floor)
    try:
        tree = ast.parse(source, filename=name, feature_version=floor)
    except SyntaxError as e:
        return [f"{name}:{e.lineno or 0}: syntax the {label} grammar "
                f"rejects ({e.msg}) — newer than the floor, Python {label}"]
    problems: list[str] = []
    bindings = _bindings(tree)
    named: set[str] = set()

    def flag(dotted: str, lineno: int) -> None:
        # Only a name added AFTER the floor is a violation:
        # the catalogue names every post-floor addition, and
        # a name the floor itself carries is the floor's own
        # stdlib. (The replaced tool's fixed floor stood
        # below every entry, so its table never had to say
        # this; the generic check judges any declared floor.)
        added = tuple(int(p) for p in GATED_NAMES[dotted].split("."))
        if added <= floor or dotted in named:
            return
        named.add(dotted)
        problems.append(f"{name}:{lineno}: {dotted} needs Python "
                        f"{GATED_NAMES[dotted]}; the floor is {label}")

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:  # importing a gated name fails itself
                if a.name in GATED_NAMES:
                    flag(a.name, node.lineno)
        elif isinstance(node, ast.ImportFrom):
            if node.module and not node.level:
                for a in node.names:
                    target = f"{node.module}.{a.name}"
                    if target in GATED_NAMES:
                        flag(target, node.lineno)
        elif isinstance(node, ast.Attribute):
            dotted = _dotted(node, bindings)
            if dotted in GATED_NAMES:
                flag(dotted, node.lineno)
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
            dotted = bindings.get(node.id)
            if dotted in GATED_NAMES:
                flag(dotted, node.lineno)
        elif isinstance(node, ast.Call):
            func = node.func
            method = func.attr if isinstance(func, ast.Attribute) else \
                func.id if isinstance(func, ast.Name) else None
            if method:
                for kw in node.keywords:
                    hit = GATED_KWARGS.get((method, kw.arg or ""))
                    if hit:
                        owner, version = hit
                        added = tuple(int(p) for p in version.split("."))
                        if added <= floor:
                            continue
                        problems.append(
                            f"{name}:{node.lineno}: {owner}({kw.arg}=...) "
                            f"needs Python {version}; the floor is {label}")
    return problems


_PY_VERSION_LINE = re.compile(r"python-version:\s*(.+)")


_VERSION_TOKEN = re.compile(r"(\d+)\.(\d+)")


_GODOT_PIN = re.compile(
    r"(?:GODOT_VERSION|godot[-_ ]version)[\"']?\s*[:=]\s*[\"']?(\d+)\.(\d+)"
    r"|(?:godot-|Godot_v)(\d+)\.(\d+)",
    re.IGNORECASE,
)


def _nearest_floor(path: Path, floors: dict[Path, tuple[int, int]]) -> tuple[int, int] | None:
    """The floor declared by the nearest ancestor directory
    of ``path`` standing in ``floors`` (keyed by directory)."""
    current = path.parent
    while True:
        if current in floors:
            return floors[current]
        if current.parent == current:
            return None
        current = current.parent
