from __future__ import annotations
import re
from collections import Counter, defaultdict
from pathlib import Path
from .. import graph as _graph
# VIRTUAL is graph's definition, imported not copied (issue #316): the
# name-count sweep and the reference graph must agree on which funcs are
# engine-called entry points, or the sweep flags live hooks as dead.
from ..graph import GraphConfig, VIRTUAL
from .config import DEFAULT_CONFIG, UnusedConfig


FUNC_RE = re.compile(
    r"^(?:static[ \t]+)?func[ \t]+([A-Za-z_][A-Za-z0-9_]*)[ \t]*\("
)


IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


KEY_AFTER = re.compile(r"[ \t]*:(?!=)")  # {"key": v}


KEY_BEFORE = re.compile(r"(?:\.get|\.has|\.erase)\([ \t]*$|(?<=[\w)\]])\[[ \t]*$")  # d.get("key"), d["key"]


DYN = re.compile(r"call|connect|Callable|has_method|emit_signal|method=|bind|callback")


def scan(line: str):
    """Yield (identifier, in_quote). A string literal only yields when the whole literal is one
    identifier (a method/signal name); prose such as "sweep drop %s" is not a reference."""
    i = 0
    n = len(line)
    triple = '"""' in line or "'''" in line  # multi-line string edge (GLSL): count every word, never lose a hit
    while i < n:
        ch = line[i]
        if ch == "#" and not triple:
            return
        if ch in "\"'" and not triple:
            j = i + 1
            while j < n and line[j] != ch:
                j += 2 if line[j] == "\\" else 1
            lit = line[i + 1:j]
            if IDENT.fullmatch(lit) and not (KEY_AFTER.match(line, j + 1) or KEY_BEFORE.search(line, 0, i)):
                yield lit, True
            i = j + 1
            continue
        if ch.isalpha() or ch == "_":
            j = i + 1
            while j < n and (line[j].isalnum() or line[j] == "_"):
                j += 1
            yield line[i:j], False
            i = j
            continue
        i += 1


SCAN_SUFFIX = (".gd", ".tscn", ".tres", ".json", ".js", ".html", ".godot", ".gdshader", ".gdshaderinc", ".py", ".cfg")


def files_of(root: Path) -> list[Path]:
    """GDScript plus every non-script file that can name a func (scenes, flow json, web shells).
    Tracked + untracked-not-ignored files only; node_modules, caches, logs and archives are skipped
    (graph.listing), so a vendored directory named like a file can no longer crash the walk."""
    return [p for p in _graph.listing(root) if p.suffix in SCAN_SUFFIX and p.is_file()]


DECL_RE = re.compile(r"^(const|signal)[ \t]+([A-Za-z_][A-Za-z0-9_]*)")


def collect(root: Path, config: UnusedConfig = DEFAULT_CONFIG):
    """Returns (unused funcs, maybe funcs, defs, dynamic funcs, unused const/signal decls).
    maybe = named only by a whole-string literal outside a call context; dynamic = such a literal
    on a call/connect/Callable line (live)."""
    hits: Counter[str] = Counter()
    quoted: Counter[str] = Counter()
    dyn: Counter[str] = Counter()
    defs: list[tuple[str, int, str]] = []
    decls: list[tuple[str, int, str, int]] = []
    sizes: dict[str, int] = {}
    for path in files_of(root):
        rel = path.relative_to(root).as_posix()
        is_gd = rel.endswith(".gd")
        if is_gd:
            sizes[rel] = path.stat().st_size
        text = path.read_text(encoding="utf-8", errors="replace")
        for lineno, raw in enumerate(text.splitlines(), 1):
            skip = ""
            if is_gd:
                head = raw.split("#", 1)[0]
                matched = FUNC_RE.match(head)
                if matched:
                    skip = matched.group(1)
                    if skip not in VIRTUAL:
                        defs.append((rel, lineno, skip))
                matched = DECL_RE.match(head)
                if matched and rel not in config.keep_decls:
                    skip = matched.group(2)
                    decls.append((rel, lineno, skip, sizes.get(rel, 0)))
            skipped = False
            for name, in_quote in scan(raw):
                if skip and not skipped and not in_quote and name == skip:
                    skipped = True
                    continue
                hits[name] += 1
                if in_quote:
                    quoted[name] += 1
                    if DYN.search(raw) or not is_gd:
                        dyn[name] += 1
    unused = []
    maybe = []
    dynamic = []
    for rel, lineno, name in defs:
        used = hits[name]
        row = (rel, lineno, name, sizes.get(rel, 0))
        if used == 0:
            unused.append(row)
        elif quoted[name] == used:
            (dynamic if dyn[name] else maybe).append(row)
    dead_decls = [row for row in decls if hits[row[2]] == 0]
    return unused, maybe, defs, dynamic, dead_decls
