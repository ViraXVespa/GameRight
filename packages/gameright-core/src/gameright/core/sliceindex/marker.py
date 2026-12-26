from __future__ import annotations
import ast
import re
from dataclasses import dataclass, field


MARKER = "<!-- gathered -->"


KINDS = ("func", "file", "doc", "names")


ITEM_RE = re.compile(r"^- (?P<id>[CK]\d+) (?P<kind>\w+) `(?P<ref>[^`]+)`(?: \(L(?P<a>\d+)-(?P<b>\d+)\))?(?: - (?P<note>.*))?$")


@dataclass
class Item:
    id: str
    kind: str
    ref: str
    core: bool
    note: str = ""  # why (core) or the condition (candidate)
    lines: tuple[int, int] | None = None

    def line(self) -> str:
        rng = f" (L{self.lines[0]}-{self.lines[1]})" if self.lines else ""
        note = (f" - when: {self.note}" if not self.core else f" - {self.note}") if self.note else ""
        return f"- {self.id} {self.kind} `{self.ref}`{rng}{note}"


@dataclass
class Index:
    identity: list[tuple[str, str]] = field(default_factory=list)
    items: list[Item] = field(default_factory=list)
    card: str = ""

    def get(self, key: str) -> str:
        return next((v for k, v in self.identity if k == key), "")

    def set(self, key: str, value: str) -> None:
        for i, (k, _) in enumerate(self.identity):
            if k == key:
                self.identity[i] = (key, value)
                return
        self.identity.append((key, value))

    def find(self, token: str, lines: tuple[int, int] | None = None) -> Item | None:
        """By id (C3, K1) or by ref (`path:name`, `path`, `path#Heading`); with lines, the item for that range of the ref."""
        by_id = next((it for it in self.items if it.id == token), None)
        if by_id or lines is not None:
            return by_id or next((it for it in self.items if it.ref == token and it.lines == lines), None)
        return next((it for it in self.items if it.ref == token and it.lines is None), None) or \
            next((it for it in self.items if it.ref == token), None)

    def next_id(self, core: bool) -> str:
        nums = [int(it.id[1:]) for it in self.items] or [0]
        return ("C" if core else "K") + str(max(nums) + 1)


def parse(text: str) -> Index:
    idx = Index()
    sec = ""
    card: list[str] = []
    for line in text.splitlines():
        if line.startswith("### "):
            sec = line[4:].strip()
            continue
        if sec == "Card":
            card.append(line)
        elif sec == "Identity" and line.startswith("- ") and ": " in line:
            key, val = line[2:].split(": ", 1)
            idx.identity.append((key, val))
        elif sec in ("Core", "Candidates") and (m := ITEM_RE.match(line)):
            note = m.group("note") or ""
            core = sec == "Core"
            if not core and note.startswith("when: "):
                note = note[6:]
            rng = (int(m.group("a")), int(m.group("b"))) if m.group("a") else None
            idx.items.append(Item(m.group("id"), m.group("kind"), m.group("ref"), core, note, rng))
    idx.card = "\n".join(card).strip("\n")
    return idx


def render(idx: Index) -> str:
    out = ["### Identity", ""] + [f"- {k}: {v}" for k, v in idx.identity] + ["", "### Core", ""]
    core = [it.line() for it in idx.items if it.core]
    cand = [it.line() for it in idx.items if not it.core]
    out += (core or ["(none)"]) + ["", "### Candidates", ""] + (cand or ["(none)"])
    out += ["", "### Card", "", idx.card or "(no card)", ""]
    return "\n".join(out)


def split_plan(text: str) -> tuple[str, str]:
    """(kept half including its trailing blank line, gathered half) of a session-plan.md."""
    if MARKER not in text:
        return text, ""
    head, tail = text.split(MARKER, 1)
    return head, tail.lstrip("\n")


def join_plan(kept: str, idx: Index) -> str:
    return kept.rstrip() + "\n\n" + MARKER + "\n\n" + render(idx)


def doc_span(lines: list[str], heading: str) -> tuple[int, int] | None:
    """1-based [a, b] of a markdown heading's section, up to the next heading of the same or higher level."""
    want = heading.strip().lower()
    fence = False
    for i, ln in enumerate(lines):
        if ln.startswith("```"):
            fence = not fence
        m = None if fence else re.match(r"^(#+)\s+(.*)$", ln)
        if m and m.group(2).strip().lower() == want:
            lvl = len(m.group(1))
            for j in range(i + 1, len(lines)):
                n = re.match(r"^(#+)\s", lines[j])
                if n and len(n.group(1)) <= lvl:
                    return i + 1, j
            return i + 1, len(lines)
    return None


def py_span(lines: list[str], name: str) -> tuple[int, int] | None:
    """0-based [a, b) of a Python declaration's lines, by ast."""
    try:
        tree = ast.parse("\n".join(lines))
    except SyntaxError:
        return None
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.name == name:
            start = node.lineno
            if node.decorator_list:
                start = min(start, *(d.lineno for d in node.decorator_list))
            return start - 1, node.end_lineno or len(lines)
    return None


def py_names(lines: list[str]) -> list[str]:
    """A Python file's declared names, in file order."""
    try:
        tree = ast.parse("\n".join(lines))
    except SyntaxError:
        return []
    out: list[str] = []

    def walk(body: list, prefix: str = "") -> None:
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                out.append(prefix + node.name)
                if isinstance(node, ast.ClassDef):
                    walk(node.body, prefix + node.name + ".")

    walk(tree.body)
    return out


_GD_FUNC_RE = re.compile(r"^(?:static\s+)?func\s+([A-Za-z_]\w*)\s*\(")


def gd_span(lines: list[str], name: str) -> tuple[int, int] | None:
    """0-based [a, b) of a GDScript func's lines: its `func` line
    through the last indented (or blank) line of its body."""
    start = None
    for i, ln in enumerate(lines):
        m = _GD_FUNC_RE.match(ln)
        if m and m.group(1) == name:
            start = i
            break
    if start is None:
        return None
    end = start + 1
    for j in range(start + 1, len(lines)):
        ln = lines[j]
        if ln.strip() and not ln[0] in " \t":
            break
        end = j + 1
    while end > start + 1 and not lines[end - 1].strip():
        end -= 1
    return start, end


def gd_names(lines: list[str]) -> list[str]:
    return [m.group(1) for ln in lines if (m := _GD_FUNC_RE.match(ln))]


def decl_span(lines: list[str], name: str, path: str) -> tuple[int, int] | None:
    if path.endswith(".py"):
        return py_span(lines, name)
    if path.endswith(".gd"):
        return gd_span(lines, name)
    return None


def declared_names(lines: list[str], path: str) -> list[str]:
    if path.endswith(".py"):
        return py_names(lines)
    if path.endswith(".gd"):
        return gd_names(lines)
    return []
