from __future__ import annotations
import ast
import re


_FUNC_START = re.compile(r"^(static\s+)?func\s+(\w+)\s*\(")


def func_starts(text: str) -> list[tuple[str, int]]:
    """[(name, 1-based line)] for column-0 func / static func (the demo's gd_lib.func_starts)."""
    out: list[tuple[str, int]] = []
    for i, line in enumerate(text.splitlines(True), 1):
        m = _FUNC_START.match(line)
        if m:
            out.append((m.group(2), i))
    return out


KINDS = ("exact", "shape", "near", "block", "nblock", "run", "clone")


IDENT = re.compile(r"\b[A-Za-z_]\w*\b")


LOCAL = re.compile(r"^\s*(?:var|for)\s+(\w+)")


TRIVIAL = re.compile(r"^(pass|return|return null|return false|return true|else:|\)|\]|\})$")


# Module header: imports / preloads and the tools/lib bootstrap every runner module repeats by contract (it is what
# makes the shared libs importable, so it cannot itself be shared).
HEADER = re.compile(r"^(const |@|extends |class_name |import |from |static var |var \w+(:\s*\w+)?\s*(:=|=)\s*preload"
                    r"|sys\.path\.insert\(|_[A-Z]+ = Path\(__file__\)|\"\"\"$)")


def strip_comment(line: str) -> str:
    q = ""
    for i, ch in enumerate(line):
        if q:
            if ch == q and line[i - 1] != "\\":
                q = ""
        elif ch in "\"'":
            q = ch
        elif ch == "#":
            return line[:i].rstrip()
    return line.rstrip()


STR = re.compile(r'"(?:[^"\\]|\\.)*"|\'(?:[^\'\\]|\\.)*\'')


NUM = re.compile(r"(?<![\w.])\d+(?:\.\d+)?\b")


def mask(s: str) -> str:
    return NUM.sub("N", STR.sub('"S"', s))


def code_lines(text: str) -> list[tuple[int, str]]:
    """[(1-based line, line with trailing comment/space removed)] for non-blank, non-comment lines."""
    out = []
    for n, raw in enumerate(text.splitlines(), 1):
        s = strip_comment(raw.replace("\r", ""))
        if s.strip():
            out.append((n, s))
    return out


def gd_funcs(text: str) -> list[dict]:
    lines = text.splitlines()
    res = []
    for name, start in func_starts(text):
        end = start
        for j in range(start, len(lines)):
            raw = lines[j]
            if raw.strip() and not raw.startswith(("\t", " ", "#", ")")):
                break
            if raw.strip():
                end = j + 1
        body = [(start + n - 1, s) for n, s in code_lines("\n".join(lines[start - 1:end]))]
        res.append({"name": name, "start": start, "end": end, "lines": body})
    return res


def gd_shape(fn: dict) -> str:
    sig = fn["lines"][0][1]
    params = re.findall(r"\b(\w+)\s*(?::[^,)=]*)?(?:=[^,)]*)?[,)]", sig[sig.index("(") + 1:]) if "(" in sig else []
    names = {p: "p%d" % i for i, p in enumerate(dict.fromkeys(params))}
    for _, s in fn["lines"][1:]:
        m = LOCAL.match(s)
        if m and m.group(1) not in names:
            names[m.group(1)] = "l%d" % len(names)
    out = []
    for i, (_, s) in enumerate(fn["lines"]):
        if i == 0:
            s = re.sub(r"func\s+\w+", "func F", s)
        out.append(IDENT.sub(lambda m: names.get(m.group(0), m.group(0)), s))
    return "\n".join(out)


def gd_exact(fn: dict) -> str:
    return "\n".join(s for _, s in fn["lines"][1:])


class Norm(ast.NodeTransformer):
    def __init__(self) -> None:
        self.m: dict[str, str] = {}

    def _n(self, name: str) -> str:
        return self.m.setdefault(name, "v%d" % len(self.m))

    def visit_arg(self, node):
        node.arg = self._n(node.arg)
        node.annotation = None
        return node

    def visit_Name(self, node):
        if isinstance(node.ctx, ast.Store) or node.id in self.m:
            node.id = self._n(node.id)
        return node


def py_funcs(text: str) -> list[dict]:
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return []
    out = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        seg = ast.get_source_segment(text, node) or ""
        lines = [(node.lineno + n - 1, s) for n, s in code_lines(seg)]
        n2 = Norm()
        body = ast.parse(ast.unparse(node)).body[0]
        body.name = "F"
        dump = ast.dump(n2.visit(body))
        out.append({"name": node.name, "start": node.lineno, "end": node.end_lineno, "lines": lines,
                    "exact": "\n".join(s for _, s in lines[1:]), "shape": dump})
    return out
