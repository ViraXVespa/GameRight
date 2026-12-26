"""lint pysplit --plan: assign units, then render every piece mechanically.

Plan (JSON, the prototype's format): {"file", "kind": "source"|"test",
"pieces": {stem: [unit keys]}, "facade": [keys kept in place],
"exports": [extra facade re-exports], "kit", "kit_names",
"classes": {Cls: {"keep_in", "mixins": {Mixin: {"piece", "methods"}}}},
"wrapper": true for a path-invoked script, "headers", "piece_docs"}.
Keys are the names ``--outline`` prints; unnamed statements use @<line>.
"""
from __future__ import annotations

import ast
import json
import re
from pathlib import Path

from .pysplit_classes import read_classes, rebuild_class
from .pysplit_facade import add_kit_import, wrapper_text
from .pysplit_units import BUILTINS, Module, loads

SPECIAL = ("@facade", "@kit", "@main")


def load_plan(plan_path: Path, root: Path):
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    f = Path(plan["file"])
    return plan, (f if f.is_absolute() else root / f)


def assign_units(m: Module, plan: dict, kind: str, problems: list[str]):
    pieces = {k: list(v) for k, v in (plan.get("pieces") or {}).items()}
    for p in pieces:
        if not re.fullmatch(r"[A-Za-z_]\w*", p) or p in ("__init__", "__main__"):
            problems.append(f"piece name {p!r} is not a plain module name")
    km = m.keymap()
    assign: dict[int, str] = {}

    def put(k, dest, label):
        if k not in km:
            problems.append(f"plan names unknown key {k!r} for {label}")
            return
        u = km[k]
        if u.kind == "doc":
            problems.append(f"key {k!r} is the module docstring; it is placed automatically")
            return
        if id(u) in assign and assign[id(u)] != dest:
            problems.append(f"unit {u.key} assigned twice ({assign[id(u)]}, {dest})")
        assign[id(u)] = dest

    for p, keys in pieces.items():
        for k in keys:
            put(k, p, f"piece {p}")
    for k in plan.get("facade") or []:
        put(k, "@facade", "the facade")
    kit = plan.get("kit")
    if kit and kind != "test":
        problems.append("kit is for kind test only")
    if kit:
        for k in plan.get("kit_names") or []:
            put(k, "@kit", f"kit {kit}")
    classes = read_classes(plan, km, assign, pieces, problems)
    for u in m.units:
        if u.kind in ("code", "main", "all") and id(u) not in assign:
            if u.kind == "all":
                assign[id(u)] = "@facade"
            elif u.kind == "main" and kind == "source":
                assign[id(u)] = "@main"
            else:
                problems.append(f"unassigned unit {u.key} (L{u.node.lineno}); name it in a piece, the facade or the kit")
                assign[id(u)] = "@facade"
    return pieces, assign, classes, kit


def fix_relative(text: str) -> str:
    """Relative imports gain one dot: the module moved one folder down."""
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return text
    lines = text.splitlines(keepends=True)
    for sub in ast.walk(tree):
        if isinstance(sub, ast.ImportFrom) and sub.level >= 1:
            i = sub.lineno - 1
            lines[i] = re.sub(r"^(\s*from\s+)(\.)", lambda mm: mm.group(1) + "." + mm.group(2), lines[i], count=1)
    return "".join(lines)


class Split:
    def __init__(self, plan: dict, f: Path, root: Path):
        self.plan, self.f, self.root = plan, f, root
        self.kind = plan.get("kind", "source")
        self.problems: list[str] = []
        self.notes: list[str] = []
        self.m = Module(f)
        self.is_pkg_init = f.name == "__init__.py"
        self.module_name = f.parent.name if self.is_pkg_init else f.stem
        self.deeper = self.kind == "source" and not self.is_pkg_init
        if "wrapper" in plan:
            self.wrapper = bool(plan["wrapper"])
        else:
            parts = f.relative_to(root).parts[:-1] if f.is_relative_to(root) else ()
            self.wrapper = self.kind == "source" and bool({"tools", "benchmarks"} & set(parts))

    def build(self) -> dict[Path, str | None]:
        """-> {path: content}; None means delete."""
        m, kind = self.m, self.kind
        pieces, assign, classes, kit = assign_units(m, self.plan, kind, self.problems)
        self.pieces, self.kit = pieces, kit
        dests = list(pieces) + list(SPECIAL)
        segs: dict[str, list] = {d: [] for d in dests}
        nodes: dict[str, list] = {d: [] for d in dests}
        mixin_home: dict[str, str] = {}
        order = 0
        for u in m.units:
            if u.kind not in ("code", "all", "main"):
                continue
            order += 1
            d = assign[id(u)]
            cname = u.node.name if isinstance(u.node, ast.ClassDef) else None
            if cname in classes:
                ci = classes[cname]
                kept, kept_nodes, mtexts = rebuild_class(m, u, ci, self.problems)
                segs[d].append((order, kept))
                nodes[d] += kept_nodes
                for mx, (text, mnodes) in mtexts.items():
                    p = ci["mixins"][mx]["piece"]
                    segs[p].append((order, text))
                    nodes[p] += mnodes
                    mixin_home[mx] = ci["home"]
                continue
            text = m.unit_text(u)
            segs[d].append((order, fix_relative(text) if self.deeper else text))
            nodes[d].append(u.node)
        if m.tail.strip():
            last = [u for u in m.units if u.kind in ("code", "all", "main")]
            if last:
                segs[assign[id(last[-1])]].append((order + 1, m.tail.strip("\n") + "\n"))

        name_home: dict[str, str] = {}
        for u in m.units:
            if u.kind in ("code", "all", "main"):
                for n in u.names:
                    name_home.setdefault(n, assign[id(u)])
        for cname, ci in classes.items():
            for mx, mxp in ci["mixins"].items():
                name_home[mx] = mxp["piece"]
        imports = [u for u in m.units if u.kind == "import"]
        import_names = {n for u in imports for n in u.names}
        futures = [u for u in m.units if u.kind == "future"]

        def itext(u):
            t = m.unit_text(u)
            return fix_relative(t) if self.deeper else t

        def render(dest: str) -> str:
            body = "\n\n\n".join(t.strip("\n") for _, t in sorted(segs[dest], key=lambda x: x[0]))
            used = loads(nodes[dest])
            parts: list[str] = []
            hdr = (self.plan.get("headers") or {}).get(dest)
            doc = (self.plan.get("piece_docs") or {}).get(dest)
            if hdr:
                parts.append(hdr.rstrip("\n") + "\n")
            if doc:
                parts.append(f'"""{doc}"""\n')
            parts += [m.unit_text(u) for u in futures]
            parts += [itext(u) for u in imports if not u.names or set(u.names) & used]
            sib: dict[str, list[str]] = {}
            for n in sorted(used - import_names - BUILTINS):
                home = name_home.get(n)
                if home is None or home == dest:
                    continue
                sib.setdefault(home, []).append(n)
            for mx, home in mixin_home.items():
                if home == dest and mx not in sib.get(name_home[mx], []):
                    sib.setdefault(name_home[mx], []).append(mx)
            for home, names in sib.items():
                if home == "@facade" and kind == "source":
                    self.problems.append(f"{dest} uses {', '.join(names)}, kept in the facade; pieces must not import their facade")
                    continue
                if home == "@main":
                    continue
                if kind == "source":
                    parts.append(f"from .{home} import {', '.join(sorted(names))}\n")
                elif not (home == "@kit" and dest != "@kit"):
                    target = self.f.stem if home == "@facade" else (kit if home == "@kit" else home)
                    parts.append(f"from {target} import {', '.join(sorted(names))}\n")
            head = "".join(parts)
            return head + ("\n\n" if head and body else "") + body + ("\n" if body else "")

        files: dict[Path, str | None] = {}
        pkg = self.f.parent / self.module_name if kind == "source" else self.f.parent
        for p in pieces:
            files[pkg / f"{p}.py"] = render(p)
        if kind == "test" and kit:
            files[pkg / f"{kit}.py"] = render("@kit")
            for p in list(pieces) + (["@facade"] if segs["@facade"] else []):
                path = self.f if p == "@facade" else pkg / f"{p}.py"
                files[path] = add_kit_import(files.get(path, render("@facade")), kit)
        if kind == "source":
            files[pkg / "__init__.py"] = self.facade(segs, nodes, name_home, imports, import_names, futures, itext)
            if segs["@main"]:
                files[pkg / "__main__.py"] = render("@main")
            if self.wrapper:
                files[self.f] = wrapper_text(self.module_name)
        elif segs["@facade"]:
            files.setdefault(self.f, render("@facade"))
        else:
            files[self.f] = None
        self.cycles(files, pkg)
        return files
