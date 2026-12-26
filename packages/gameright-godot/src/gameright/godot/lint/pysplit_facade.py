"""lint pysplit: the source facade, the path-stable wrapper, kit imports, cycles.

The facade ``x/__init__.py`` keeps the module docstring and re-exports
every public name, every ``__all__`` name, every name imported from or
read as an attribute of the module anywhere in the repo (tests and
monkeypatch targets included), plus the plan's ``exports``.
"""
from __future__ import annotations

import ast
import re
from pathlib import Path

from .pysplit_outline import tracked_files
from .pysplit_units import loads


def repo_uses(root: Path, module_name: str, own: Path, pkg: Path) -> tuple[set[str], list[str]]:
    uses: set[str] = set()
    star: list[str] = []
    attr = re.compile(r"\b%s\.([A-Za-z_]\w*)" % re.escape(module_name))
    for p in tracked_files(root):
        if p == own or pkg in p.parents or not p.is_file():
            continue
        try:
            txt = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        if module_name not in txt:
            continue
        if p.suffix != ".py":
            uses.update(attr.findall(txt))
            continue
        try:
            tree = ast.parse(txt)
        except SyntaxError:
            uses.update(attr.findall(txt))
            continue
        aliases: set[str] = set()
        for n in ast.walk(tree):
            if isinstance(n, ast.ImportFrom):
                tail = (n.module or "").split(".")[-1]
                for a in n.names:
                    if a.name == "*" and tail == module_name:
                        star.append(p.name)
                    elif tail == module_name and a.name != "*":
                        uses.add(a.name)
                    elif a.name == module_name:
                        aliases.add(a.asname or a.name)
            elif isinstance(n, ast.Import):
                for a in n.names:
                    if a.name.split(".")[-1] == module_name:
                        aliases.add(a.asname or a.name.split(".")[0] if a.asname else module_name)
        for n in ast.walk(tree):
            if isinstance(n, ast.Attribute):
                b = n.value
                if (isinstance(b, ast.Name) and (b.id == module_name or b.id in aliases)) or \
                        (isinstance(b, ast.Attribute) and b.attr == module_name):
                    uses.add(n.attr)
            elif isinstance(n, ast.Constant) and isinstance(n.value, str):
                uses.update(re.findall(r"(?:^|\.)%s\.([A-Za-z_]\w*)$" % re.escape(module_name), n.value))
            elif isinstance(n, ast.Call) and len(n.args) >= 2 and isinstance(n.args[1], ast.Constant) \
                    and isinstance(n.args[1].value, str):
                fn = n.func
                fname = fn.attr if isinstance(fn, ast.Attribute) else getattr(fn, "id", "")
                a0 = n.args[0]
                if fname in ("setattr", "getattr", "delattr") and (
                        (isinstance(a0, ast.Name) and (a0.id == module_name or a0.id in aliases))
                        or (isinstance(a0, ast.Attribute) and a0.attr == module_name)):
                    uses.add(n.args[1].value)
    return uses, star


def build_facade(sp, segs, nodes, name_home, imports, import_names, futures, itext) -> str:
    m = sp.m
    parts = [m.unit_text(u) for u in m.units if u.kind == "doc"]
    parts += [m.unit_text(u) for u in futures]
    defined = {n: h for n, h in name_home.items()}
    all_names = []
    for u in m.units:
        if u.kind == "all" and isinstance(u.node, ast.Assign) and isinstance(u.node.value, (ast.List, ast.Tuple)):
            all_names += [e.value for e in u.node.value.elts if isinstance(e, ast.Constant)]
    uses, star = repo_uses(sp.root, sp.module_name, sp.f, sp.f.parent / sp.module_name)
    if star:
        sp.notes.append("star-imports of this module in: " + ", ".join(sorted(set(star))))
    exports = set(sp.plan.get("exports") or [])
    export = {n for n, h in defined.items() if not n.startswith("_") or n in all_names or n in uses or n in exports}
    export |= {n for n in exports if n in defined}
    for n in sorted(exports - set(defined)):
        sp.notes.append(f"exports names {n!r}, which the module does not define at top level")
    fac_nodes = nodes["@facade"]
    used = loads(fac_nodes)
    reexport_imports = {n for n in uses if n not in defined and n in import_names}
    parts += [itext(u) for u in imports if not u.names or set(u.names) & (used | reexport_imports)]
    for n in sorted(reexport_imports):
        export.add(n)
    by_home: dict[str, set[str]] = {}
    for n in export | used:
        home = defined.get(n)
        if home is None:
            continue  # an imported name: its own import line, kept above, re-exports it
        if home in (None, "@facade", "@main"):
            continue
        if n in export or n in used:
            by_home.setdefault(home, set()).add(n)
    for p in sp.pieces:
        if p not in by_home:
            sp.notes.append(f"the facade imports nothing from piece {p}; add an export if it has import-time side effects")
    for home in sorted(by_home):
        names = sorted(by_home[home])
        if len(names) == 1:
            parts.append(f"from .{home} import {names[0]}  # noqa: F401\n")
        else:
            parts.append(f"from .{home} import (\n" + "".join(f"    {n},  # noqa: F401\n" for n in names) + ")\n")
    body = "\n\n\n".join(t.strip("\n") for _, t in sorted(segs["@facade"], key=lambda x: x[0]))
    text = "".join(parts)
    if body:
        text += "\n\n" + body + "\n"
    return text


def wrapper_text(module_name: str) -> str:
    return (
        f'"""Path-stable entry for {module_name}: the module is split into the package\n'
        f"{module_name}/ beside this file; a reader that loads this file by path sees the\n"
        'same module surface as before.\n"""\n'
        "import sys\nfrom pathlib import Path\n\n"
        "_HERE = str(Path(__file__).resolve().parent)\n"
        "if _HERE not in sys.path:\n    sys.path.insert(0, _HERE)\n\n"
        f"import {module_name} as _pkg  # noqa: E402\n\n"
        "for _name in dir(_pkg):\n    if not _name.startswith(\"__\"):\n"
        "        globals()[_name] = getattr(_pkg, _name)\n\n"
        'if hasattr(_pkg, "main") and __name__ == "__main__":\n    sys.exit(main())\n'
    )


def add_kit_import(content: str, kit: str) -> str:
    line = f"from {kit} import *  # noqa: F401,F403\n"
    if line in content:
        return content
    try:
        tree = ast.parse(content)
    except SyntaxError:
        return line + content
    idx = 0
    for n in tree.body:
        if isinstance(n, ast.Expr) and isinstance(getattr(n, "value", None), ast.Constant) and isinstance(n.value.value, str):
            idx = max(idx, n.end_lineno)
        elif isinstance(n, ast.ImportFrom) and n.module == "__future__":
            idx = max(idx, n.end_lineno)
        else:
            break
    lines = content.splitlines(keepends=True)
    rest = "".join(lines[idx:])
    return "".join(lines[:idx]) + line + ("\n" if rest.strip() else "") + rest


def find_cycles(graph: dict[str, list[str]]) -> list[list[str]]:
    cycles, state, stack = [], {}, []

    def dfs(n):
        state[n] = 1
        stack.append(n)
        for k in graph.get(n, []):
            if state.get(k) == 1:
                cycles.append(stack[stack.index(k):] + [k])
            elif state.get(k, 0) == 0:
                dfs(k)
        stack.pop()
        state[n] = 2

    for n in list(graph):
        if state.get(n, 0) == 0:
            dfs(n)
    return cycles
