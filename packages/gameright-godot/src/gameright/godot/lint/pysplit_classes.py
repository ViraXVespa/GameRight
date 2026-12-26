"""lint pysplit: splitting one class's methods into mixin classes.

The class statement stays in its home piece with the moved methods cut
out and the mixin names added to its bases. Mixins go *before* the
existing bases, so a setup mixin placed before ``unittest.TestCase``
wins over ``TestCase.setUp``. Each mixin is a new class holding the
moved methods' verbatim text.
"""
from __future__ import annotations

import ast
import re

from .pysplit_units import DEF, Module, Unit


def method_spans(m: Module, cls: ast.ClassDef, moved: set[str]) -> dict[str, tuple[int, int]]:
    spans = {}
    body = cls.body
    for i, st in enumerate(body):
        if isinstance(st, DEF) and st.name in moved:
            floor = body[i - 1].end_lineno if i > 0 else cls.lineno
            spans[st.name] = (m.lead(m.node_start(st), floor), st.end_lineno)
    return spans


def add_bases(text: str, mixins: list[str], problems: list[str], cname: str) -> str:
    try:
        c = ast.parse(text).body[0]
    except (SyntaxError, IndexError) as exc:
        problems.append(f"classes: cannot re-read {cname} after moving methods: {exc}")
        return text
    if not isinstance(c, ast.ClassDef):
        problems.append(f"classes: {cname} did not re-read as a class")
        return text
    lines = text.splitlines(keepends=True)
    if c.bases or c.keywords:
        first = (c.bases or c.keywords)[0]
        i = first.lineno - 1
        col = first.col_offset
        lines[i] = lines[i][:col] + ", ".join(mixins) + ", " + lines[i][col:]
        return "".join(lines)
    src = "".join(lines)
    mm = re.search(r"class\s+%s\s*" % re.escape(cname), src)
    pos = mm.end()
    if src[pos] == "(":
        return src[: pos + 1] + ", ".join(mixins) + src[pos + 1 :]
    return src[:pos] + "(" + ", ".join(mixins) + ")" + src[pos:]


def rebuild_class(m: Module, u: Unit, ci: dict, problems: list[str]):
    """-> (kept class text, kept nodes, {mixin: (text, nodes)})."""
    cls: ast.ClassDef = u.node
    moved: dict[str, str] = ci["moved"]
    spans = method_spans(m, cls, set(moved))
    removed: set[int] = set()
    for a, b in spans.values():
        removed.update(range(a, b + 1))
    kept = "".join(m.lines[x - 1] for x in range(u.start, u.end + 1) if x not in removed)
    kept = re.sub(r"\n{4,}", "\n\n\n", kept)
    mixins = list(ci["mixins"])
    kept = add_bases(kept, mixins, problems, cls.name)
    kept_nodes = [st for st in cls.body if not (isinstance(st, DEF) and st.name in moved)]
    kept_nodes += list(cls.decorator_list) + list(cls.bases)
    out = {}
    for mx in mixins:
        names = sorted((n for n, owner in moved.items() if owner == mx), key=lambda n: spans[n][0])
        chunks = ["".join(m.lines[spans[n][0] - 1 : spans[n][1]]).rstrip("\n") for n in names]
        out[mx] = (f"class {mx}:\n" + "\n\n".join(chunks) + "\n", [ci["methods"][n] for n in names])
    return kept, kept_nodes, out


def read_classes(plan: dict, keymap: dict, assign: dict, pieces: dict, problems: list[str]) -> dict:
    infos = {}
    for cname, cplan in (plan.get("classes") or {}).items():
        u = keymap.get(cname)
        if u is None or not isinstance(u.node, ast.ClassDef):
            problems.append(f"classes: {cname!r} is not a top-level class")
            continue
        home = cplan.get("keep_in") or assign.get(id(u))
        if home not in pieces:
            problems.append(f"classes: {cname} must stay in a declared piece (keep_in)")
            continue
        assign[id(u)] = home
        methods = {st.name: st for st in u.node.body if isinstance(st, DEF)}
        moved: dict[str, str] = {}
        mixins = cplan.get("mixins") or {}
        for mx, mxp in mixins.items():
            if mxp.get("piece") not in pieces:
                problems.append(f"classes: mixin {mx} piece {mxp.get('piece')!r} is not a declared piece")
            for meth in mxp.get("methods", []):
                if meth not in methods:
                    problems.append(f"classes: {cname} has no method {meth}")
                elif meth in moved:
                    problems.append(f"classes: {cname}.{meth} assigned to two mixins")
                moved[meth] = mx
        infos[cname] = dict(unit=u, home=home, mixins=mixins, moved=moved, methods=methods)
    return infos
